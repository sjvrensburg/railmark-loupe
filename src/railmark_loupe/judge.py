"""The judges: a model with IdeaLens 2's prompt, and the parser for its reply."""

import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from importlib.resources import files

AXES = ("wording", "ideas")

# IdeaLens's prompt is kept unmodified in its own file (Apache-2.0). Ours only adds the two scores.
PROMPT = files(__package__).joinpath("idealens_prompt.txt").read_text(encoding="utf-8") + (
    "\nAfter both sections, finish with two lines giving your probability from 0 to 100 that the origin is AI:"
    "\nP_AI_IDEAS: [number]\nP_AI_PROSE: [number]"
)
_AXES = {"IDEAS": "ideas", "PROSE": "wording"}
_ITEM = re.compile(
    r"^\s*\d\.\s*\[?((?i:ai|human))\]?\s*\(\[?(\w+)\]?\)\s*(.*?)\n\s*QUOTE:\s*[\"“](.*?)[\"”]\s*\n"
    r"\s*WHY:\s*(.*?)(?=\n\s*\n|\n\s*\d\.|\nDECISIVE|\Z)",
    re.M | re.S,
)
_DECISIVE = re.compile(r"^\s*DECISIVE:\s*(.*?)(?=\n\s*\n|\nP_AI|\Z)", re.M | re.S)


def _one_line(text):
    return " ".join(text.split())


class JudgeUnavailable(Exception):
    """The judge cannot be used at all (a bad key, no credit), so asking again is pointless."""


def _message(text):
    return f"<text>\n{text}\n</text>\n"


def ask_claude(model, text, attempts=3):
    """Send one passage to Claude Code, with no tools, settings or saved session. Returns the raw reply."""
    command = ["claude", "-p", "--model", model, "--tools", "", "--setting-sources", ""]
    command += ["--strict-mcp-config", "--no-session-persistence", "--system-prompt", PROMPT]
    reply = ""
    for _ in range(attempts):
        try:
            reply = subprocess.run(
                command,
                input=_message(text),
                capture_output=True,
                encoding="utf-8",
                timeout=240,
                cwd=tempfile.gettempdir(),  # away from any project instructions
            ).stdout
        except subprocess.TimeoutExpired:
            continue
        if scores(reply):
            break
    return reply


OPENAI_URL = "https://api.openai.com/v1/chat/completions"


def ask_openai(model, text, attempts=3, pause=3):
    """Send one passage to OpenAI's API, with the model's default settings. Returns the raw reply."""
    messages = [dict(role="system", content=PROMPT), dict(role="user", content=_message(text))]
    request = urllib.request.Request(
        OPENAI_URL,
        json.dumps(dict(model=model, messages=messages, store=False)).encode(),
        {"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
    )
    reply = ""
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(request, timeout=240) as response:
                message = json.load(response)["choices"][0]["message"]
            reply = message.get("content") or message.get("refusal") or ""
            if scores(reply):
                break
        except urllib.error.HTTPError as error:
            with error:
                body = error.read().decode(errors="replace")
            reply = f"OpenAI error {error.code}: {_one_line(body)[:300]}"
            if error.code in (400, 401, 403, 404) or "insufficient_quota" in body:
                raise JudgeUnavailable(reply) from None
            time.sleep(pause * 2**attempt)
        except (OSError, ValueError) as error:
            reply = f"OpenAI could not be reached: {error}"
            time.sleep(pause * 2**attempt)
    return reply


@dataclass(frozen=True)
class Judge:
    """A model and what was measured for it.

    The cutoffs belong to this exact model, the prompt and the passage length. Changing any of them means
    calibrating again (docs/calibration.md), which is why there is no option for another model.
    """

    name: str
    model: str
    company: str
    cutoffs: dict  # a score at or above the cutoff is flagged
    tested: str
    send: Callable
    program: str = ""
    variable: str = ""  # the environment variable with the key

    def ask(self, text):
        return self.send(self.model, text)


JUDGES = {
    "opus": Judge(
        name="Claude Opus 5.5",
        model="claude-opus-5-5",
        company="Anthropic",
        cutoffs={"wording": 16, "ideas": 23},
        tested="it wrongly flagged 0 of 169 passages for wording and 0 of 271 for ideas, and caught 141 of 142 with "
        "AI wording and 38 of 40 with AI ideas.",
        send=ask_claude,
        program="claude",
    ),
    "sol": Judge(
        name="GPT-6.2 Sol",
        model="gpt-6.2-sol",
        company="OpenAI",
        cutoffs={"wording": 36, "ideas": 35},
        tested="it wrongly flagged 2 of 169 passages for wording and 1 of 271 for ideas, and caught 133 of 142 with "
        "AI wording and 40 of 40 with AI ideas. It can miss light AI polishing: where under 30% of the words had "
        "changed, it caught 20 of 29.",
        send=ask_openai,
        variable="OPENAI_API_KEY",
    ),
}


def scores(reply):
    """The two scores as {'ideas': x, 'wording': y}, or None if either is missing."""
    found = {axis: re.search(rf"P_AI_{name}\W*\[?([\d.]+)", reply) for name, axis in _AXES.items()}
    return {axis: float(m[1]) for axis, m in found.items()} if all(found.values()) else None


def evidence(reply):
    """Evidence items, and the judge's one-line summary for each axis."""
    parts = re.split(r"(?m)^\W*(IDEAS|PROSE)\W*$", reply.replace("**", ""))
    items, summaries = [], {}
    for name, body in zip(parts[1::2], parts[2::2]):
        axis = _AXES[name]
        for origin, strength, observation, quote, why in _ITEM.findall(body):
            items.append(
                dict(
                    axis=axis,
                    origin=origin.lower(),
                    strength=strength.lower(),
                    observation=_one_line(observation),
                    quote=_one_line(quote),
                    why=_one_line(why),
                )
            )
        if m := _DECISIVE.search(body):
            summaries[axis] = _one_line(m[1])
    return items, summaries


def score_all(passages, cache, judge, jobs=6, ask=None):
    """Score passages in parallel. Finished ones are kept in `cache`, so a run can be resumed.

    Each row names its model, and only rows of this judge's model are used again.
    """
    ask = ask or judge.ask
    done = {}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["model"] == judge.model:
                done[row["id"]] = row["reply"]
    lock, stopped = threading.Lock(), threading.Event()

    def one(p):
        reply = done.get(p.key)
        if reply is None:
            if stopped.is_set():
                return
            try:
                reply = ask(p.text)
            except JudgeUnavailable:
                stopped.set()
                raise
            if scores(reply):
                with lock, cache.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(id=p.key, model=judge.model, reply=reply), ensure_ascii=False) + "\n")
        result = scores(reply)
        if result is None:
            p.failed = _one_line(reply[:200]) or "no reply"
            return
        p.reply, p.ideas, p.wording = reply, result["ideas"], result["wording"]
        p.reasons = [axis for axis in AXES if result[axis] >= judge.cutoffs[axis]]
        items, summaries = evidence(reply)
        p.evidence = [e for e in items if e["origin"] == "ai" and e["axis"] in p.reasons]
        p.summaries = {axis: s for axis, s in summaries.items() if axis in p.reasons and s}

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, passages))
