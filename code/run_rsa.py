# -*- coding: utf-8 -*-
"""
Run RSA-only protocol (lab mode, PsychoPy).

RSA fixed pool: 7x7 grid (49 items) x 20 repeats = 980 trials
Delivered as 4 points x 2 chunks (blocks) each.
"""

from datetime import datetime
import csv
import os
import random
import re
import sys
from typing import Dict, List, Tuple
import numpy as np
import matplotlib.pyplot as plt
from psychopy import core, event, visual  # type: ignore


# --------------------------- EEG (Parallel Port) --------------------------------
EEG_ENABLED = False
EEG_PORT_ADDRESS = '0x3FB8'
EEG_DEFAULT_PULSE_MS = 50

TRIG = {
    # Experiment structure
    'EXP_START': 10,
    'EXP_END': 15,
    # RSA lifecycle
    'RSA_CHUNK1_START': 21,
    'RSA_CHUNK1_END': 22,
    'RSA_READY_ONSET': 23,
    'RSA_STIM_ONSET': 24,
    'RSA_CHUNK2_START': 25,
    'RSA_CHUNK2_END': 26,
}
TRIG_NAME_BY_CODE = {v: k for k, v in TRIG.items()}


class EEGPort:

    def __init__(self, win, address=EEG_PORT_ADDRESS, enabled=EEG_ENABLED, default_ms=EEG_DEFAULT_PULSE_MS):
        self.win = win
        self.enabled = enabled
        self.default_ms = default_ms
        self._port = None
        self._clear_at = None
        if not self.enabled:
            return
        try:
            from psychopy import parallel  # type: ignore
            self._port = parallel.ParallelPort(address=address)
        except Exception as e:
            print(f'[EEG] Parallel port unavailable ({e}). Running without triggers.')
            self.enabled = False
            self._port = None

    def flip_pulse(self, code, width_ms=None, global_clock=None):
        if not (self.enabled and self._port):
            return
        width_ms = self.default_ms if width_ms is None else width_ms
        self.win.callOnFlip(self._port.setData, int(code) & 0xFF)
        if global_clock is not None:
            self._clear_at = global_clock.getTime() + (width_ms / 1000.0)

    def pulse_now(self, code, width_ms=None, global_clock=None):
        if not (self.enabled and self._port):
            return
        width_ms = self.default_ms if width_ms is None else width_ms
        self._port.setData(int(code) & 0xFF)
        if global_clock is not None:
            self._clear_at = global_clock.getTime() + (width_ms / 1000.0)

    def update(self, global_clock=None):
        if not (self.enabled and self._port):
            return
        if self._clear_at is not None and global_clock is not None:
            if global_clock.getTime() >= self._clear_at:
                self._port.setData(0)
                self._clear_at = None

    def close(self):
        try:
            if self._port:
                self._port.setData(0)
        except Exception:
            pass


# --------------------------- Experiment parameters -------------------------------
MODE = 'rsa'

PID_DIGITS = 3
ALLOWED_SUBJECT_IDS = {
    '002', '077', '134', '189', '213', '268', '303', '358', '482',
    '527', '594', '639', '662', '707', '729', '875', '943', '998', '999',
}

# RSA schedule
RSA_CHUNKS_PER_POINT = 2
RSA_BLOCKS = 8
RSA_POOL_GRID_N = 7
RSA_POOL_SIZE = RSA_POOL_GRID_N * RSA_POOL_GRID_N
RSA_REPEATS_PER_ITEM = 20
RSA_TOTAL_TRIALS = RSA_POOL_SIZE * RSA_REPEATS_PER_ITEM
RSA_SOA_SEC = 0.5
RSA_CHUNK_TO_FIRST_STIM_GAP_SEC = 0.100
RSA_POOL_SEED = 'rsa_pool_grid7x7_v1'
RSA_POOL_X_MIN = 20.0
RSA_POOL_X_MAX = 100.0
RSA_POOL_Y_MIN = 0.0
RSA_POOL_Y_MAX = 100.0
SAVE_RSA_POOL_PLOT = False

RSA_N_POINTS = RSA_BLOCKS // RSA_CHUNKS_PER_POINT  # = 4

# run_exp.py transform support constants
PIXELS_PER_INCH = 227 / 2
PX_PER_CM = PIXELS_PER_INCH / 2.54


