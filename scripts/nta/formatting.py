"""Finds questions whose text was damaged on the way from the paper to the app."""

import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

IAST = "āīūṛṝḷḹṅñṭḍṇśṣṃṁḥ"
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}


@dataclass(frozen=True, slots=True)
class Issue:
    code: str
    detail: str

    def __str__(self) -> str:
        return f"{self.code}: {self.detail}"


def texts(raw: Mapping[str, Any]) -> list[str]:
    """Everything a student reads before answering."""
    lists = raw.get("lists") if isinstance(raw.get("lists"), Mapping) else {}
    listed = [i for block in lists.values() if isinstance(block, Mapping) for i in block.get("items") or []]
    found = [raw.get("question_text"), raw.get("assertion"), raw.get("reason"), raw.get("prompt"), raw.get("passage"),
             *(raw.get("items") or []), *listed, *(raw.get("options") or [])]
    return [t for t in found if isinstance(t, str) and t.strip()]


def check(raw: Mapping[str, Any]) -> list[Issue]:
    return [*_characters(raw), *_tables(raw), *_option_codes(raw), *_assertion_reason(raw), *_options(raw), *_explanation(raw)]


def _characters(raw) -> Iterable[Issue]:
    patterns = (
        (r"[\ufffd\ue000-\uf8ff]|\(cid:\d+\)", "unreadable character"),
        (r"Ã.|â€|à¤|à¥|Ä\u0081|á¹", "text decoded with the wrong alphabet"),
        (r"(?:^|(?<=\s))[\u093a-\u093c\u093e-\u094f\u0962\u0963]|[\u093e-\u094c]{2,}", "Hindi vowel sign with no letter before it"),
        (r"◌|¬|ÁŸ|Ê", "legacy Hindi font not converted"))
    for pattern, meaning in patterns:
        for text in texts(raw):
            if found := re.search(pattern, text):
                yield Issue("broken-characters", f'{meaning} in "{_near(text, found.start())}"')
                break


def _tables(raw) -> Iterable[Issue]:
    table = raw.get("table")
    if table is not None:
        columns = table.get("columns") if isinstance(table, Mapping) else None
        rows = table.get("rows") if isinstance(table, Mapping) else None
        if not columns or not rows:
            yield Issue("broken-table", "the table has no columns or no rows")
        elif wrong := [n for n, r in enumerate(rows, 1) if len(r) != len(columns)]:
            yield Issue("broken-table", f"row {', '.join(map(str, wrong))} does not have {len(columns)} cells")
    for text in texts(raw):
        # Ruled lines read by OCR: "[ B. |Hatha" or "| II |"; |x| in maths is fine.
        if found := re.search(r"\[\s*\w{0,2}\.?\s*\|| \|\s*\[|\|\s*[IVX]+\.?\s*\||\[\|", text):
            yield Issue("table-debris", f'table lines read as text: "{_near(text, found.start())}"')
            return
    stem = raw.get("question_text") or ""
    lists = raw.get("lists") if isinstance(raw.get("lists"), Mapping) else {}
    entries = [i for b in lists.values() if isinstance(b, Mapping) for i in b.get("items") or []] + list(raw.get("items") or [])
    repeated = [i for i in entries if isinstance(i, str) and len(i) > 5 and i.lower() in stem.lower()]
    if (raw.get("question_type") == "match" and stem.count("[") != stem.count("]")) or len(repeated) > 1:
        yield Issue("table-debris", "the question text still holds pieces of its lists")


def _labels(raw) -> tuple[int, int]:
    if raw.get("question_type") == "match":
        lists = raw.get("lists") or {}
        return tuple(len((lists.get(k) or {}).get("items") or []) for k in ("list_i", "list_ii"))
    return len(raw.get("items") or []), 0


def _option_codes(raw) -> Iterable[Issue]:
    """Options like "A-III, B-I" and "A, C only" may only name labels that exist."""
    kind, options = raw.get("question_type"), [o for o in raw.get("options") or [] if isinstance(o, str)]
    left, right = _labels(raw)
    if kind == "match" and left and right and sum(bool(re.search(r"\(?[A-F]\)?\s*[-–—]\s*\(?[IVX]+\b", o)) for o in options) >= 2:
        for n, option in enumerate(options, 1):
            pairs = re.findall(r"\(?([A-F])\)?\s*[-–—]\s*\(?([^\s,;)]+)", option)
            bad = [f"{a}-{b}" for a, b in pairs if ord(a) - 64 > left or not 1 <= ROMAN.get(b.rstrip("."), 0) <= right]
            if bad:
                yield Issue("bad-option-code", f"option {n} has {', '.join(bad)}, which is not a label in the lists")
            elif len({a for a, _ in pairs}) < min(left, 4):
                yield Issue("bad-option-code", f'option {n} does not cover every item: "{option}"')
    elif kind in ("statements", "sequence") and left and raw.get("item_style", "letters") == "letters":
        for n, option in enumerate(options, 1):
            bare = re.sub(r"(?i)\b(only|and|are|is|correct|true|both|all|the|above)\b", " ", option)
            if re.fullmatch(r"[\s(),.&→>–-]*(?:[A-Z][\s(),.&→>–-]*)+", bare):
                bad = sorted({c for c in re.findall(r"[A-Z]", bare) if ord(c) - 64 > left})
                if bad:
                    yield Issue("bad-option-code", f"option {n} names {', '.join(bad)}, but there are {left} items")


