---
name: railmark-loupe
description: >-
  Checks a draft thesis, dissertation or paper (PDF) for passages that may read as AI-written to an
  examiner, and explains why, using the railmark-loupe CLI, which writes the findings into a copy of
  the PDF as RailMark highlights and notes. Use when asked "does this read as AI?", "would an external
  examiner think this is AI-written?", "check my dissertation for AI-sounding passages", or to explain a
  railmark-loupe report, its scores or its flags. Also use for questions about the difference between AI
  proofreading and AI polishing, or between wording and ideas, in such a report. Not for deciding whether
  someone committed misconduct, not for plagiarism checking, and not for general editing or proofreading
  of a PDF (use railmark-markup-plan for that).
---

# railmark-loupe

`railmark-loupe` scores passages of about 700 words for how AI-like their wording and their ideas
seem, and marks the flagged ones in a copy of the PDF. It is a companion to
[RailMark](https://github.com/sjvrensburg/railmark). It helps an author see their draft as an examiner might.
**A flag is an impression, not proof.**

## Before you run it

1. **Permission.** The document's text is sent to the company behind the judge: Anthropic by default, OpenAI with
   `--judge sol`. If the user is not the author, ask whether the author has agreed to that company. Don't run it
   until they say yes. `--dry-run` sends nothing, so it is always safe.
2. **Purpose.** If the user wants to use the result to accuse or penalise someone, say that the tool is not
   fit for that, and why: it gives a model's impression, and its error rates were measured on a limited set of texts.
3. **Programs.** `railmark-loupe --version` must work. If it is missing, offer to install it:
   ```bash
   uv tool install git+https://github.com/sjvrensburg/railmark-loupe    # or: pipx install git+...
   ```
   It also needs `railmark`, `pdftotext` (poppler) and, for the judge, a logged-in `claude` or, with `--judge sol`, an
   OpenAI API key in `OPENAI_API_KEY`. Never ask the user to paste the key into the chat. The
   [README](https://github.com/sjvrensburg/railmark-loupe#install) has the details.

## Choose the judge

Use the default, Claude Opus 5.5, unless the user prefers OpenAI or has no Claude account. `--judge sol` uses GPT-6.2
Sol. Tell the user that Sol can miss light AI polishing, and that the scores of the two judges can't be compared.
Don't switch judges to get a nicer result. No other models can be used: each needs its own calibration.

## Run it

```bash
railmark-loupe draft.pdf --dry-run      # passages, pages and coverage; sends nothing
railmark-loupe draft.pdf -o out/        # out/report.md and out/draft-marked.pdf
railmark-loupe draft.pdf -o out-sol/ --judge sol    # the same, with GPT-6.2 Sol through OpenAI
```

1. Do the dry run first. Tell the user how many passages will be checked, since each is one request
   on their Claude plan or, with Sol, about 1 US cent of API credit. Look at the start of passage 1: if it shows a title, a name or a date, warn the user, because
   those can raise the scores.
2. Run it in full. If it stops, run the same command again: finished passages are kept in `out/scores.jsonl`.
3. If it says the PDF looks like a scan, the PDF needs OCR first.
4. Read `out/report.md` and tell the user:
   - the share of passages flagged for wording, and the share flagged for ideas;
   - where the flagged passages sit (one chapter, or spread out);
   - how much was not checked, and which passages are technical (T) or have no score;
   - where the marked PDF is.

Don't change the cutoffs, the model or the prompt. They belong together. Don't score text yourself and present it
as this tool's result.

The report and `scores.jsonl` quote the document. Don't upload, publish or commit them.

## What the results mean

Each passage gets two scores from 0 to 100. Higher means more AI-like.

| | The question it asks | Flagged from: Opus | Sol |
|---|---|---:|---:|
| **Wording** (yellow) | Who wrote these sentences? | 16 | 36 |
| **Ideas** (blue) | Who chose these claims, examples and this structure? | 23 | 35 |

The report names the judge that was used.

- A score is the judge's own estimate, not a measured probability. A score of 30 does not mean that 30% of the
  passage is AI, or that there is a 30% chance of AI.
- The cutoffs are low because passages from theses written before ChatGPT almost never scored that high.
- Wording flagged and ideas not flagged is the pattern of a person's own content that an AI rewrote or wrote up
  from notes.
- One flagged passage in a long document means little. Look at the share and the pattern.
- The reasons in the comments are a model's opinion and can be wrong.

## Proofreading or polishing?

Explain this whenever wording is flagged, or when the user asks. It is the difference that matters most to
students, because **polishing is usually flagged and proofreading rarely is**.

| | AI proofreading | AI polishing |
|---|---|---|
| What the AI does | Corrects spelling, grammar and punctuation. Leaves correct sentences alone. | Rewrites sentences so that they read better. Keeps the points, facts and citations. |
| A typical request | "Fix the language errors in this text and change nothing else." | "Improve the academic writing of this section." |
| Whose sentences are they afterwards? | The author's | Mostly the AI's |
| Wording changed in the calibration | About 3%, never more than 8% | About 30%, never less than 14% |
| Flagged for wording in the test, Opus | 0 of 19 passages | 65 of 66 passages |
| Flagged for wording in the test, Sol | 2 of 19 passages | 57 of 66 passages |
| Flagged for ideas in the test, both | 0 of 19 | 0 of 66 |

An example, made up for this page:

- **Original:** "The learners was not given enough time, which effect there marks."
- **Proofread:** "The learners were not given enough time, which affected their marks."
- **Polished:** "Insufficient time allocation emerged as a key constraint, adversely affecting learner performance."

Points to get across:

- Proofreading is not a guarantee: among the passages used to set the cutoffs, each judge flagged 1 of 26 proofread ones.
- No flag is not a guarantee either: Sol missed 9 of the 29 test passages where polishing had changed under 30% of
  the words. Opus missed none of those.
- What counts is what the AI did, not what the user asked for. A request to "proofread" can still come back
  rewritten. To find out, compare the two versions: if sentences that were already correct have changed, it was polishing.
- Nothing between 8% and 14% changed was tested, so there is no sharp line.
- A wording flag can't tell polishing from text written by an AI from scratch. The ideas score helps with that, but it
  can't settle it.
- Whether proofreading or polishing is allowed, and what must be declared, is decided by the institution. Tell
  the user to check its rules. Don't guess them.

## If the user wants to fix a flagged passage

- Suggest that the author goes back to their own notes or earlier draft and writes the passage again in their own words,
  or declares the AI use if the rules ask for that. They should be able to explain and defend it either way.
- Offer to discuss a passage, point out what is vague, or ask questions that help them write it.
- Don't rewrite the passage yourself to lower the score. That replaces their wording with yours, which is what
  got it flagged, and it hides the AI use instead of dealing with it.

## Install this skill

```bash
git clone --depth 1 https://github.com/sjvrensburg/railmark-loupe /tmp/railmark-loupe-skill
mkdir -p ~/.claude/skills
cp -r /tmp/railmark-loupe-skill/.claude/skills/railmark-loupe ~/.claude/skills/
rm -rf /tmp/railmark-loupe-skill
```

How the numbers were measured:
[calibration](https://github.com/sjvrensburg/railmark-loupe/blob/main/docs/calibration.md).
