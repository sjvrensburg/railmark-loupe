"""Turn flagged passages into a RailMark markup plan, and apply it."""

import json
import re
import subprocess

from .passages import _letters

AUTHOR = "AI-likeness check"
COLORS = {"wording": "#FFFF00", "ideas": "#0066FF"}


def entries(passages, index, judge):
    """One note at the start of each flagged passage, and a highlight for each piece of evidence."""
    plan = []
    for p in passages:
        if not p.reasons:
            continue
        plan.append(
            dict(
                page=p.page or 1,
                quote=" ".join(p.text.split()[:9]),
                type="note",
                author=AUTHOR,
                comment=f"This passage (about {p.words} words from here) may read as AI-written to an examiner: "
                f"{' and '.join(p.reasons)}. Wording {p.wording:.0f}/100 (flagged from {judge.cutoffs['wording']}), "
                f"ideas {p.ideas:.0f}/100 (flagged from {judge.cutoffs['ideas']}), judged by {judge.name}. "
                "The highlights show what gave that impression. This is an impression, not proof.",
            )
        )
        for e in p.evidence:
            e["page"] = index.find(e["quote"], index.start_of(p.page))[0] or p.page or 1
            comment = f"{e['axis'].capitalize()} ({e['strength']}): {e['observation']} {e['why']}"
            same = [x for x in plan if x["type"] == "highlight" and _letters(x["quote"]) == _letters(e["quote"])]
            if same:  # both axes can quote the same words
                same[0]["comment"] += "\n\n" + comment
            else:
                plan.append(
                    dict(
                        page=e["page"],
                        quote=e["quote"],
                        type="highlight",
                        author=AUTHOR,
                        comment=comment,
                        color=COLORS[e["axis"]],
                    )
                )
    return plan


def railmark(pdf, plan_file, *options):
    """Run RailMark on a plan and return its result for each entry."""
    run = subprocess.run(
        ["railmark", str(pdf), "--apply-markup", str(plan_file), *options], capture_output=True, encoding="utf-8"
    )
    try:
        return json.loads(run.stdout)
    except ValueError:
        raise SystemExit("railmark failed: " + (run.stderr or run.stdout)[:400]) from None


def place(plan, dry_run, turns=4):
    """Repair quotes RailMark cannot place. Returns the entries that fit and the ones given up on.

    A quote can sit on the next page, or run across a footnote or a header. So move it to the page
    RailMark names, or else shorten it, and drop it only when neither works.
    """
    plan, lost = list(plan), []
    for turn in range(turns + 1):
        if not plan:
            break
        failed = [(e, r.get("error") or "") for e, r in zip(plan, dry_run(plan)) if not r.get("success")]
        if not failed:
            break
        for entry, error in failed:
            words = entry["quote"].split()
            if turn < turns and (m := re.search(r"occurs on page (\d+)", error)):
                entry["page"] = int(m[1])
            elif turn < turns - 1 and len(words) > 5:
                entry["quote"] = " ".join(words[: max(5, len(words) // 2)])
            else:
                lost.append(entry)
        plan = [e for e in plan if not any(e is x for x in lost)]
    return plan, lost


def apply(pdf, plan, plan_file, output):
    """Write the marked copy. The original PDF is not changed. Returns (placed, lost)."""

    def run(items, *options):
        plan_file.write_text(json.dumps(dict(entries=items), ensure_ascii=False, indent=1), encoding="utf-8")
        return railmark(pdf, plan_file, *options)

    placed, lost = place(plan, lambda items: run(items, "--dry-run"))
    if placed:
        run(placed, "-o", str(output))
    return placed, lost
