# CP + RSA Code Breakdown

This document consolidates the walkthrough discussion for:
- `code/run_cp_rsa_interleaved.py`

It is written for readers who are new to Python classes and experiment code structure.

## 1) Script purpose and top structure

At the top of the file, the script describes the protocol it runs:
- CP with 24 practice and 204 main trials
- RSA interleaved at CP main checkpoints
- fixed RSA pool (7x7 grid)
- EEG trigger support

The file is arranged as:
1. imports
2. trigger and EEG interface definitions
3. experiment constants (the “control panel”)
4. helper functions
5. top-to-bottom execution under `if __name__ == '__main__':`

## 2) What a class is, and why `EEGPort` is one

A class bundles:
- state (data that persists), and
- methods (functions that operate on that state)

`EEGPort` is a class because the script needs to remember EEG-port state across the whole run:
- whether EEG is enabled
- port object if hardware init succeeded
- default pulse width
- when to clear a pulse back to zero

### `EEGPort` attributes

Attributes are variables stored on the object itself:
- `self.win`
- `self.enabled`
- `self.default_ms`
- `self._port`
- `self._clear_at`

### `EEGPort` methods

Methods are functions inside the class:
- `__init__`: setup and try opening parallel port
- `flip_pulse`: schedule a trigger on next screen flip
- `pulse_now`: send a trigger immediately
- `update`: clear trigger back to 0 once pulse width elapsed
- `close`: final cleanup

### Why this design helps

- centralizes EEG logic in one place
- keeps the main experiment flow readable
- avoids repeated boilerplate and global-variable sprawl
- supports graceful fallback if EEG hardware is unavailable

## 3) Key constants and where they are used

## CP schedule

- `CP_PRACTICE_N`: target total practice trials; checked against split and final list length.
- `CP_PRACTICE_FAR_N`: number of far-distance practice trials.
- `CP_PRACTICE_MODERATE_N`: number of moderate practice trials.
- `CP_MAIN_REPS_PER_CELL`: repetitions per main condition cell.
- `CP_MAIN_RSA_CHECKPOINTS`: main-trial indices where RSA points are interleaved.

## RSA schedule

- `RSA_CHUNKS_PER_POINT`: chunks per RSA point.
- `RSA_BLOCKS`: total RSA chunks.
- `RSA_POOL_GRID_N`: grid dimension used to build pool.
- `RSA_POOL_SIZE`: derived pool size (`grid_n * grid_n`).
- `RSA_REPEATS_PER_ITEM`: repeats per pool item.
- `RSA_TOTAL_TRIALS`: derived RSA trial count.
- `RSA_SOA_SEC`: RSA stimulus-onset-asynchrony.
- `RSA_POOL_SEED`: pool label/seed for parity metadata.
- `RSA_POOL_X_MIN/MAX`, `RSA_POOL_Y_MIN/MAX`: pool bounds in stimulus space.
- `SAVE_RSA_POOL_PLOT`: optional pool plot switch.

## CP timing

- `ITI_SEC`, `ITI_JITTER_SEC`: ITI base and jitter.
- `INTERVAL_SEC`: duration for each stimulus presentation segment.
- `PAIR_GAP_SEC`: blank between A/B within interval.
- `ISI_SEC`: blank between interval 1 and 2.
- `RESP_WINDOW_SEC`: response timeout window.
- `PRACTICE_FEEDBACK_SEC`: feedback duration in practice.

## CP geometry

- `X_MIN/X_MAX/Y_MIN/Y_MAX`: global space bounds.
- `SQRT2`: utility constant.
- `SPACE_CENTER`, `SPACE_DIAG`: center and diagonal of full space.
- `T_MAJOR`, `N_MINOR`: unit vectors defining category-aligned axes.
- `CAT_AXIS_GAP`: separation between category centers.
- `CAT_MAJOR_AXIS_FRAC`, `CAT_MINOR_AXIS_LEN`: ellipse shape parameters.
- `CP_DIST_SMALL`, `CP_DIST_LARGE`: near/far distances.
- `CP_PRACTICE_MODERATE_DIST`: midpoint distance for easier practice.

## Transform support

- `PIXELS_PER_INCH`, `PX_PER_CM`: used by `to_stim_params` to convert x to cycles/pixel.

## 4) Helper functions (detailed)

### `now_iso()`
Returns current timestamp string in ISO format.

### `signed_boundary_distance(x, y)`
Returns signed distance from boundary line `y=x`.
Positive and negative values indicate opposite sides of boundary.

### `to_stim_params(x, y)`
Maps abstract space to grating parameters:
- `x` -> spatial frequency (via cycles/cm, then cycles/pixel)
- `y` -> orientation in degrees

### `key_to_interval(raw_key)`
Normalizes keypad/number-row keys to interval label:
- `1` or `num_1` -> `1`
- `2` or `num_2` -> `2`

### `make_rsa_pool_centered_grid(pool_seed)`
Builds deterministic centered grid pool and returns list of `item_id, x, y` entries.

### `_assign_extra_blocks_exact(...)`
Internal scheduler helper.
Assigns leftover repeats so:
- each item gets correct number of extras
- each block gets its target number of extras

### `_reduce_adjacent_item_repeats(item_ids)`
Post-shuffle cleaner that reduces immediate duplicate item IDs where possible.

### `make_rsa_schedule(pool, schedule_seed)`
Creates final per-block RSA sequence:
- validates pool/repeat config
- computes base/extras distribution
- assigns extras exactly
- shuffles each block
- reduces adjacent repeats
- returns list of item-ID blocks

### `write_row(writer, fhandle, base_meta, payload)`
Builds and writes one long-format CSV row and flushes file.

### `log_trigger_event(...)`
No-op in this version (kept as compatibility placeholder).
Current output is trial-long CSV without trigger-only rows.

## 5) CP geometry samplers inside trial builder

Inside `build_cp_runtime_from_cell(cell)`:

### `shift_point(pt, direction, amount)`
Vector shift utility.

### `point_on_side(pt, category)`
Checks whether point is on required side of boundary.

### `point_in_category_ellipse(pt, category)`
Checks rotated ellipse membership.

### `point_in_category(pt, category)`
Full validity check:
- in global bounds
- on correct side
- in category ellipse

### `sample_point_in_category(category)`
Rejection sampler that returns a valid point for A or B (with safe fallback).

### Pair construction logic
- `within_A` and `within_B`: two points sampled within same category, separated along major axis.
- `between_AB`: one point in A and one in B, separated across boundary direction.

### Interval assembly
The function then creates:
- one “same” interval
- one “different” interval
and randomizes whether interval 1 or 2 contains the difference.

## 6) Seed behavior clarification

The CSV `seed` differs by participant/session/day by design.

What changes with participant-specific seed:
- CP random sampling and order
- RSA schedule/order across blocks

What stays fixed:
- RSA pool geometry itself (same 7x7 anchor set)

So participants see different random realizations from the same design, not a different underlying design.

## 7) Category structure plot generated from code logic

A diagnostic plot reflecting the current CP geometry and sampling logic was generated at:
- `data/cp_category_structure_sampling_plot.png`

The figure includes:
- category ellipses
- boundary line
- sampled category points
- sampled endpoints for near/far and within/across conditions

