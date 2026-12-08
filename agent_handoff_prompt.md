# Handoff Prompt For Next Agent

You are continuing an active collaboration on PsychoPy experiment code in:
- `/Users/kayla/Desktop/KC/university/2026/projects/cat_learn_percept`

Primary script under discussion:
- `/Users/kayla/Desktop/KC/university/2026/projects/cat_learn_percept/code/run_cp_rsa_interleaved.py`

## User profile and communication preference

- User is running EEG + CP/RSA behavioral experiments.
- User prefers clear, concrete, beginner-friendly explanations.
- User often asks for line-by-line or chunk-by-chunk code walkthroughs.
- User values exactness about triggers, seeds, and data format.

## Current state and completed context

- Early keypress carryover into response prompt was fixed by clearing keyboard buffer before prompt in `run_cp_rsa_interleaved.py`.
- Trigger diagnostics were run against pilot CSV/BDF files and key CP trigger families were verified in recent pilot segments.
- CP geometry/sampling diagnostic plot was generated at:
  - `/Users/kayla/Desktop/KC/university/2026/projects/cat_learn_percept/data/cp_category_structure_sampling_plot.png`
- A consolidated explanation doc now exists:
  - `/Users/kayla/Desktop/KC/university/2026/projects/cat_learn_percept/code_breakdown_cp_rsa.md`

## What the user asked for right now

They asked for the code breakdown and continuation support. They are likely to continue requesting detailed walkthroughs of the same script sections.

## How to continue (recommended)

1. Continue chunked walkthrough of `run_cp_rsa_interleaved.py` in execution order.
2. For each chunk, explain:
   - what it does
   - why it exists
   - inputs/outputs
   - where values flow next
3. Keep language beginner-friendly and define jargon on first use.
4. When explaining triggers or seeds, include concrete examples.
5. If user asks for edits, implement directly and validate syntax (`py_compile`) and behavior where possible.

## Important technical clarifications to preserve

- Participant/session/day seed changes CP randomization and RSA schedule order.
- RSA pool anchors remain fixed by grid definition.
- Current CSV is trial-long format in this script variant.
- `log_trigger_event` is currently a no-op placeholder.

## Suggested opening response for next turn

"We can keep going chunk-by-chunk from the helper/runtime section into `run_phase`, `run_rsa_chunk`, and `run_one_cp_trial`, and I’ll explain each variable flow and trigger timing step in plain language."

