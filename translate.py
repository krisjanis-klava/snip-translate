"""Argos Translate wrapper — fully offline, lazily downloads missing language packages.
Falls back to the online Google Translate endpoint (via deep-translator, no API key
required) when the offline package is unavailable or fails."""

import config


def _ensure_package(from_code: str, to_code: str) -> bool:
    """Make sure a from_code -> to_code translation package is installed.
    Returns True if a usable package is available, False otherwise."""
    import argostranslate.package
    import argostranslate.translate

    installed_languages = argostranslate.translate.get_installed_languages()
    from_lang = next((l for l in installed_languages if l.code == from_code), None)
    to_lang = next((l for l in installed_languages if l.code == to_code), None)
    if from_lang and to_lang and from_lang.get_translation(to_lang):
        return True

    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()
    match = next(
        (p for p in available if p.from_code == from_code and p.to_code == to_code),
        None,
    )
    if match is None:
        return False

    path = match.download()
    argostranslate.package.install_from_path(path)
    return True


def check_for_updates() -> list:
    """Check the Argos Translate package index for newer versions of language
    pairs that are already installed, and upgrade them in place. Returns a list
    of "xx→yy (old → new)" strings describing what was upgraded ([] if
    everything already installed is current)."""
    import argostranslate.package
    from packaging.version import parse as parse_version

    argostranslate.package.update_package_index()
    installed = argostranslate.package.get_installed_packages()
    available = argostranslate.package.get_available_packages()

    upgraded = []
    for pkg in installed:
        match = next(
            (p for p in available if p.from_code == pkg.from_code and p.to_code == pkg.to_code),
            None,
        )
        if match is None or parse_version(match.package_version) <= parse_version(pkg.package_version):
            continue
        path = match.download()
        argostranslate.package.install_from_path(path)
        argostranslate.package.uninstall(pkg)
        upgraded.append(f"{pkg.from_code}→{pkg.to_code} ({pkg.package_version} → {match.package_version})")
    return upgraded


def clear_model_cache() -> None:
    """Uninstall all downloaded Argos Translate language packages, so they get
    re-downloaded fresh the next time they're needed."""
    import argostranslate.package
    import argostranslate.translate

    for pkg in argostranslate.package.get_installed_packages():
        argostranslate.package.uninstall(pkg)
    argostranslate.translate.get_installed_languages.cache_clear()


def _translate_online(text: str, from_code: str, to_code: str) -> str:
    """Translate via Google's public translate endpoint (deep-translator), no
    API key required."""
    from deep_translator import GoogleTranslator

    source = "auto" if from_code in (None, "", "unknown") else from_code
    return GoogleTranslator(source=source, target=to_code).translate(text)


def translate_text(text: str, from_code: str, to_code: str = None, force_online: bool = False) -> str:
    """Translate text from from_code to to_code (default: config.TARGET_LANG).
    Normally tries the offline Argos Translate package first, falling back to
    the online engine if the package is missing or fails (e.g. a broken
    dependency download). Pass force_online=True (the tray's "Force online
    translation" toggle) to try the online engine first instead, still falling
    back to offline if that fails.
    Returns the original text unchanged if the languages already match or
    neither engine can produce a translation."""
    to_code = to_code or config.TARGET_LANG

    if not text.strip() or from_code == to_code:
        return text

    online_tried = False
    if force_online:
        online_tried = True
        try:
            return _translate_online(text, from_code, to_code)
        except Exception:
            pass  # fall back to the offline engine below

    if from_code != "unknown":
        try:
            if _ensure_package(from_code, to_code):
                import argostranslate.translate

                return argostranslate.translate.translate(text, from_code, to_code)
        except Exception:
            pass  # offline package missing/broken — fall back to online below

    if online_tried:
        return text

    try:
        return _translate_online(text, from_code, to_code)
    except Exception:
        return text
