"""
Fuzzy name matching across documents that may mix Devanagari (Marathi) and
Roman script, with titles, middle initials, and transliteration differences.

Names on Maharashtra land records are written in Devanagari; names on
Aadhaar/bank documents are usually Roman. Rather than maintaining a lookup
table of pre-transliterated names (which only covers names I happened to
anticipate), this does a character-by-character phonetic transliteration of
Devanagari into Roman script, so it generalizes to any Marathi name, not
just a fixed list.
"""
import re
import unicodedata

from rapidfuzz import fuzz

TITLES_TO_STRIP = [
    "श्री", "सौ", "श्रीमती", "कु", "shri", "smt", "smt.", "mr", "mr.",
    "mrs", "mrs.", "miss", "ms", "ms.", "late", "dr", "dr.", "shree",
    "prof", "prof.", "kum", "kum.",
]

# Character-level Devanagari -> Roman map used for phonetic transliteration.
# Not linguistically perfect, but consistent and good enough for fuzzy
# matching against Roman-script names on ID cards / bank passbooks.
_DEVANAGARI_CHAR_MAP = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
    "ा": "a", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ः": "h", "ँ": "n", "्": "", "़": "",
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}


def _is_devanagari(text: str) -> bool:
    return bool(re.search(r"[\u0900-\u097F]", text or ""))


def _strip_titles(name: str) -> str:
    tokens = name.split()
    cleaned = [
        t for t in tokens
        if t.strip(".").lower() not in TITLES_TO_STRIP and t not in TITLES_TO_STRIP
    ]
    return " ".join(cleaned) if cleaned else name


def normalize_name(name: str) -> str:
    """Strip titles, lowercase, remove punctuation, normalize spaces."""
    if not name or not isinstance(name, str):
        return ""
    name = name.strip()
    name = re.sub(r"[.,/\\\-_]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = _strip_titles(name)
    name = unicodedata.normalize("NFKC", name)
    return name.lower().strip()


def transliterate_devanagari(name: str) -> str:
    """
    Character-by-character phonetic transliteration of a Devanagari string
    into Roman script. Non-Devanagari characters pass through unchanged
    (lowercased), so mixed-script input degrades gracefully instead of
    breaking.
    """
    if not name:
        return ""
    if not _is_devanagari(name):
        return name.lower()

    out = []
    for ch in name:
        if ch in _DEVANAGARI_CHAR_MAP:
            out.append(_DEVANAGARI_CHAR_MAP[ch])
        elif "\u0900" <= ch <= "\u097F":
            # Unmapped Devanagari character (rare conjuncts) - drop silently
            continue
        else:
            out.append(ch.lower())
    return "".join(out)


def _component_match_score(name1: str, name2: str) -> int:
    """
    Handles cases like "Ramesh Patil" vs "Ramesh S Patil" where one name
    has an extra middle initial/name the other doesn't.
    """
    parts1 = [p for p in name1.split() if len(p) > 1]
    parts2 = [p for p in name2.split() if len(p) > 1]
    if not parts1 or not parts2:
        return 0

    longer, shorter = (parts1, parts2) if len(parts1) >= len(parts2) else (parts2, parts1)

    matched, total = 0, 0
    for sp in shorter:
        best = max((fuzz.ratio(sp, lp) for lp in longer), default=0)
        if best > 60:
            matched += 1
            total += best

    if matched == len(shorter) and matched > 0:
        return int(total / matched)
    return 0


def names_match(name1: str, name2: str, threshold: int = 80) -> dict:
    """
    Try multiple matching strategies and return the best score:
    1. Direct token_sort_ratio on normalized names.
    2. token_set_ratio (handles subset/extra middle names).
    3. Devanagari transliteration, when scripts differ.
    4. Component-level matching as a final fallback.
    """
    if not name1 or not name2:
        return {
            "match": False,
            "score": 0,
            "method": "missing_name",
            "name1_normalized": normalize_name(name1) if name1 else "",
            "name2_normalized": normalize_name(name2) if name2 else "",
        }

    n1 = normalize_name(name1)
    n2 = normalize_name(name2)

    candidates = [
        ("token_sort_ratio", fuzz.token_sort_ratio(n1, n2)),
        ("token_set_ratio", fuzz.token_set_ratio(n1, n2)),
    ]

    if _is_devanagari(n1) != _is_devanagari(n2):
        t1 = transliterate_devanagari(n1) if _is_devanagari(n1) else n1
        t2 = transliterate_devanagari(n2) if _is_devanagari(n2) else n2
        candidates.append(("transliteration_token_sort", fuzz.token_sort_ratio(t1, t2)))
        candidates.append(("transliteration_token_set", fuzz.token_set_ratio(t1, t2)))
        candidates.append(("transliteration_component", _component_match_score(t1, t2)))
    else:
        candidates.append(("component_match", _component_match_score(n1, n2)))

    method, score = max(candidates, key=lambda c: c[1])
    score = int(round(score))

    return {
        "match": score >= threshold,
        "score": score,
        "method": method,
        "name1_normalized": n1,
        "name2_normalized": n2,
    }
