"""Group running prose into passages of the length the cutoffs were set on, and find their pages."""

import hashlib
import re
from dataclasses import dataclass, field

from . import textprep

# The cutoffs hold for passages of about this many words. Do not widen the range without recalibrating.
MIN_WORDS, TARGET_WORDS, MAX_WORDS = 550, 700, 950
TECHNICAL_SHARE = 0.25

_FRONT_MATTER = re.compile(
    r"(in (partial )?fulfil+ment of|submitted (in|to|for) |opinions expressed|National Research Foundation"
    r"|reproduction of the whole|copyright|I,? .{0,60}declare|supervisor)",
    re.I,
)
_ABSTRACT = re.compile(r"\b(Abstract|ABSTRACT)\b[\s:.—-]*")
_BACK_MATTER = re.compile(r"^\W*(references|bibliography|list of references|appendi|annexure)\b", re.I)
_CHAPTER = re.compile(r"^\W*(chapter\b|\d+\.?\s+introduction)", re.I)


def count(text):
    return len(text.split())


@dataclass
class Passage:
    number: int
    text: str
    page: int | None = None
    last_page: int | None = None
    technical: bool = False
    ideas: float = 0
    wording: float = 0
    reply: str = ""
    failed: str = ""
    reasons: list = field(default_factory=list)  # axes that were flagged
    evidence: list = field(default_factory=list)
    summaries: dict = field(default_factory=dict)

    @property
    def words(self):
        return count(self.text)

    @property
    def key(self):
        return hashlib.sha1(self.text.encode()).hexdigest()[:12]


def _usable(paragraph):
    return textprep.is_prose(paragraph) or textprep.is_technical(paragraph)


def group(paragraphs):
    """Return lists of consecutive prose paragraphs, and how many prose-like words were left out."""
    groups, current = [], []
    words = left_out = 0
    in_back_matter = False

    def close():
        nonlocal current, words, left_out
        if words >= MIN_WORDS:
            groups.append(current)
        elif current and groups and sum(map(count, groups[-1])) + words <= MAX_WORDS:
            groups[-1] += current
        else:
            left_out += words
        current, words = [], 0

    for i, p in enumerate(paragraphs):
        # Drop title, names and date. They would identify the author, and a date sways the judge.
        if i < 12 and (m := _ABSTRACT.search(p)):
            p = p[m.end() :]
        n = count(p)
        if not n:
            continue
        if textprep.SKIP_HEADING.match(p):
            in_back_matter = bool(_BACK_MATTER.match(p)) and n < 8
            continue
        if _CHAPTER.match(p) and n < 15:
            in_back_matter = False
        if in_back_matter:
            continue
        if n < 160 and not groups and _FRONT_MATTER.search(p):
            continue
        if not _usable(p):
            left_out += n if n >= 35 else 0
            continue
        if words + n > MAX_WORDS:
            close()
        current.append(p)
        words += n
        if words >= TARGET_WORDS:
            close()
    close()
    return groups, left_out


def _letters(text):
    return re.sub(r"[\W_]+", "", text).lower()


class PageIndex:
    """Finds the page of a quote, ignoring spaces, punctuation and case."""

    def __init__(self, pages):
        self.text = ""
        self.starts = []
        for page in pages:
            self.starts.append(len(self.text))
            self.text += _letters(page)

    def find(self, quote, after=0):
        """Page number and position of the first match at or after a position, else (None, after)."""
        letters = _letters(quote)
        for length in (len(letters), 60, 35):
            at = self.text.find(letters[:length], after)
            if at >= 0:
                return max(i for i, start in enumerate(self.starts) if start <= at) + 1, at
        return None, after

    def start_of(self, page):
        return self.starts[(page or 1) - 1]


def split(text, index):
    """Passages of a document's text, with page numbers. Also returns the words left out."""
    groups, left_out = group(textprep.paragraphs(text))
    passages, near = [], 0
    for number, paras in enumerate(groups, 1):
        p = Passage(number, "\n\n".join(paras))
        p.page, near = index.find(p.text[:200], near)
        end, _ = index.find(paras[-1][-90:], near)
        p.last_page = max(end or p.page or 0, p.page or 0) or None
        technical = sum(count(t) for t in paras if not textprep.is_prose(t))
        p.technical = technical / p.words > TECHNICAL_SHARE
        passages.append(p)
    return passages, left_out
