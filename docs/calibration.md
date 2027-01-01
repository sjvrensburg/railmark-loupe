# Calibration

How the cutoffs were set, and how well they did on theses kept aside. Done on 1 January 2027.

There are two judges, each with its own cutoffs:

| Judge | How it is asked | Wording | Ideas |
|---|---|---:|---:|
| `claude-opus-5-5` | Claude Code, with no tools or settings | 16 | 23 |
| `gpt-6.2-sol` | OpenAI's chat completions API, default settings | 36 | 35 |

They hold for this prompt and text only:

- **Prompt:** IdeaLens 2's system prompt plus our three lines asking for scores
- **Text:** running prose from PDFs, in passages of about 550–950 words

## The passages

**Human.** One passage from each of 330 theses and dissertations issued from 2008 to 2021, before ChatGPT. They
come from the open repositories of eight South African universities: Cape Town, Stellenbosch, the
Witwatersrand, KwaZulu-Natal, North-West, the Free State, the Western Cape and Nelson Mandela University.

**AI.** One version of every passage by Claude (Opus 5.5, Sonnet 5.5 or Haiku 5.5), and 24 more by GPT-6.2 Sol.
Each was made in one of four ways:

| Version | How it was made | Wording counts as | Ideas count as |
|---|---|---|---|
| Proofread | Only errors corrected | human | human |
| Polished | Rewritten to read better | AI | human |
| From notes | Written from rough notes that Claude made of the passage | AI | human |
| Fully AI | Written from the thesis title and the kind of section only | AI | AI |

Proofreading changed a median of 3% of the wording (0.2% to 8%), and polishing 30% (14% to 70%). This is measured word
by word between the two versions, for the Claude versions.

The texts belong to the theses' authors, so they are not in this repository, and neither are the AI versions
or the judge's replies, which quote them.

## Rules fixed before any score was seen

1. The thesis decides the half, so a passage and its AI versions are always in the same half: 180 theses to
   set the cutoffs, 150 to test them.
2. The cutoff for each axis is the lowest whole number that flags at most 1% of the human side of the first half.
3. The test half is scored once by each judge, after the cutoffs are written down.
4. "From notes" versions are left out if their notes copied too much of the original wording. This removed five.

For Opus, these rules gave **16 for wording** and **23 for ideas**. A score at or above the cutoff is flagged.

## Results for Claude Opus 5.5

Setting the cutoffs (180 theses):

| | Wrongly flagged | AI caught |
|---|---:|---:|
| Wording | 1 of 206 | 159 of 162 |
| Ideas | 0 of 313 | 51 of 55 |

Test (150 other theses):

| | Flagged for wording | Flagged for ideas |
|---|---:|---:|
| Human | 0 of 150 | 0 of 150 |
| Human, proofread by AI | 0 of 19 | 0 of 19 |
| Polished by AI (Claude) | 61 of 62 | 0 of 62 |
| Polished by AI (GPT) | 4 of 4 | 0 of 4 |
| From notes (Claude) | 32 of 32 | 0 of 32 |
| From notes (GPT) | 4 of 4 | 0 of 4 |
| Fully AI (Claude) | 36 of 36 | 34 of 36 |
| Fully AI (GPT) | 4 of 4 | 4 of 4 |

Wrong flags in the test: 0 of 169 for wording (95% upper bound 1.8%) and 0 of 271 for ideas (1.1%).

## Results for GPT-6.2 Sol

The same passages, prompt and rules, later on the same day. The rules gave **36 for wording** and **35 for ideas**. Opus's
cutoffs would not do: at 16, Sol flags 123 of the 206 human and proofread passages used to set the cutoffs.

Setting the cutoffs (180 theses):

| | Wrongly flagged | AI caught |
|---|---:|---:|
| Wording | 2 of 206 | 158 of 162 |
| Ideas | 3 of 313 | 55 of 55 |

Test (150 other theses):

| | Flagged for wording | Flagged for ideas |
|---|---:|---:|
| Human | 0 of 150 | 0 of 150 |
| Human, proofread by AI | 2 of 19 | 0 of 19 |
| Polished by AI (Claude) | 53 of 62 | 0 of 62 |
| Polished by AI (GPT) | 4 of 4 | 0 of 4 |
| From notes (Claude) | 32 of 32 | 1 of 32 |
| From notes (GPT) | 4 of 4 | 0 of 4 |
| Fully AI (Claude) | 36 of 36 | 36 of 36 |
| Fully AI (GPT) | 4 of 4 | 4 of 4 |

Wrong flags in the test: 2 of 169 for wording (95% upper bound 3.7%) and 1 of 271 for ideas (1.7%).

- **Light polishing.** All nine passages that Sol missed had 14% to 27% of their words changed. Below 30%, Sol flagged 20
  of 29 and Opus 29 of 29. From 30% up, Sol flagged all 37.
- **Proofread text.** In both wrong flags, proofreading had changed under 2% of the words, but the original had already
  scored 35 and 32. Of the 330 untouched human passages in both halves, Sol flagged one.

## Models that were not good enough

Each scored the same 60 passages from the first half, at Opus's cutoffs, with its default settings:

| | AI wording caught | of which polished | Human or proofread, wrongly flagged for wording |
|---|---:|---:|---:|
| Claude Opus 5.5 | 24 of 25 | 9 of 10 | 1 of 35 |
| DeepSeek Flash (V4.1) | 13 of 25 | 3 of 10 | 1 of 35 |
| DeepSeek V4 Pro | 13 of 25 | 2 of 10 | 5 of 35 |
| Qwen4-35B-A3B, about 3 bits, on a local computer | 22 of 25 | 7 of 10 | 3 of 35 |

Other cutoffs do not help, because these models give polished and human passages overlapping scores. A less compressed
Qwen 4 may do better and was not tried.

## Two further checks

Both were done with Opus only.

**Whole theses.** Four complete theses from 2012 to 2019, none of them in the sets above, went through the tool.
None of the 79 scored passages was flagged. The highest scores were 12 for wording and 10 for ideas. Of the 79,
41 were technical passages, which the cutoffs were not set on. The judge's safety filter refused three more.

**Partly AI passages.** In 24 human passages from the test half, the last part was replaced with text from the
AI version. Wording was flagged in 23 of 24 when a quarter of the passage was AI, and in 23 of 24 when half
was. The join may be a clue in itself, so real mixtures could be harder to spot.

## What was not tested

- AI ideas written up by a person. This needs real writers.
- AI models other than Claude and GPT, and GPT only on a few passages. Claude may find its own writing easier to
  recognise than that of other models.
- Paraphrasing tools, or anyone trying to avoid being flagged.
- Sol on whole theses, or on passages that are partly AI.
- Passages with many formulas or statistics, apart from the whole theses above.
- Whether the judge's reasons are right.
- Whether the judge had seen any of these theses, which are public, in training.