def now_iso() -> str:
    return datetime.now().isoformat()


def to_stim_params(x: float, y: float) -> Tuple[float, float]:
    # x in [0,100] -> [0,5] cycles/cm -> cycles/pixel
    xt_cycles_per_cm = (x * 5.0) / 100.0
    sf = xt_cycles_per_cm / PX_PER_CM
    ori_deg = (y * 90.0) / 100.0
    return sf, ori_deg


def make_rsa_pool_centered_grid(pool_seed: str) -> List[Dict[str, float]]:
    _ = pool_seed  # deterministic grid; seed retained for logging parity
    if RSA_POOL_GRID_N <= 1:
        raise ValueError('RSA_POOL_GRID_N must be > 1')
    xs = np.linspace(RSA_POOL_X_MIN, RSA_POOL_X_MAX, RSA_POOL_GRID_N)
    ys = np.linspace(RSA_POOL_Y_MIN, RSA_POOL_Y_MAX, RSA_POOL_GRID_N)
    xx, yy = np.meshgrid(xs, ys)
    x_flat = xx.ravel()
    y_flat = yy.ravel()
    item_ids = np.arange(x_flat.size, dtype=int)
    pool = []
    for item_id, x, y in zip(item_ids.tolist(), x_flat.tolist(), y_flat.tolist()):
        pool.append({'item_id': item_id, 'x': float(x), 'y': float(y)})
    return pool


def _assign_extra_blocks_exact(n_items: int, n_blocks: int, extras_per_item: int, extras_targets: List[int],
                               rng: random.Random) -> List[List[int]]:
    if len(extras_targets) != n_blocks:
        raise ValueError('extras_targets length mismatch')

    for _ in range(200):
        remaining = list(extras_targets)
        assignment = [[] for _ in range(n_items)]
        item_order = list(range(n_items))
        rng.shuffle(item_order)
        ok = True

        for item in item_order:
            chosen = []
            for _k in range(extras_per_item):
                candidates = [b for b in range(n_blocks) if remaining[b] > 0 and b not in chosen]
                if not candidates:
                    ok = False
                    break
                max_remaining = max(remaining[b] for b in candidates)
                top = [b for b in candidates if remaining[b] == max_remaining]
                b = rng.choice(top)
                chosen.append(b)
                remaining[b] -= 1
            if not ok:
                break
            assignment[item] = chosen

        if ok and all(v == 0 for v in remaining):
            return assignment

    raise RuntimeError('Failed to build exact RSA extras-by-block assignment.')


def _reduce_adjacent_item_repeats(item_ids: List[int]):
    for i in range(1, len(item_ids)):
        if item_ids[i] != item_ids[i - 1]:
            continue
        swap_j = None
        for j in range(i + 1, len(item_ids)):
            if item_ids[j] != item_ids[i - 1] and (j == len(item_ids) - 1 or item_ids[j] != item_ids[j + 1]):
                swap_j = j
                break
        if swap_j is None:
            for j in range(i + 1, len(item_ids)):
                if item_ids[j] != item_ids[i - 1]:
                    swap_j = j
                    break
        if swap_j is not None:
            item_ids[i], item_ids[swap_j] = item_ids[swap_j], item_ids[i]


