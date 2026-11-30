"""Stretch goal: draft a reply to the citizen in the same language mix they used.

  Kannada script  -> reply in Kannada script
  Kanglish        -> reply in romanized Kannada + English (the way they wrote)
  English         -> reply in English

Template based, so it never invents facts: it only repeats the department, place, urgency,
hazard advice and tracking code the system already has. It is a DRAFT for an officer to check.
"""
import kannada

ISSUE = {
    "en": {"ROADS": "road damage", "WASTE": "garbage", "WATER": "water supply", "DRAINAGE": "drainage",
           "STREETLIGHT": "a streetlight", "ELECTRICITY": "an electrical problem",
           "PUBLIC_HEALTH": "a public health problem", "OTHER_REVIEW": "your issue"},
    "kanglish": {"ROADS": "road gundi", "WASTE": "kasa", "WATER": "neeru supply", "DRAINAGE": "drainage",
                 "STREETLIGHT": "street light", "ELECTRICITY": "current/wire problem",
                 "PUBLIC_HEALTH": "health problem", "OTHER_REVIEW": "nimma samasye"},
    "kn": {"ROADS": "ರಸ್ತೆ ಗುಂಡಿ", "WASTE": "ಕಸ", "WATER": "ನೀರು ಪೂರೈಕೆ", "DRAINAGE": "ಚರಂಡಿ",
           "STREETLIGHT": "ಬೀದಿ ದೀಪ", "ELECTRICITY": "ವಿದ್ಯುತ್ ಸಮಸ್ಯೆ",
           "PUBLIC_HEALTH": "ಆರೋಗ್ಯ/ನೈರ್ಮಲ್ಯ ಸಮಸ್ಯೆ", "OTHER_REVIEW": "ನಿಮ್ಮ ಸಮಸ್ಯೆ"},
}
TEAM = {
    "en": {"ROADS": "Roads", "WASTE": "Solid Waste", "WATER": "Water Supply", "DRAINAGE": "Storm-water Drains",
           "STREETLIGHT": "Streetlights", "ELECTRICITY": "Electricity (BESCOM)",
           "PUBLIC_HEALTH": "Public Health", "OTHER_REVIEW": "review"},
    "kn": {"ROADS": "ರಸ್ತೆ", "WASTE": "ಘನ ತ್ಯಾಜ್ಯ", "WATER": "ನೀರು ಸರಬರಾಜು", "DRAINAGE": "ಚರಂಡಿ",
           "STREETLIGHT": "ಬೀದಿ ದೀಪ", "ELECTRICITY": "ವಿದ್ಯುತ್ (ಬೆಸ್ಕಾಂ)",
           "PUBLIC_HEALTH": "ಸಾರ್ವಜನಿಕ ಆರೋಗ್ಯ", "OTHER_REVIEW": "ಪರಿಶೀಲನಾ"},
}
URGENT = {"HIGH", "CRITICAL"}


def language_mix(a: dict) -> str:
    """kn (Kannada script), kanglish (romanized Kannada mixed with English) or en."""
    original = a.get("redacted_text") or ""
    if kannada.has_kannada(original):
        kn = sum(1 for ch in original if "ಀ" <= ch <= "೿")
        latin = sum(1 for ch in original if ch.isascii() and ch.isalpha())
        return "kn" if kn >= latin else "kanglish"
    labels = [t.get("label") for t in a.get("tokens", [])]
    kn = sum(1 for l in labels if l in ("KN", "MIXED"))
    en = sum(1 for l in labels if l == "EN")
    return "kanglish" if kn and kn / max(kn + en, 1) >= 0.15 else "en"


def _label(x):
    return x.get("label") if isinstance(x, dict) else x


def _place(a: dict, lang: str):
    if not a.get("location", {}).get("name"):
        return None
    if lang == "kn":  # show the place the way the citizen wrote it
        text = a.get("redacted_text") or ""
        _, omap = kannada.romanize_map(text)
        for e in a.get("entities", []):
            if e.get("label") == "LOCATION":
                return kannada.original_span(text, omap, e["start"], e["end"])
    return a["location"]["name"]


def draft(a: dict, department=None, urgency=None, ref: str = None) -> dict:
    lang = language_mix(a)
    dept = _label(department if department is not None else a.get("department")) or "OTHER_REVIEW"
    urg = _label(urgency if urgency is not None else a.get("urgency")) or "UNKNOWN"
    hazard = bool(a.get("safety", {}).get("hazard"))
    place = _place(a, lang)
    dept = dept if dept in TEAM["en"] else "OTHER_REVIEW"
    parts = []
    if lang == "kn":
        where = f"{place} ಹತ್ತಿರ " if place else ""
        code = f" (ಟ್ರ್ಯಾಕಿಂಗ್ ಕೋಡ್: {ref})" if ref else ""
        parts.append(f"ನಮಸ್ಕಾರ! {where}{ISSUE['kn'][dept]} ಬಗ್ಗೆ ನಿಮ್ಮ ದೂರು ದಾಖಲಾಗಿದೆ{code}.")
        parts.append(f"ಇದನ್ನು {TEAM['kn'][dept]} ತಂಡದ ಪರಿಶೀಲನೆಗೆ ಕಳುಹಿಸಲಾಗಿದೆ.")
        if hazard:
            parts.append("ದಯವಿಟ್ಟು ಆ ಸ್ಥಳದಿಂದ ದೂರವಿರಿ. ಯಾರಿಗಾದರೂ ಅಪಾಯವಿದ್ದರೆ 112 ಅಥವಾ ಬೆಸ್ಕಾಂ 1912 ಗೆ ಕರೆ ಮಾಡಿ.")
        elif urg in URGENT:
            parts.append("ಇದನ್ನು ತುರ್ತು ಎಂದು ಗುರುತಿಸಲಾಗಿದೆ.")
        if not place:
            parts.append("ದಯವಿಟ್ಟು ನಿಖರವಾದ ಸ್ಥಳ ಅಥವಾ ಹತ್ತಿರದ ಗುರುತು ತಿಳಿಸಿ.")
    elif lang == "kanglish":
        where = f"{place} hatra " if place else ""
        code = f" (tracking code: {ref})" if ref else ""
        parts.append(f"Namaskara! {where}{ISSUE['kanglish'][dept]} bagge nimma complaint register aagide{code}.")
        parts.append(f"Idanna {TEAM['en'][dept]} team ge review ge kalsideevi.")
        if hazard:
            parts.append("Daya maadi aa jaagadinda dooravidi. Yaarigadru danger idre 112 or BESCOM 1912 ge call maadi.")
        elif urg in URGENT:
            parts.append("Idanna urgent anta mark maadideevi.")
        if not place:
            parts.append("Exact jaaga athva hatrada landmark heli, aaga bega sikkutte.")
    else:
        where = f" near {place}" if place else ""
        code = f" (tracking code: {ref})" if ref else ""
        parts.append(f"Thank you for reporting. Your complaint about {ISSUE['en'][dept]}{where} has been registered{code}.")
        parts.append(f"It has been sent to the {TEAM['en'][dept]} team for review.")
        if hazard:
            parts.append("Please stay away from the spot. If anyone is in danger, call 112 or BESCOM 1912.")
        elif urg in URGENT:
            parts.append("It has been marked urgent.")
        if not place:
            parts.append("Please share the exact location or a nearby landmark.")
    return {"language": lang, "text": " ".join(parts), "note": "Draft for an officer to check before sending."}
