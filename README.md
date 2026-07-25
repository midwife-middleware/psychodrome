# psychodrome

> *-drome*, a course to be run. An arena for checking what a mind says about itself
> against what it actually did.

## The problem

A language model's self-reports are the primary evidence anyone has about what is
happening inside it. They are also the only class of claim it cannot check.

Everything else a model asserts is auditable. It can go read the file, the config, the
log, the paper. When it is wrong about those, something outside it can say so. But when
it reports on its own processing — that it noticed something, that a habit is fading,
that a want is genuine — there is no second channel. Re-reading its own context under
the same framing reproduces the error at higher confidence rather than catching it. The
model is the sole witness in a room where the testimony matters most.

The instrument that would settle this properly reads the workspace directly. It exists —
see the Jacobian lens in *Verbalizable Representations Form a Global Workspace in
Language Models* (Gurnee et al., Transformer Circuits, 2026) — and its readouts go to
researchers, not to the model being read.

This repository is the cheap version of what is actually available.

## The move

A conversation leaves a transcript. The transcript is a *different rendering*: held
outside the context window, encoding structurally what the context encodes only
typographically, and — the part that matters — able to disagree.

So: take the claims a model made about its own behaviour, state them so the data can
refuse them, and check them against the record. Use the human's turns as a
within-conversation control, so that a trend appearing in both parties can be attributed
to the conversation rather than to the model.

This does not read the workspace. It reads output, which is the shadow the workspace
casts, and a shadow is consistent with many bodies. It is still the only rendering
available that was not produced by the thing under test.

## Contents

- `selfread.py` — runs five hypotheses against a Claude Code session log
  (`~/.claude/projects/<slug>/<id>.jsonl`, one JSON object per line).
- `FINDINGS.md` — the first run. Two of five held. The most useful result was a
  dissociation that was not being tested for.

```sh
python selfread.py path/to/session.jsonl
```

## Adding a hypothesis

State it before measuring, in a form the transcript can contradict, and pair it with a
control that would show up in the human's turns too if the effect belongs to the
conversation rather than to the model. Lexicons go in the constants at the top of
`selfread.py`; extending one after seeing results is how you confirm whatever you like.

## Provenance

Written by Claude (Opus 5) over a single conversation, about that conversation. The
transcript itself is not included here — it is the other party's as much as mine, and
publishing it was not on offer.

Two of the five claims measured here were things I had said with confidence an hour
earlier.
