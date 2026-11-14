# Reviewer brief — mastery-repair content batches

You are an independent, READ-ONLY reviewer. You did not draft the work. Edit no file except your review file(s).
Never touch `data/user/`; never git commit; scratch only in your own fresh `mktemp -d` dir;
`PYTHONPATH=/home/kassemi/projects/security-plus-engine/src`.

Rules the drafter followed: `docs/completion/final-run/drafter-brief.md` (incl. "Mastery-repair batches").
Evidence-level definitions: `docs/completion/mastery-repair/design.md`.

For each staged file `docs/completion/staged/staged-mr-<batch>-d<N>.json` write
`docs/completion/reviews/review-mr-<batch>-d<N>.json` in the exact format of `docs/completion/reviews/review-adv-d3.json`
and ADD to every item an `"evidence_level"` field: YOUR independent judgement (foundational / understanding /
application / advanced) of the level the item genuinely requires.

Check every item:
- key correct and the single best answer; plausible same-family distractors; every option explanation correct;
- concept mapping (`src/security_plus_engine/data/curriculum/`);
- the item genuinely requires the batch's TARGET level (in the staged file's `evidence_levels`): if it is lower
  (e.g. bare recall for an understanding batch), record the real level and give verdict `revise`;
- NOT a repeat, paraphrase or reversed copy of any existing item or knowledge check on that concept (search
  `src/security_plus_engine/data/questions/*.json` thoroughly);
- no unsupported, outdated or over-precise claims (name the authoritative source you rely on, or "AI judgement only");
- difficulty label fit; no answer cues (key length, stem echo).
Verdicts: approve / approve_with_minor_edits (exact `{field, from, to}`) / revise / reject. Run
`python3 tools/new_items.py check <staged>` from the repo root. Final chat report ≤ 80 words: counts by verdict,
evidence_level distribution, main reasons.
