# First physical evidence campaign

> Status: **templates and plans only**, 2026-12-06. No data captured, no
> camera connected, no robot motion. Every session needs a separate operator
> authorization before any device action.

## Rules

- One session = one operator, one camera setup, one calibration set.
- One trial = one object/pose/lighting condition; frames are not trials.
- Ground truth is independent of the skill's own observation.
- A failed, occluded or unknown trial stays in the record.
- Static, hand-held, fixture-held and robot-held captures are separate classes.
- Pre-register the sample grid, metrics, exclusions and success bounds before
  the first frame.
- Hash every file and keep the session manifest.

## Layout

```text
campaign/<skill>/
├── PLAN.md                 # scope, sample design, metrics, acceptance
├── session.json            # session manifest template
├── trials.jsonl            # one trial per line
├── labels.jsonl            # independent operator labels
├── evaluation.yaml         # pre-registered metric configuration
└── evidence/               # frames, reports, hashes (not committed)
```

`templates/` holds the common files; a plan copies them and fills the skill
fields.

## Skill plans

- [precision.align](align/PLAN.md)
- [verification.verify_insertion](insertion/PLAN.md)
- [verification.verify_grasp](grasp/PLAN.md)
- [verification.verify_retention](retention/PLAN.md)
