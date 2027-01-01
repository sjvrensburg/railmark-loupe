# Calibration

How the cutoffs were set, and how well they did on theses kept aside. Done on 1 January 2027.

The cutoffs hold for this combination only:

- **Judge:** `claude-opus-5-5`, through Claude Code with no tools or settings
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
3. The test half is scored once, after the cutoffs are written down.
4. "From notes" versions are left out if their notes copied too much of the original wording. This removed five.

These rules gave **16 for wording** and **23 for ideas**. A score at or above the cutoff is flagged.

## Results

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

## Two further checks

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
- Passages with many formulas or statistics, apart from the whole theses above.
- Whether the judge's reasons are right.
- Whether the judge had seen any of these theses, which are public, in training.
