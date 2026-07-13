"""Argos Translate wrapper — fully offline, lazily downloads missing language packages."""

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


def translate_text(text: str, from_code: str, to_code: str = None) -> str:
    """Translate text from from_code to to_code (default: config.TARGET_LANG).
    Returns the original text unchanged if the languages already match or no
    matching package can be found."""
    to_code = to_code or config.TARGET_LANG

    if not text.strip() or from_code == to_code or from_code == "unknown":
        return text

    if not _ensure_package(from_code, to_code):
        return text

    import argostranslate.translate

    return argostranslate.translate.translate(text, from_code, to_code)
