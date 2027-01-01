"""Running prose out of the text layer of a PDF.

`paragraphs()` and `is_prose()` are the ones the cutoffs were calibrated with. Changing them changes
what the judge sees, so do not touch them without repeating the calibration (docs/calibration.md).
`is_technical()` lets through prose with formulas, units and statistics, which the calibration did
not cover. Passages with much of it are marked in the report.
"""

import collections
import functools
import re
import unicodedata

# Headings that end or interrupt the text we want to score.
SKIP_HEADING = re.compile(
    r"^\W*(references|bibliography|list of references|appendi|annexure|acknowledge?ments?|declaration"
    r"|dedication|table of contents|list of (tables|figures|acronyms|abbrev))",
    re.I,
)
COMMON_WORDS = frozenset(
    "the of and to in a is that for it as was with be by on not are this from or have an which were "
    "their has been they but at can will there more these also".split()
)
CAPTION = re.compile(r"(figure|fig\.|table|source|plate|box)\b", re.I)
_BOILERPLATE = r"|\b(my supervisor|I would like to thank|plagiarism|hereby declare)\b"
_KEEPS_HYPHEN = re.compile(r"\b(non|self|well|co|pre|post|semi|multi|long|short|socio|high|low)-$")
_PAGE_NUMBER = re.compile(r"(page\s*)?[\divxlc]{1,5}(\s*\|.*)?", re.I)


def _masked(line):
    return re.sub(r"\d+", "#", line)


def paragraphs(text):
    """Rebuild paragraphs from `pdftotext` output: drop page furniture, undo line breaks and hyphenation."""
    text = unicodedata.normalize("NFKC", text).replace("\u00ad", "").replace("\r", "")
    lines = [line.strip() for page in text.split("\f") for line in page.split("\n") + [""]]

    # A line that returns six times or more, give or take its digits, is a running header or footer.
    repeats = collections.Counter(_masked(line) for line in lines if 3 < len(line) < 110)
    lines = [
        line
        for line in lines
        if not _PAGE_NUMBER.fullmatch(line) and not (len(line) > 3 and repeats[_masked(line)] >= 6)
    ]
    long_lines = sorted(len(line) for line in lines if len(line) > 40)
    full_width = long_lines[len(long_lines) // 2] if long_lines else 80

    out = []
    current = ""
    last = 0  # length of the previous line
    for line in lines:
        if not line:
            # A blank line ends a paragraph only after sentence punctuation or a heading: page breaks
            # and double spacing leave blank lines in the middle of sentences too.
            if current and (
                re.search(r"[.!?:;][\"”’)\]]?$", current[-4:])
                and last < 0.85 * full_width
                or len(current) < 110
                and not re.search(r"[a-z,]$", current[-2:])
                or len(current) < 70
            ):
                out.append(current)
                current = ""
            continue
        if current and re.search(r"[.!?][\"”’)\]]?$", current[-4:]) and last < 0.75 * full_width:
            out.append(current)
            current = ""
        if re.search(r"[a-z]-$", current[-3:]) and re.match(r"[a-z]", line) and not _KEEPS_HYPHEN.search(current[-12:]):
            current = current[:-1] + line
        else:
            current = f"{current} {line}" if current else line
        last = len(line)
    if current:
        out.append(current)
    return [re.sub(r"\s+", " ", p) for p in out]


def _shares(paragraph):
    """Shares of the words that are alphabetic, common, single letters, and capitalised."""
    words = paragraph.split()
    n = len(words)
    bare = [re.sub(r"\W", "", w).lower() for w in words]
    return (
        sum(w.isalpha() for w in bare) / n,
        sum(w in COMMON_WORDS for w in bare) / n,
        sum(len(w) == 1 and w not in "ai" for w in bare) / n,
        sum(w[:1].isupper() for w in words) / n,
    )


@functools.lru_cache(None)
def is_prose(p):
    """Clean running prose, by the rule the calibration used."""
    if len(p.split()) < 35 or not re.match(r"[\"“‘(]?[A-Z]", p) or not re.search(r"[.!?][\"”’)\]]?$", p):
        return False
    if CAPTION.match(p) or re.search(r"\b(Figure|Table) \d+(\.\d+)*: ", p):
        return False
    alphabetic, common, single, capitals = _shares(p)
    return (
        alphabetic > 0.86
        and common > 0.26
        and sum(c in "=<>|•∑∫±_" for c in p) < 4
        and "...." not in p
        and single < 0.03
        and capitals < 0.28
        and not re.search(r"https?://|\ufffd|[a-z]{25,}" + _BOILERPLATE, p)
    )


@functools.lru_cache(None)
def is_technical(p):
    """Prose that carries formulas, units or statistics. Looser than `is_prose`, and not calibrated."""
    n = len(p.split())
    if n < 30 or not re.search(r"[.!?:][\"”’)\]]?$", p) or (CAPTION.match(p) and n < 80) or "...." in p:
        return False
    if re.search(r"https?://|\ufffd|[a-z]{28,}" + _BOILERPLATE, p):
        return False
    alphabetic, common, single, capitals = _shares(p)
    return alphabetic > 0.68 and common > 0.17 and single < 0.22 and capitals < 0.34
