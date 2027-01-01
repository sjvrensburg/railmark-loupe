"""The Markdown report."""

from .judge import AXES


def _share(some, total):
    return f"{some} of {total} ({some / max(1, total):.0%}) passages"


def write(name, passages, left_out, lost, judge):
    scored = [p for p in passages if not p.failed]
    failed = [p for p in passages if p.failed]
    flagged = [p for p in scored if p.reasons]
    n = {axis: sum(axis in p.reasons for p in scored) for axis in AXES}
    lines = [
        f"# AI-likeness check: {name}",
        "",
        f"- **Wording may read as AI:** {_share(n['wording'], len(scored))}",
        f"- **Ideas may read as AI:** {_share(n['ideas'], len(scored))}",
        f"- **Checked:** {sum(p.words for p in scored)} words of running prose in {len(scored)} passages. "
        f"Not checked: {left_out} words in stretches that were too short or too broken (tables, equations, "
        "lists), plus front matter and references.",
        f"- **Judge:** {judge.name}, from {judge.company}. Flagged from {judge.cutoffs['wording']} for wording and "
        f"{judge.cutoffs['ideas']} for ideas. Don't compare the scores with those of another judge. "
        f"In a test on 150 other theses, {judge.tested}",
    ]
    if technical := sum(p.technical for p in scored):
        lines.append(
            f"- **Technical passages:** {technical}, marked T. The cutoffs were not set on text with many "
            "formulas or statistics, so treat those scores with more care."
        )
    if failed:
        lines.append(
            f"- **No score:** passages {', '.join(str(p.number) for p in failed)} (running again may help, "
            "unless a safety filter stopped it). The judge replied: " + " / ".join(sorted({p.failed for p in failed}))
        )
    if lost:
        lines.append(
            f"- **Not marked in the PDF:** {len(lost)} notes or quotes that could not be placed. "
            "The reasons are all below."
        )
    if any(getattr(p, axis) < 50 for p in flagged for axis in p.reasons):
        lines.append(
            "- **Flags below 50:** the judge itself leaned towards a human there, and its summary may say so. "
            "They are flagged because the pre-ChatGPT theses used to set the cutoffs almost never scored that high."
        )
    lines += [
        "",
        "A flag means a passage gives an AI-like impression. It is not proof of anything, and the reasons are a "
        "model's opinion and can be wrong. Look at the share of flagged passages and where they sit, not at a "
        "single flag.",
        "",
        "| Passage | Pages | Words | Wording | Ideas | Flag |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for p in scored:
        lines.append(
            f"| {p.number}{' T' if p.technical else ''} | {_pages(p)} | {p.words} | {p.wording:.0f} "
            f"| {p.ideas:.0f} | {', '.join(p.reasons)} |"
        )
    for p in sorted(flagged, key=lambda p: -p.wording):
        lines += ["", f"## Passage {p.number}, pages {_pages(p)}: wording {p.wording:.0f}, ideas {p.ideas:.0f}", ""]
        for e in p.evidence:
            where = f" (p. {e['page']})" if e.get("page") else ""
            lines.append(
                f"- **{e['axis'].capitalize()}, {e['strength']}**{where}: “{e['quote']}”  \n"
                f"  {e['observation']} {e['why']}"
            )
        lines += [f"- *Overall, {axis}:* {text}" for axis, text in p.summaries.items()]
    return "\n".join(lines) + "\n"


def _pages(p):
    return f"{p.page or '?'}–{p.last_page or '?'}"
