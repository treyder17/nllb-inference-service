"""
Maps the short language codes used by the Linguabase web app (matching
src/lib/languages.ts) to the FLORES-200 codes NLLB-200 expects
(e.g. "de" -> "deu_Latn").
"""

APP_TO_NLLB = {
    "de": "deu_Latn",
    "en": "eng_Latn",
    "fr": "fra_Latn",
    "es": "spa_Latn",
    "it": "ita_Latn",
    "pt": "por_Latn",
    "nl": "nld_Latn",
    "pl": "pol_Latn",
    "ru": "rus_Cyrl",
    "uk": "ukr_Cyrl",
    "tr": "tur_Latn",
    "ar": "arb_Arab",
    "he": "heb_Hebr",
    "hi": "hin_Deva",
    "zh": "zho_Hans",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "vi": "vie_Latn",
    "th": "tha_Thai",
    "sv": "swe_Latn",
    "no": "nob_Latn",
    "da": "dan_Latn",
    "fi": "fin_Latn",
    "cs": "ces_Latn",
    "ro": "ron_Latn",
    "el": "ell_Grek",
}

# langdetect (used for sourceLang="auto") returns ISO 639-1 codes that mostly
# match the keys above directly. A few need remapping to the closest
# supported variant.
LANGDETECT_TO_APP = {
    "zh-cn": "zh",
    "zh-tw": "zh",
    "nb": "no",
    "nn": "no",
}


def to_nllb_code(app_code: str) -> str:
    if app_code not in APP_TO_NLLB:
        raise ValueError(f"Unsupported language code: {app_code}")
    return APP_TO_NLLB[app_code]


def normalize_detected(langdetect_code: str) -> str:
    code = LANGDETECT_TO_APP.get(langdetect_code, langdetect_code)
    if code not in APP_TO_NLLB:
        # Fall back to English rather than crashing on an unsupported
        # auto-detected language.
        return "en"
    return code
