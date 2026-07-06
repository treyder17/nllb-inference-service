"""
Lightweight domain terminology handling.

NLLB is a pure translation model — it doesn't take instructions like an LLM,
so "steering by domain" happens via targeted term substitution rather than a
prompt. This is intentionally simple (exact-match, case-insensitive) and
meant to be extended with a real bilingual glossary per domain/language pair
over time (e.g. backed by a database table instead of this dict).
"""

import re

# domain -> source_term (German, lowercased) -> target_term (English)
# Extend with more languages/pairs as needed; unmatched pairs are skipped.
GLOSSARY: dict[str, dict[str, str]] = {
    "medical": {
        "nebenwirkung": "adverse effect",
        "nebenwirkungen": "adverse effects",
        "wirkstoff": "active ingredient",
        "verträglichkeit": "tolerability",
    },
    "legal": {
        "vertragspartei": "contracting party",
        "haftung": "liability",
        "kündigungsfrist": "notice period",
    },
    "technical": {
        "bauteil": "component",
        "toleranz": "tolerance",
        "baugruppe": "assembly",
    },
}


def apply_glossary(source_text: str, translated_text: str, domain: str, source_lang: str, target_lang: str) -> str:
    if domain not in GLOSSARY or source_lang != "de" or target_lang != "en":
        return translated_text

    result = translated_text
    for term, replacement in GLOSSARY[domain].items():
        if re.search(re.escape(term), source_text, re.IGNORECASE):
            # Only apply if the generic translation didn't already produce
            # the preferred term.
            if replacement.lower() not in result.lower():
                pattern = re.compile(re.escape(term.split()[-1]), re.IGNORECASE)
                if pattern.search(result):
                    result = pattern.sub(replacement, result, count=1)
    return result
