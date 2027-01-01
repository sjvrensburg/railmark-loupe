# railmark-loupe

A companion to [RailMark](https://github.com/sjvrensburg/railmark). It reads a draft thesis, dissertation or
paper, and shows its author which passages may read as AI-written to an examiner, and why. RailMark writes
the findings into a copy of the PDF as highlights and notes.

A loupe is the small lens used to check a proof before it goes to print. That is the intended use: the author,
or a supervisor working with them, looks at a draft before someone else does.

**A flag is an impression, not proof. Do not use this tool to decide whether someone committed misconduct.**

## What it does

1. Takes the running prose out of the PDF. It leaves out the title block, front matter, tables, references and
   appendices.
2. Splits the prose into passages of about 700 words.
3. Asks a judge, Claude Opus 5.5 or GPT-6.2 Sol, about two things separately for each passage: the **wording** (who
   wrote these sentences?) and the **ideas** (who chose these claims and this structure?). It uses the prompt of
   [IdeaLens 2](https://github.com/miyyer/IdeaLens-2), plus a request for a score from 0 to 100 for each.
4. Flags a passage when a score reaches the judge's cutoff. Each judge has its own, set on theses written before
   ChatGPT, see [Which judge?](#which-judge) and [Calibration](docs/calibration.md).
5. Writes two files:
   - `<name>-marked.pdf`, a copy with the findings marked. Yellow highlights are about wording, blue ones about
     ideas, and a note marks the start of each flagged passage. Each comment gives the judge's reason.
   - `report.md`, with the share of flagged passages, a table of all scores, and the reasons.

## Install

You need:

- Python 3.10 or later
- [RailMark](https://github.com/sjvrensburg/railmark#install)
- `pdftotext`, from poppler (`dnf install poppler-utils`, `apt install poppler-utils` or `brew install poppler`)
- For a judge, one of these:
  - [Claude Code](https://claude.com/claude-code), logged in to an account that can use Claude Opus 5.5 (the default)
  - an OpenAI API key with credit, in the environment variable `OPENAI_API_KEY`. A ChatGPT subscription does not
    include API credit.

Then, with [uv](https://docs.astral.sh/uv/) (or the same with `pipx install`):

```bash
uv tool install git+https://github.com/sjvrensburg/railmark-loupe
```

It has been used on Linux only.

## Use

```bash
railmark-loupe dissertation.pdf --dry-run    # which passages would be checked; sends nothing
railmark-loupe dissertation.pdf -o out/      # writes out/report.md and out/dissertation-marked.pdf
railmark-loupe dissertation.pdf -o out-sol/ --judge sol    # the same, with GPT-6.2 Sol
```

Each passage is one request, and counts against your Claude plan or your API credit. Finished passages are kept in
`out/scores.jsonl`, so if a run stops, run the same command again. That file and the report quote the
document, so treat them with the same care as the document itself.

A scanned PDF needs OCR first.

## Which judge?

| | `--judge opus` (default) | `--judge sol` |
|---|---|---|
| Model | Claude Opus 5.5 | GPT-6.2 Sol |
| The text goes to | Anthropic, through Claude Code | OpenAI, through its API |
| Flagged from | wording 16, ideas 23 | wording 36, ideas 35 |
| Wrongly flagged in the test | wording 0 of 169, ideas 0 of 271 | wording 2 of 169, ideas 1 of 271 |
| AI caught in the test | wording 141 of 142, ideas 38 of 40 | wording 133 of 142, ideas 40 of 40 |
| Cost | your Claude subscription or API credit, [see below](#subscription-or-api-key) | about 1 US cent per passage in January 2027 |

Opus is better at spotting light AI polishing. Where polishing had changed under 30% of the words, Opus flagged 29 of
29 test passages and Sol 20 of 29. Otherwise, choose the company you are content to send the text to.

**Don't compare the scores of the two judges.** Sol gives everything higher scores, which is why its cutoffs are higher.
There is no option for other models, because each needs its own calibration. Three that were tried, two from DeepSeek
and a compressed Qwen 4 on a local computer, were not reliable enough, see [Calibration](docs/calibration.md#models-that-were-not-good-enough).

### Subscription or API key?

- **Opus** uses whatever account Claude Code uses, also when another agent starts the tool. If you logged in with a
  Claude subscription, each passage counts towards its usage limits. But if `ANTHROPIC_API_KEY` is set in the
  environment, Claude Code [uses that key instead](https://code.claude.com/docs/en/authentication#authentication-precedence),
  without asking, and you pay per token. To use your subscription, run `unset ANTHROPIC_API_KEY` first.
  `claude auth status` shows the account in use.
- **Sol** always uses the key in `OPENAI_API_KEY` and is paid from your API credit, never from a ChatGPT subscription.

If Claude Code is set up to use a cloud provider, such as Amazon Bedrock, the text goes to that provider.

## Before you use it on someone's work

- **Get the author's permission.** The text is sent to Anthropic, or to OpenAI with `--judge sol`, so name the right one
  when you ask. For Anthropic, whether it may be used for training depends on the account, so check your
  [privacy settings](https://claude.ai/settings/data-privacy-controls). OpenAI
  [says](https://developers.openai.com/api/docs/guides/your-data) that it does not train on API data by default, and
  that it keeps logs for up to 30 days. Check your institution's rules too.
- **Look at the pattern, not at one flag.** The error rates are per passage, and a dissertation has dozens of
  passages. What matters is the share that is flagged, and where those passages sit.
- **AI polishing is usually enough to be flagged for wording. AI proofreading usually is not.** See below.
- **The reasons can be wrong.** They are a model's opinion. IdeaLens's authors checked the explanations of
  their own model and found 9% of the evidence items false. Nobody has measured this for the judge used here.

## Proofreading or polishing?

- **Proofreading** corrects spelling, grammar and punctuation, and leaves correct sentences alone. The sentences are
  still the author's. In the calibration it changed about 3% of the wording. Of the 19 test passages, Opus flagged
  none and Sol flagged 2. Among the 26 used to set the cutoffs, each flagged 1.
- **Polishing** rewrites sentences so that they read better, but keeps the points, facts and citations. Most of the
  sentences are then the AI's. It changed about 30% of the wording. Of the 66 test passages, Opus flagged 65
  for wording and Sol 57. Neither flagged any for ideas.

What counts is what the AI did, not what it was asked to do: a request to "proofread" can come back rewritten.
Whether either is allowed, and what must be declared, is for the institution to say.

## Skill for AI agents

[`.claude/skills/railmark-loupe/SKILL.md`](.claude/skills/railmark-loupe/SKILL.md) teaches Claude Code, or another
agent that reads skills, to run the tool and explain its report, including the difference above. To install it:

```bash
mkdir -p ~/.claude/skills
cp -r .claude/skills/railmark-loupe ~/.claude/skills/    # from a clone of this repository
```

## How well it works

On 150 test theses that played no part in setting the cutoffs, with the default judge, Opus:

| | Wrongly flagged | AI caught |
|---|---:|---:|
| Wording | 0 of 169 | 141 of 142 |
| Ideas | 0 of 271 | 38 of 40 |

With these counts, the true rate of wrong flags could still be as high as 1.8% of passages for wording and 1.1%
for ideas (95% upper bounds). For Sol, they could be as high as 3.7% and 1.7%. The AI passages came from Claude, apart from a few from GPT, and nothing was done to
disguise them. [Calibration](docs/calibration.md) has the method, the full table and what was not tested.

Known limits:

- **Technical text.** The cutoffs were not set on passages with many formulas or statistics. The report marks
  those with a T.
- **AI ideas written up by a person.** Not tested, because that needs real writers.
- **Other models and paraphrasing tools.** Not tested.
- **Writers in a second language.** The theses come from South African universities, where many authors write
  in a second language, but the authors' first languages were not recorded, so this was not measured separately.
- **Names and dates.** A recent date in a passage can raise its scores. The tool cuts everything up to the heading
  "Abstract" when it finds one near the start, and skips common front matter. Check the first passage
  with `--dry-run` if your document has neither.
- **English only.** The prose filter and the cutoffs are for English.

## Credit

The judge's prompt, and the idea of judging ideas and wording separately, come from IdeaLens by Rishanth
Rajendhran and co-authors. If you use this tool in research, please cite their work:

```bibtex
@misc{rajendhran2026idealens,
  title         = {{IdeaLens}: Detecting {AI} Ideas in Long-form Writing},
  author        = {Rajendhran, Rishanth and Choi, Minjoon and Russell, Jenna and Namuduri, Ramya and
                   B{\"o}l{\"o}ni-Turgut, Deniz and Karpinska, Marzena and Wieting, John and Iyyer, Mohit},
  year          = {2026},
  eprint        = {2610.06778},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2610.06778}
}

@misc{desai2026frontier,
  title         = {Frontier models need only one text to unmask its human or {AI} author},
  author        = {Desai, Atrey and B{\"o}l{\"o}ni-Turgut, Deniz and Brassington, Ty and Choi, Minjoon and
                   Russell, Jenna and Rajendhran, Rishanth and Emi, Bradley and Gonen, Hila and
                   Daum{\'e} III, Hal and Wieting, John and Karpinska, Marzena and Iyyer, Mohit},
  year          = {2026},
  eprint        = {2611.26216},
  archivePrefix = {arXiv},
  url           = {https://arxiv.org/abs/2611.26216}
}
```

This project does not use IdeaLens's own models, which are fine-tuned for the task. It gives their prompt to
Claude Opus 5.5 or GPT-6.2 Sol, so its results say nothing about how well theirs work. It is not affiliated with the authors
of IdeaLens, and they have not endorsed it.

## Development

```bash
PYTHONPATH=src python3 -m unittest discover tests    # offline, needs nothing installed
```

The model, the prompt, the passage length and the prose filter in `textprep.py` belong to the cutoffs. Changing any
of them means calibrating again.

## Licence

MIT, see [LICENSE](LICENSE). The IdeaLens prompt in `src/railmark_loupe/idealens_prompt.txt` is under the Apache
License 2.0, see [NOTICE](NOTICE) and [LICENSES/Apache-2.0.txt](LICENSES/Apache-2.0.txt).
