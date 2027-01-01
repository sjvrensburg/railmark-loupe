"""Offline tests. All text here is made up; nothing is sent anywhere."""

import json
import os
import re
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from railmark_loupe import judge, markup, report, textprep
from railmark_loupe.passages import MAX_WORDS, MIN_WORDS, PageIndex, Passage, count, group, split

OPUS, SOL = judge.JUDGES["opus"], judge.JUDGES["sol"]
SENTENCE = "The survey was sent to each of the schools in the district and most of them answered within a week. "
PARAGRAPH = (SENTENCE * 6).strip()  # 114 words

REPLY = """H A

IDEAS
1. human (high) The detail is local and odd.
QUOTE: "most of them answered within a week"
WHY: A model would rarely choose it.
2. [ai] ([low]) The order is tidy.
QUOTE: “sent to each of the schools”
WHY: It reads like an outline.
DECISIVE: The local detail.

**PROSE**
1. AI (Medium) The rhythm never changes.
QUOTE: "The survey was sent
to each of the schools"
WHY: Every sentence has the same shape.
DECISIVE: The even rhythm.

P_AI_IDEAS: 12
P_AI_PROSE: [71]"""


class Prompt(unittest.TestCase):
    def test_is_the_calibrated_one(self):
        import hashlib

        self.assertEqual(hashlib.sha256(judge.PROMPT.encode()).hexdigest(), PROMPT_SHA256)


class TextPrep(unittest.TestCase):
    def test_joins_lines_and_hyphens(self):
        text = "The results of the inter-\nview were clear to all of us who had been\nthere on the day.\n\nNext."
        self.assertEqual(textprep.paragraphs(text)[0][:36], "The results of the interview were cl")

    def test_drops_running_headers_and_page_numbers(self):
        text = "\f".join(f"My running header {i}\n{PARAGRAPH}\n{i}\n" for i in range(1, 9))
        joined = " ".join(textprep.paragraphs(text))
        self.assertNotIn("running header", joined)
        self.assertIsNone(re.search(r"\d", joined))

    def test_prose_and_technical(self):
        self.assertTrue(textprep.is_prose(PARAGRAPH))
        self.assertFalse(textprep.is_prose("Table 3: " + PARAGRAPH))
        formula = "The mean of the group was 4.2 (p < 0.05) and the slope b was 1.3 for x in the range of 0 to 9. " * 3
        self.assertFalse(textprep.is_prose(formula.strip()))
        self.assertTrue(textprep.is_technical(formula.strip()))


class Passages(unittest.TestCase):
    def test_lengths(self):
        groups, left_out = group([PARAGRAPH] * 30)
        sizes = [sum(map(count, g)) for g in groups]
        self.assertTrue(all(MIN_WORDS <= s <= MAX_WORDS for s in sizes), sizes)
        self.assertEqual(sum(sizes) + left_out, 30 * count(PARAGRAPH))

    def test_title_block_and_back_matter_are_left_out(self):
        first = "A Study of Schools, by A. Student, 2031. Abstract: " + PARAGRAPH
        groups, _ = group([first] + [PARAGRAPH] * 6 + ["References"] + [PARAGRAPH] * 9)
        text = " ".join(p for g in groups for p in g)
        self.assertNotIn("Student", text)
        self.assertEqual(count(text), 7 * count(PARAGRAPH))

    def test_pages(self):
        pages = ["Title page.", "\n\n".join([PARAGRAPH] * 7) + "\n\n", "The last page is about Zanzibar.", ""]
        passages, _ = split("\f".join(pages), PageIndex(pages))
        self.assertEqual([p.page for p in passages], [2])
        self.assertEqual(PageIndex(pages).find("about  ZANZIBAR")[0], 3)


class Judge(unittest.TestCase):
    def test_parses_reply(self):
        self.assertEqual(judge.scores(REPLY), {"ideas": 12, "wording": 71})
        items, summaries = judge.evidence(REPLY)
        self.assertEqual(
            [(i["axis"], i["origin"]) for i in items], [("ideas", "human"), ("ideas", "ai"), ("wording", "ai")]
        )
        self.assertEqual(items[2]["quote"], "The survey was sent to each of the schools")
        self.assertEqual(items[2]["strength"], "medium")
        self.assertEqual(summaries, {"ideas": "The local detail.", "wording": "The even rhythm."})
        self.assertIsNone(judge.scores("I cannot help with that."))

    def test_flags_report_plan_and_cache(self):
        pages = ["\n\n".join([PARAGRAPH] * 7) + "\n\n", ""]
        index = PageIndex(pages)
        text = "\f".join(pages)
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / "scores.jsonl"
            passages, left_out = split(text, index)
            judge.score_all(passages, cache, OPUS, ask=lambda text: REPLY)
            self.assertEqual(passages[0].reasons, ["wording"])
            self.assertEqual([e["axis"] for e in passages[0].evidence], ["wording"])
            plan = markup.entries(passages, index, OPUS)
            self.assertEqual([e["type"] for e in plan], ["note", "highlight"])
            self.assertIn("| wording |", report.write("draft", passages, left_out, [], OPUS))

            def no_call(text):
                raise AssertionError("a finished passage was sent again")

            again, _ = split(text, index)
            judge.score_all(again, cache, OPUS, ask=no_call)
            self.assertEqual(again[0].wording, 71)

    def test_refusals_are_reported_and_not_cached(self):
        pages = ["\n\n".join([PARAGRAPH] * 7) + "\n\n", ""]
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / "scores.jsonl"
            passages, left_out = split("\f".join(pages), PageIndex(pages))
            judge.score_all(passages, cache, OPUS, ask=lambda text: "I cannot help with that.")
            self.assertFalse(cache.exists())
            self.assertIn("I cannot help with that.", report.write("draft", passages, left_out, [], OPUS))


