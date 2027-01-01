"""The judge: Claude with IdeaLens 2's prompt, and the parser for its reply."""

import json
import re
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from importlib.resources import files

# The cutoffs belong to this exact model, prompt and passage length. Changing any of them means
# calibrating again (docs/calibration.md), which is why there is no --model option.
MODEL = "claude-opus-5-5"
CUTOFFS = {"wording": 16, "ideas": 23}  # a score at or above the cutoff is flagged

# IdeaLens's prompt is kept unmodified in its own file (Apache-2.0). Ours only adds the two scores.
PROMPT = files(__package__).joinpath("idealens_prompt.txt").read_text(encoding="utf-8") + (
    "\nAfter both sections, finish with two lines giving your probability from 0 to 100 that the origin is AI:"
    "\nP_AI_IDEAS: [number]\nP_AI_PROSE: [number]"
)
_AXES = {"IDEAS": "ideas", "PROSE": "wording"}
_ITEM = re.compile(
    r"^\s*\d\.\s*\[?(ai|human)\]?\s*\(\[?(\w+)\]?\)\s*(.*?)\n\s*QUOTE:\s*[\"“](.*?)[\"”]\s*\n"
    r"\s*WHY:\s*(.*?)(?=\n\s*\n|\n\s*\d\.|\nDECISIVE|\Z)",
    re.M | re.S,
)
_DECISIVE = re.compile(r"^\s*DECISIVE:\s*(.*?)(?=\n\s*\n|\nP_AI|\Z)", re.M | re.S)


def _one_line(text):
    return " ".join(text.split())


def ask(text, attempts=3):
    """Send one passage to Claude, with no tools, settings or saved session. Returns the raw reply."""
    command = ["claude", "-p", "--model", MODEL, "--tools", "", "--setting-sources", ""]
    command += ["--strict-mcp-config", "--no-session-persistence", "--system-prompt", PROMPT]
    reply = ""
    for _ in range(attempts):
        try:
            reply = subprocess.run(
                command,
                input=f"<text>\n{text}\n</text>\n",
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
                    origin=origin,
                    strength=strength,
                    observation=_one_line(observation),
                    quote=_one_line(quote),
                    why=_one_line(why),
                )
            )
        if m := _DECISIVE.search(body):
            summaries[axis] = _one_line(m[1])
    return items, summaries


def score_all(passages, cache, jobs=6, ask=ask):
    """Score passages in parallel. Finished ones are kept in `cache`, so a run can be resumed."""
    done = {}
    if cache.exists():
        for line in cache.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("model", MODEL) == MODEL:
                done[row["id"]] = row["reply"]
    lock = threading.Lock()

    def one(p):
        reply = done.get(p.key)
        if reply is None:
            reply = ask(p.text)
            if scores(reply):
                with lock, cache.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(id=p.key, model=MODEL, reply=reply), ensure_ascii=False) + "\n")
        result = scores(reply)
        if result is None:
            p.failed = _one_line(reply[:200]) or "no reply"
            return
        p.reply, p.ideas, p.wording = reply, result["ideas"], result["wording"]
        p.reasons = [axis for axis in CUTOFFS if result[axis] >= CUTOFFS[axis]]
        items, summaries = evidence(reply)
        p.evidence = [e for e in items if e["origin"] == "ai" and e["axis"] in p.reasons]
        p.summaries = {axis: s for axis, s in summaries.items() if axis in p.reasons and s}

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, passages))