def make_rsa_schedule(pool: List[Dict[str, float]], schedule_seed: str) -> List[List[int]]:
    if len(pool) != RSA_POOL_SIZE:
        raise ValueError('RSA pool size mismatch.')
    if RSA_POOL_SIZE * RSA_REPEATS_PER_ITEM != RSA_TOTAL_TRIALS:
        raise ValueError('RSA repeat config mismatch.')

    rng = random.Random(schedule_seed)

    base_per_block = RSA_REPEATS_PER_ITEM // RSA_BLOCKS
    extras_per_item = RSA_REPEATS_PER_ITEM % RSA_BLOCKS
    total_extras = RSA_POOL_SIZE * extras_per_item
    extras_per_block_base = total_extras // RSA_BLOCKS
    extras_per_block_rem = total_extras % RSA_BLOCKS
    extras_targets = [extras_per_block_base + (1 if b < extras_per_block_rem else 0) for b in range(RSA_BLOCKS)]
    rng.shuffle(extras_targets)

    extras_assignment = _assign_extra_blocks_exact(
        n_items=RSA_POOL_SIZE,
        n_blocks=RSA_BLOCKS,
        extras_per_item=extras_per_item,
        extras_targets=extras_targets,
        rng=rng,
    )

    blocks = [[] for _ in range(RSA_BLOCKS)]
    for item_id in range(RSA_POOL_SIZE):
        extra_set = set(extras_assignment[item_id])
        for b in range(RSA_BLOCKS):
            n_here = base_per_block + (1 if b in extra_set else 0)
            blocks[b].extend([item_id] * n_here)

    block_sizes = [RSA_TOTAL_TRIALS // RSA_BLOCKS + (1 if b < (RSA_TOTAL_TRIALS % RSA_BLOCKS) else 0) for b in range(RSA_BLOCKS)]
    block_sizes.sort(reverse=True)
    actual_sizes = sorted([len(block) for block in blocks], reverse=True)
    if actual_sizes != block_sizes:
        raise ValueError(f'RSA block size mismatch: expected multiset {block_sizes}, got {actual_sizes}')

    for b in range(RSA_BLOCKS):
        rng.shuffle(blocks[b])
        _reduce_adjacent_item_repeats(blocks[b])

    return blocks


FIELDNAMES = [
    'ts_iso',
    'participant', 'session', 'day', 'seed',
    'trial_type', 'trial_index_global', 'block_id',
    'rsa_point_index', 'rsa_chunk_index', 'rsa_block_index',
    'rsa_trial_index_block', 'rsa_trial_index_global',
    'rsa_item_id', 'rsa_x', 'rsa_y', 'rsa_sf', 'rsa_ori_deg',
]


def write_row(writer, fhandle, base_meta, payload):
    row = {k: '' for k in FIELDNAMES}
    row.update(base_meta)
    row.update(payload)
    writer.writerow(row)
    fhandle.flush()


def log_trigger_event(writer, fhandle, base_meta, event_name, trig_code, payload=None):
    # Trial-long output mode: no trigger-only rows are written to CSV.
    _ = (writer, fhandle, base_meta, event_name, trig_code, payload)


# ==============================================================================
# Top-to-bottom run
# ==============================================================================
if __name__ == '__main__':

    # --------------------------- Display setup ---------------------------------
    pixels_per_inch = 227 / 2
    px_per_cm = pixels_per_inch / 2.54
    size_cm = 5
    size_px = int(size_cm * px_per_cm)

    win = visual.Window(
        size=(1920, 1080),
        fullscr=True,
        units='pix',
        color=(0.494, 0.494, 0.494),
        colorSpace='rgb',
        winType='pyglet',
        useRetina=True,
        waitBlanking=True,
    )
    win.mouseVisible = False

    msg_text = visual.TextStim(win, text='', color='white', height=32, wrapWidth=1600)

    fix_h = visual.ShapeStim(win, vertices=[(-20, 0), (20, 0)], lineWidth=6, lineColor='white', closeShape=False)
    fix_v = visual.ShapeStim(win, vertices=[(0, -20), (0, 20)], lineWidth=6, lineColor='white', closeShape=False)

    grating = visual.GratingStim(
        win,
        tex='sin',
        mask='circle',
        interpolate=True,
        size=(size_px, size_px),
        units='pix',
        sf=0.02,
        ori=0.0,
        phase=0.0,
        pos=(0, 0),
    )

    default_clock = core.Clock()
    eeg = EEGPort(win)

    # --------------------------- Participant/session/day ------------------------
    participant = ''
    pid_input = ''
    pid_error = ''
    while True:
        msg_text.text = (
            f'Enter {PID_DIGITS}-digit Participant ID\n\n'
            f'ID: {pid_input or "___"}\n\n'
            'Press ENTER to continue, BACKSPACE to edit, ESC to quit.\n'
            f'{pid_error}'
        )
        msg_text.draw()
        win.flip()

        keys = event.getKeys()
        for k in keys:
            if k == 'escape':
                eeg.close()
                win.close()
                core.quit()
                sys.exit()
            if k == 'backspace':
                pid_input = pid_input[:-1]
                pid_error = ''
                continue
            if k in {'return', 'num_enter'}:
                if len(pid_input) != PID_DIGITS:
                    pid_error = f'\nInvalid ID format. Enter exactly {PID_DIGITS} digits.'
                    continue
                if pid_input not in ALLOWED_SUBJECT_IDS:
                    pid_error = '\nThis Participant ID is not enrolled for this study.'
                    continue
                participant = pid_input
                break

            digit = None
            if re.fullmatch(r'[0-9]', k):
                digit = k
            else:
                m = re.fullmatch(r'num_([0-9])', k)
                if m:
                    digit = m.group(1)
            if digit is not None and len(pid_input) < PID_DIGITS:
                pid_input += digit
                pid_error = ''
        else:
            continue
        break

    session = ''
    sess_input = ''
    sess_error = ''
    while True:
        msg_text.text = (
            'Enter 3-digit Session Number\n\n'
            f'Session: {sess_input or "___"}\n\n'
            'Press ENTER to continue, BACKSPACE to edit, ESC to quit.\n'
            f'{sess_error}'
        )
        msg_text.draw()
        win.flip()

        keys = event.getKeys()
        for k in keys:
            if k == 'escape':
                eeg.close()
                win.close()
                core.quit()
                sys.exit()
            if k == 'backspace':
                sess_input = sess_input[:-1]
                sess_error = ''
                continue
            if k in {'return', 'num_enter'}:
                if len(sess_input) != 3:
                    sess_error = '\nInvalid session format. Enter exactly 3 digits.'
                    continue
                session = sess_input
                break

            digit = None
            if re.fullmatch(r'[0-9]', k):
                digit = k
            else:
                m = re.fullmatch(r'num_([0-9])', k)
                if m:
                    digit = m.group(1)
            if digit is not None and len(sess_input) < 3:
                sess_input += digit
                sess_error = ''
        else:
            continue
        break

    day = 'baseline'
    day_selected = False
    while not day_selected:
        msg_text.text = (
            'Select Day:\n\n'
            '0 = baseline\n'
            '1 = eeg session 1\n'
            '2 = eeg session 2\n'
            '3 = eeg session 3\n'
            '4 = eeg session 4\n'
            '5 = eeg session 5\n\n'
            'Press 0/1/2/3/4/5 to continue, ESC to quit.'
        )
        msg_text.draw()
        win.flip()

        keys = event.getKeys()
        for k in keys:
            if k == 'escape':
                eeg.close()
                win.close()
                core.quit()
                sys.exit()
            if k in {'0', 'num_0'}:
                day = 'baseline'
                day_selected = True
                break
            if k in {'1', 'num_1'}:
                day = 'eeg_session_1'
                day_selected = True
                break
            if k in {'2', 'num_2'}:
                day = 'eeg_session_2'
                day_selected = True
                break
            if k in {'3', 'num_3'}:
                day = 'eeg_session_3'
                day_selected = True
                break
            if k in {'4', 'num_4'}:
                day = 'eeg_session_4'
                day_selected = True
                break
            if k in {'5', 'num_5'}:
                day = 'eeg_session_5'
                day_selected = True
                break

    # --------------------------- Seed + RSA schedule ----------------------------
    seed = f'{participant}_{session}_{MODE}_{day}'
    rsa_schedule_seed = f'{seed}_rsa_schedule'

    rsa_pool = make_rsa_pool_centered_grid(RSA_POOL_SEED)
    rsa_blocks = make_rsa_schedule(rsa_pool, rsa_schedule_seed)
    rsa_pool_by_id = {int(item['item_id']): item for item in rsa_pool}

    if SAVE_RSA_POOL_PLOT:
        xs = np.array([p['x'] for p in rsa_pool], dtype=float)
        ys = np.array([p['y'] for p in rsa_pool], dtype=float)
        fig, ax = plt.subplots(figsize=(6, 6))
        ax.scatter(xs, ys, s=30, c='black')
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 100)
        ax.set_xlabel('x (SF axis)')
        ax.set_ylabel('y (orientation axis)')
        ax.set_title('RSA pool points')
        ax.set_aspect('equal', adjustable='box')
        fig.tight_layout()
        fig.savefig(os.path.join(os.path.dirname(__file__), 'rsa_pool_points.png'), dpi=150)
        plt.close(fig)

    assert len(rsa_pool) == RSA_POOL_SIZE
    assert len(rsa_blocks) == RSA_BLOCKS
    flat_rsa = [item_id for block in rsa_blocks for item_id in block]
    assert len(flat_rsa) == RSA_TOTAL_TRIALS
    repeats_np = np.bincount(np.array(flat_rsa, dtype=int), minlength=RSA_POOL_SIZE)
    assert repeats_np.shape[0] == RSA_POOL_SIZE
    assert np.all(repeats_np == RSA_REPEATS_PER_ITEM)

    # --------------------------- Data file setup ---------------------------------
    dir_data = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    os.makedirs(dir_data, exist_ok=True)
    timestamp = datetime.now().strftime('%Y-%m-%d_%Hh%M.%S.%f')[:-3]
    file_name = f'{participant}_{MODE}_{timestamp}.csv'
    full_path = os.path.join(dir_data, file_name)

    base_meta = {
        'participant': participant,
        'session': session,
        'day': day,
        'seed': seed,
    }

    fhandle = open(full_path, 'w', newline='')
    writer = csv.DictWriter(fhandle, fieldnames=FIELDNAMES)
    writer.writeheader()

    # --------------------------- Reusable draw/screen blocks --------------------
    def draw_message(text: str):
        msg_text.text = text
        msg_text.draw()

    def show_message_wait_space(text: str, trigger_onset=None, event_onset='screen_onset', event_confirm='screen_confirm', payload=None):
        draw_message(text)
        if trigger_onset is not None:
            eeg.flip_pulse(trigger_onset, global_clock=default_clock)
            win.flip()
            log_trigger_event(writer, fhandle, base_meta, event_onset, trigger_onset, payload)
        else:
            win.flip()

        while True:
            eeg.update(default_clock)
            keys = event.getKeys(keyList=['space', 'escape'])
            if 'escape' in keys:
                return False
            if 'space' in keys:
                return True
            core.wait(0.01)

    def run_rsa_chunk(point_idx: int, chunk_idx: int, block_idx: int, start_code: int, end_code: int, runtime_state):
        block_trials = rsa_blocks[block_idx - 1]

        grating.sf = 0.02
        grating.draw()
        eeg.flip_pulse(start_code, global_clock=default_clock)
        win.flip()
        # Protect chunk-onset pulse from being overwritten by first stim-onset pulse.
        gap_clock = core.Clock()
        while gap_clock.getTime() < RSA_CHUNK_TO_FIRST_STIM_GAP_SEC:
            eeg.update(default_clock)
            if 'escape' in event.getKeys(keyList=['escape']):
                return False
            fix_h.draw()
            fix_v.draw()
            win.flip()
        log_trigger_event(
            writer,
            fhandle,
            base_meta,
            'rsa_chunk_start',
            start_code,
            {
                'rsa_point_index': point_idx,
                'rsa_chunk_index': chunk_idx,
                'rsa_block_index': block_idx,
                'event': 'rsa_chunk_start',
            },
        )

        for i_block, item_id in enumerate(block_trials, start=1):
            item = rsa_pool_by_id[int(item_id)]
            sf, ori = to_stim_params(item['x'], item['y'])
            grating.sf = sf
            grating.ori = ori
            grating.phase = 0.0

            frame_clock = core.Clock()
            first_frame = True
            while frame_clock.getTime() < RSA_SOA_SEC:
                eeg.update(default_clock)
                if 'escape' in event.getKeys(keyList=['escape']):
                    return False
                fix_h.draw()
                fix_v.draw()
                grating.draw()
                if first_frame:
                    eeg.flip_pulse(TRIG['RSA_STIM_ONSET'], global_clock=default_clock)
                win.flip()
                first_frame = False

            runtime_state['rsa_trial_global'] += 1
            runtime_state['trial_index_global'] += 1
            write_row(
                writer,
                fhandle,
                base_meta,
                {
                    'ts_iso': now_iso(),
                    'trial_type': 'rsa',
                    'trial_index_global': runtime_state['trial_index_global'],
                    'block_id': block_idx,
                    'rsa_point_index': point_idx,
                    'rsa_chunk_index': chunk_idx,
                    'rsa_block_index': block_idx,
                    'rsa_trial_index_global': runtime_state['rsa_trial_global'],
                    'rsa_trial_index_block': i_block,
                    'rsa_item_id': item_id,
                    'rsa_x': item['x'],
                    'rsa_y': item['y'],
                    'rsa_sf': sf,
                    'rsa_ori_deg': ori,
                },
            )

        eeg.pulse_now(end_code, global_clock=default_clock)
        log_trigger_event(
            writer,
            fhandle,
            base_meta,
            'rsa_chunk_end',
            end_code,
            {
                'rsa_point_index': point_idx,
                'rsa_chunk_index': chunk_idx,
                'rsa_block_index': block_idx,
                'event': 'rsa_chunk_end',
            },
        )
        return True

    def run_rsa_point(point_idx: int, runtime_state):
        block_1 = ((point_idx - 1) * RSA_CHUNKS_PER_POINT) + 1
        block_2 = block_1 + 1

        ok = show_message_wait_space(
            'You will now see flashing stimuli for 1 minute.\n'
            'Please stay relaxed, keep your eyes on the center of the screen, and minimize movement.\n'
            'This may feel repetitive or boring, but please keep looking at the centre and try to stay awake!\n\n'
            'Press SPACE to start.',
            event_onset='rsa_instr_onset',
            payload={'rsa_point_index': point_idx, 'event': 'rsa_instruction'},
        )
        if not ok:
            return False

        ok = run_rsa_chunk(point_idx, 1, block_1, TRIG['RSA_CHUNK1_START'], TRIG['RSA_CHUNK1_END'], runtime_state)
        if not ok:
            return False

        ok = show_message_wait_space(
            'Another 1-minute block is about to start.\n'
            'Feel free to wriggle, blink, and get comfortable before you begin.\n\n'
            'Press SPACE when you are ready.',
            trigger_onset=TRIG['RSA_READY_ONSET'],
            event_onset='rsa_ready_onset',
            event_confirm='rsa_ready_confirm',
            payload={'rsa_point_index': point_idx, 'event': 'rsa_ready'},
        )
        if not ok:
            return False

        ok = run_rsa_chunk(point_idx, 2, block_2, TRIG['RSA_CHUNK2_START'], TRIG['RSA_CHUNK2_END'], runtime_state)
        if not ok:
            return False

        return True

    # --------------------------- Start prompt -----------------------------------
    draw_message('Experiment ready.\n\nPress SPACE to begin.')
    win.flip()
    while True:
        keys = event.getKeys(keyList=['space', 'escape'])
        if 'escape' in keys:
            eeg.close()
            fhandle.close()
            win.close()
            core.quit()
            sys.exit()
        if 'space' in keys:
            eeg.pulse_now(TRIG['EXP_START'], global_clock=default_clock)
            log_trigger_event(writer, fhandle, base_meta, 'exp_start', TRIG['EXP_START'])
            break
        core.wait(0.01)

    # --------------------------- Runtime counters --------------------------------
    runtime_state = {
        'rsa_trial_global': 0,
        'trial_index_global': 0,
    }

    # --------------------------- Run all RSA points ------------------------------
    for point_idx in range(1, RSA_N_POINTS + 1):
        if not run_rsa_point(point_idx=point_idx, runtime_state=runtime_state):
            eeg.pulse_now(TRIG['EXP_END'], global_clock=default_clock)
            log_trigger_event(writer, fhandle, base_meta, 'exp_end_abort', TRIG['EXP_END'])
            eeg.close()
            fhandle.close()
            win.close()
            core.quit()
            sys.exit()

        if point_idx < RSA_N_POINTS:
            ok = show_message_wait_space(
                'Take a short break.\n'
                'Feel free to wriggle and get comfortable.\n\n'
                'Press SPACE when you are ready to continue.',
            )
            if not ok:
                eeg.pulse_now(TRIG['EXP_END'], global_clock=default_clock)
                log_trigger_event(writer, fhandle, base_meta, 'exp_end_abort', TRIG['EXP_END'])
                eeg.close()
                fhandle.close()
                win.close()
                core.quit()
                sys.exit()

    # --------------------------- End -------------------------------------------
    draw_message('Thank you for being awesome!\nPress SPACE to exit.')
    win.flip()
    while True:
        eeg.update(default_clock)
        keys = event.getKeys(keyList=['space', 'escape'])
        if keys:
            break
        core.wait(0.01)

    eeg.pulse_now(TRIG['EXP_END'], global_clock=default_clock)
    log_trigger_event(writer, fhandle, base_meta, 'exp_end', TRIG['EXP_END'])

    eeg.close()
    fhandle.close()
    win.close()
    core.quit()