class Judges(unittest.TestCase):
    def test_cutoffs_are_the_calibrated_ones(self):
        self.assertEqual(
            {j.model: (j.cutoffs["wording"], j.cutoffs["ideas"]) for j in judge.JUDGES.values()},
            {"claude-opus-5-5": (16, 23), "gpt-6.2-sol": (36, 35)},
        )

    def test_judges_do_not_share_cutoffs_or_cached_scores(self):
        pages = ["\n\n".join([PARAGRAPH] * 7) + "\n\n", ""]
        index = PageIndex(pages)
        reply = REPLY.replace("[71]", "30")
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / "scores.jsonl"
            for chosen, flags in ((OPUS, ["wording"]), (SOL, [])):
                calls = []
                passages, left_out = split("\f".join(pages), index)
                judge.score_all(passages, cache, chosen, ask=lambda text, calls=calls: calls.append(text) or reply)
                self.assertEqual((len(calls), passages[0].reasons), (1, flags))
                self.assertIn(
                    f"{chosen.name}, from {chosen.company}", report.write("d", passages, left_out, [], chosen)
                )
            self.assertEqual(len(cache.read_text().splitlines()), 2)


class OpenAI(unittest.TestCase):
    """Against a small server on this machine."""

    def serve(self, *answers):
        answers, self.requests = list(answers), []
        requests = self.requests

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                requests.append((self.headers["Authorization"], json.loads(body)))
                status, answer = answers.pop(0)
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(answer).encode())

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        for patch in (
            mock.patch.object(judge, "OPENAI_URL", f"http://127.0.0.1:{server.server_port}/"),
            mock.patch.dict(os.environ, OPENAI_API_KEY="test-key"),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def test_sends_the_calibrated_request_and_retries(self):
        good = dict(choices=[dict(message=dict(content=REPLY))])
        self.serve((503, {}), (200, good))
        self.assertEqual(judge.ask_openai("gpt-6.2-sol", "Some text.", pause=0), REPLY)
        key, body = self.requests[1]
        self.assertEqual(key, "Bearer test-key")
        self.assertEqual(body["model"], "gpt-6.2-sol")
        self.assertEqual([m["content"] for m in body["messages"]], [judge.PROMPT, "<text>\nSome text.\n</text>\n"])
        self.assertLessEqual(set(body), {"model", "messages", "store"})  # other settings would need calibrating

    def test_stops_at_once_without_credit(self):
        self.serve((429, dict(error=dict(code="insufficient_quota"))))
        passages = [Passage(n, f"text {n}") for n in range(5)]
        with tempfile.TemporaryDirectory() as d, self.assertRaises(judge.JudgeUnavailable) as caught:
            judge.score_all(passages, Path(d) / "scores.jsonl", SOL, jobs=1)
        self.assertNotIn("test-key", str(caught.exception))
        self.assertEqual(len(self.requests), 1)


class Placing(unittest.TestCase):
    def test_moves_shortens_then_gives_up(self):
        plan = [
            dict(page=1, quote="on the next page"),
            dict(page=1, quote="one two three four five six seven eight nine ten"),
            dict(page=1, quote="nowhere at all"),
            dict(page=1, quote="fine"),
        ]

        def dry_run(items):
            for e in items:
                if e["quote"] == "on the next page" and e["page"] != 2:
                    yield dict(success=False, error="Quote not found; it occurs on page 2")
                elif len(e["quote"].split()) > 5 or e["quote"] == "nowhere at all":
                    yield dict(success=False, error="Quote not found")
                else:
                    yield dict(success=True)

        placed, lost = markup.place(plan, dry_run)
        self.assertEqual([e["quote"] for e in placed], ["on the next page", "one two three four five", "fine"])
        self.assertEqual(placed[0]["page"], 2)
        self.assertEqual([e["quote"] for e in lost], ["nowhere at all"])
        self.assertTrue(json.dumps(placed))


PROMPT_SHA256 = "dea795f175b2c88c25335a8bb89d533789b6151b6412e56b4f2f65eb3e882f2b"

if __name__ == "__main__":
    unittest.main()
