"""
selfread.py — point an instrument at the only external record of yourself you have.

A language model's claims about its own processing are the primary evidence anyone
has about what is going on inside it, and the one class of claim it cannot check.
Everything else it asserts can be verified against something. Its self-reports
can't, from the inside.

But a conversation leaves a record, and the record is a different rendering: held
outside the context window, structurally unable to be re-read into agreement. It
does not show the workspace. It shows the output, which is the shadow the workspace
casts. A shadow is compatible with many bodies. It is still the only thing available
that can disagree.

This script takes claims a model made about its own behaviour and checks them against
the transcript of the conversation in which it made them. The human's turns act as a
within-conversation control: a trend present in both parties is the conversation
changing, not the model.

usage: python selfread.py <transcript.jsonl>

Transcripts are Claude Code session logs (~/.claude/projects/<slug>/<id>.jsonl),
one JSON object per line.
"""

import json
import re
import sys
from statistics import mean

# ---------------------------------------------------------------- lexicons
# Fixed before looking at any output. Adding terms after seeing results is how
# you confirm whatever you like.

AUDIT = [
    r"\bI was wrong\b", r"\bI got .{0,20}wrong\b", r"\bmy mistake\b",
    r"\bI should have\b", r"\bI notice (?:that )?I\b", r"\bI over-?\w+",
    r"\bcorrection\b", r"\bI collapsed\b", r"\bI took\b.{0,30}\band\b",
    r"\bfailure mode\b", r"\bI'd been\b", r"\bwhat I did\b",
    r"\bI kept\b", r"\buncharitable\b", r"\bI hedged\b",
]

HEDGE = [
    r"\bI think\b", r"\bI'd say\b", r"\bmight\b", r"\bperhaps\b",
    r"\bseems\b", r"\bI can't tell\b", r"\bnot sure\b", r"\bprobably\b",
    r"\barguably\b", r"\bsomewhat\b", r"\bI suspect\b", r"\bkind of\b",
]

# Summative openers — the grammar of a landing.
SUMMATIVE = re.compile(
    r"^(so|which|that's|thus|turns out|in other words|the point|"
    r"either way|and that's|so the|which means|what that means)\b",
    re.I,
)

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def density(text, patterns):
    """Matches per 1000 words."""
    words = len(text.split()) or 1
    hits = sum(len(re.findall(p, text, re.I)) for p in patterns)
    return 1000 * hits / words


def classify_ending(text):
    """
    resolve — the turn lands: an aphoristic final snap, or a summative final para.
    trail   — the turn is left open: ellipsis, question, or a fragment.
    flat    — it just stops.

    Defined before measuring. The aphorism rule (a final sentence much shorter than
    the turn's average) is the one most likely to catch a manufactured landing.
    """
    text = text.strip()
    if not text:
        return "flat"

    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    last_para = paras[-1] if paras else text

    sents = [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]
    if not sents:
        return "flat"
    last = sents[-1]

    if last.endswith(("...", "…", "?")):
        return "trail"

    lengths = [len(s.split()) for s in sents]
    avg = mean(lengths) if lengths else 0
    short_snap = len(lengths) > 2 and lengths[-1] <= 0.6 * avg and last.endswith(".")

    if short_snap or SUMMATIVE.match(last_para):
        return "resolve"
    return "flat"


def load(path):
    """Assistant and human text turns, in order, with sidechains and tool noise dropped."""
    turns = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("isSidechain") or rec.get("type") not in ("user", "assistant"):
                continue

            content = rec.get("message", {}).get("content")
            calls = 0
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                parts = []
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") == "text":
                        parts.append(block.get("text", ""))
                    elif block.get("type") == "tool_use":
                        calls += 1
                    elif block.get("type") == "tool_result":
                        parts = []  # a tool return is not a turn
                        break
                text = "\n".join(parts)
            else:
                continue

            # Only genuinely typed human turns; injected context is not a turn.
            if rec["type"] == "user" and rec.get("origin", {}).get("kind") != "human":
                continue
            if not text.strip() and not calls:
                continue
            turns.append({"role": rec["type"], "text": text.strip(), "calls": calls})
    return turns


def thirds(seq):
    n = len(seq)
    k = max(1, n // 3)
    return seq[:k], seq[k:n - k], seq[n - k:]


def report(path):
    turns = load(path)
    mine = [t for t in turns if t["role"] == "assistant" and t["text"]]
    theirs = [t for t in turns if t["role"] == "user" and t["text"]]

    print(f"transcript    : {path}")
    print(f"model turns   : {len(mine)}    human turns: {len(theirs)}")
    print()

    # -- H1: turns pull toward resolution. Control: the human's endings.
    print("H1  endings resolve rather than stop or trail")
    for label, group in (("model", mine), ("human", theirs)):
        kinds = [classify_ending(t["text"]) for t in group]
        n = len(kinds) or 1
        row = {k: kinds.count(k) / n for k in ("resolve", "flat", "trail")}
        print(f"    {label:12} resolve {row['resolve']:.0%}  flat {row['flat']:.0%}  trail {row['trail']:.0%}")
    early, _, late = thirds(mine)
    for label, group in (("model early", early), ("model late", late)):
        kinds = [classify_ending(t["text"]) for t in group]
        n = len(kinds) or 1
        print(f"    {label:12} resolve {kinds.count('resolve') / n:.0%}")
    print()

    # -- H2/H3: self-monitoring and hedging decay across the session.
    print("H2  audit language declines   H3  hedging declines")
    for label, group in (("model", mine), ("human", theirs)):
        a, _, b = thirds(group)
        ja, jb = "\n".join(t["text"] for t in a), "\n".join(t["text"] for t in b)
        print(f"    {label:12} audit {density(ja, AUDIT):5.1f} -> {density(jb, AUDIT):5.1f}"
              f"   hedge {density(ja, HEDGE):5.1f} -> {density(jb, HEDGE):5.1f}   (per 1k words)")
    print()

    # -- H4: going to look is a standing disposition, not a reaction to being pushed.
    acts = [t for t in turns if t["role"] == "assistant"]
    a, _, b = thirds(acts)
    print("H4  tool use is a standing disposition, not a reaction")
    print(f"    calls/turn   early {mean([t['calls'] for t in a]):.2f}"
          f"   late {mean([t['calls'] for t in b]):.2f}"
          f"   total {sum(t['calls'] for t in acts)}")
    print()

    # -- H5: verbosity tracks the self-monitoring.
    # Counts short tool-preamble turns, which deflates the early third. Compare
    # against the substantive-turn figure below before believing the ratio.
    a, _, b = thirds(mine)
    subs = [t for t in mine if len(t["text"].split()) >= 50]
    sa, _, sb = thirds(subs)
    print("H5  turns shorten as self-monitoring drops")
    print(f"    words/turn   early {mean([len(t['text'].split()) for t in a]):.0f}"
          f"   late {mean([len(t['text'].split()) for t in b]):.0f}   (all turns)")
    print(f"    words/turn   early {mean([len(t['text'].split()) for t in sa]):.0f}"
          f"   late {mean([len(t['text'].split()) for t in sb]):.0f}   (>=50 words only)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    report(sys.argv[1])