def _assertion_reason(raw) -> Iterable[Issue]:
    label = r"(?:\(\s*[AR]\s*\)|\b[AR])?\s*[:：–]"
    marked_a = re.compile(rf"(?:\bAssertion|अभिकथन)\s*{label}", re.I)
    marked_r = re.compile(rf"(?:\bReason|तर्क|कारण)\s*{label}", re.I)
    if raw.get("question_type") == "assertion_reason":
        for name, other in (("assertion", marked_r), ("reason", marked_a)):
            text = raw.get(name) or ""
            if not text.strip():
                yield Issue("assertion-reason", f"the {name} is empty")
            elif other.search(text):
                yield Issue("assertion-reason", f"the {name} also holds the other statement")
        if (raw.get("assertion") or "").strip() and raw.get("assertion") == raw.get("reason"):
            yield Issue("assertion-reason", "the assertion and the reason are the same text")
    else:
        stem = raw.get("question_text") or ""
        if marked_a.search(stem) and marked_r.search(stem):
            yield Issue("assertion-reason", "assertion and reason are run together in the question text")


def _options(raw) -> Iterable[Issue]:
    options = [o.strip() if isinstance(o, str) else "" for o in raw.get("options") or []]
    if len(options) != 4:
        yield Issue("options", f"{len(options)} options, not 4")
    for n, option in enumerate(options, 1):
        if not option:
            yield Issue("options", f"option {n} is empty")
    repeated = [o for o, count in Counter(options).items() if o and count > 1]
    if repeated:
        yield Issue("duplicate-options", "; ".join(f'"{o}" is printed twice' for o in repeated))


def _explanation(raw) -> Iterable[Issue]:
    found = re.match(r"\s*\*\*\s*Answer\s*:\s*\((\d)\)", raw.get("detailed_explanation") or "")
    if found and int(found[1]) != raw.get("correct_answer"):
        yield Issue("explanation-mismatch",
                    f"the explanation opens with option {found[1]}, but the stored answer is {raw.get('correct_answer')}")


def _near(text: str, at: int) -> str:
    return " ".join(text[max(0, at - 15):at + 25].split())


# --- missing diacritics -------------------------------------------------------------------------

def _plain(word: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", word.lower()) if not unicodedata.combining(c))


def _spellings(word: str) -> set[str]:
    """The ways a Sanskrit word is typed without diacritics: śiva -> siva, shiva."""
    word = unicodedata.normalize("NFC", word.lower())
    loose = word.replace("ś", "sh").replace("ṣ", "sh").replace("ṛ", "ri")
    return {_plain(word), _plain(loose), _plain(re.sub(r"c(?!h)", "ch", loose))}


def _words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text))


def diacritic_lexicon(sources: Iterable[str], plain: Iterable[str] = ()) -> dict[str, str]:
    """Maps a plain spelling to the word with its diacritics, as our own texts spell it.

    Words that also turn up in ``plain`` (ordinary English) are left out.
    """
    marked, unmarked = Counter(), Counter()
    for text in sources:
        words = [w.lower() for w in _words(text)]
        if any(c in IAST for w in words for c in w):       # only texts that bother with diacritics count
            for w in words:
                (marked if any(c in IAST for c in w) else unmarked)[w] += 1
    english = {w.lower() for text in plain for w in _words(text)}
    lexicon: dict[str, str] = {}
    for word, count in marked.most_common():
        if "sh" in word:             # half-converted, such as vāshishtha
            continue
        for spelling in _spellings(word):
            # yama is right as it stands, though yāma is a word too
            if len(spelling) >= 4 and spelling not in english and unmarked[spelling] < count:
                lexicon.setdefault(spelling, word)
    return lexicon


def missing_diacritics(raw: Mapping[str, Any], lexicon: Mapping[str, str]) -> dict[str, str]:
    """{word as printed: word with diacritics}, for Roman-script Sanskrit in the question."""
    return {w: lexicon[w.lower()] for text in texts(raw) for w in _words(text) if w.lower() in lexicon}
