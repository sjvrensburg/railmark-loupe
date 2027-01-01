"""Command line: railmark-loupe DOCUMENT.pdf [-o OUTDIR]"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__, judge, markup, report
from .passages import PageIndex, split

DESCRIPTION = """\
Show which passages of a draft may read as AI-written to an examiner, and why.

Splits the running prose into passages of about 700 words, scores the wording and the ideas of each,
and writes OUTDIR/report.md and OUTDIR/<name>-marked.pdf (RailMark highlights and notes).

The text is sent to Anthropic, or to OpenAI with --judge sol. Only use it with the author's permission."""


def need(*programs):
    missing = [p for p in programs if not shutil.which(p)]
    if missing:
        sys.exit(f"Not found on PATH: {', '.join(missing)}. See the README for what to install.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="railmark-loupe", description=DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("pdf", type=Path)
    parser.add_argument(
        "-o", "--output", type=Path, metavar="OUTDIR", help="default: <name>-loupe, or <name>-loupe-sol"
    )
    parser.add_argument(
        "--judge",
        choices=judge.JUDGES,
        default="opus",
        help="opus: Claude Opus 5.5, through Claude Code (default); sol: GPT-6.2 Sol, through OpenAI's API, "
        "with your key in OPENAI_API_KEY",
    )
    parser.add_argument("-j", "--jobs", type=int, default=6, help="passages scored at once (default 6)")
    parser.add_argument("--no-markup", action="store_true", help="write the report only, no marked PDF")
    parser.add_argument("--dry-run", action="store_true", help="show the passages and coverage; send nothing")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if not args.pdf.is_file():
        sys.exit(f"No such file: {args.pdf}")
    chosen = judge.JUDGES[args.judge]
    if args.dry_run:
        need("pdftotext")
    else:
        need("pdftotext", *filter(None, [chosen.program, "" if args.no_markup else "railmark"]))
        if chosen.variable and not os.environ.get(chosen.variable):
            sys.exit(f"{chosen.variable} is not set. {chosen.name} needs an API key from {chosen.company}.")

    pdf, name = args.pdf.resolve(), args.pdf.stem
    run = subprocess.run(["pdftotext", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, encoding="utf-8")
    if run.returncode:
        sys.exit("pdftotext failed: " + run.stderr.strip()[:400])
    text = run.stdout
    pages = text.split("\f")  # pdftotext ends every page with a form feed
    if len(text.split()) < 60 * max(1, len(pages) - 1):
        sys.exit("Too little text in this PDF: it looks like a scan. Run OCR on it first.")

    index = PageIndex(pages)
    passages, left_out = split(text, index)
    print(
        f"{len(pages) - 1} pages, {len(passages)} passages, {sum(p.words for p in passages)} words to check "
        f"({sum(p.technical for p in passages)} technical passages), {left_out} words of prose-like text left out"
    )
    if args.dry_run:
        print(f"Nothing was sent. A full run sends these passages to {chosen.company} ({chosen.name}).")
        for p in passages:
            print(f"{p.number:3} p. {p.page}-{p.last_page} {p.words} words {'T ' if p.technical else ''}{p.text[:70]}")
        return
    if not passages:
        sys.exit("No stretch of running prose long enough to score.")

    out = args.output or Path(f"{name}-loupe" + ("" if args.judge == "opus" else f"-{args.judge}"))
    out.mkdir(parents=True, exist_ok=True)
    print(f"sending the passages to {chosen.company} ({chosen.name})")
    try:
        judge.score_all(passages, out / "scores.jsonl", chosen, args.jobs)
    except judge.JudgeUnavailable as error:
        sys.exit(f"Stopped. {error}\nFinished passages are kept, so the same command carries on from there.")
    if all(p.failed for p in passages):
        sys.exit("No passage could be scored. The judge replied: " + passages[0].failed)

    plan, lost = markup.entries(passages, index, chosen), []
    if plan and not args.no_markup:
        marked = out / f"{name}-marked.pdf"
        plan, lost = markup.apply(pdf, plan, out / "plan.json", marked)
        if plan:
            print(f"marked PDF: {marked} ({len(plan)} marks, {len(lost)} not placed)")
    summary = report.write(name, passages, left_out, lost, chosen)
    (out / "report.md").write_text(summary, encoding="utf-8")
    print(f"report: {out / 'report.md'}\n" + "\n".join(summary.splitlines()[2:4]))
