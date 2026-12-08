#!/usr/bin/env python3
"""Minimal BioSemi BDF trigger extraction."""

import argparse

import mne
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bdf", required=True, help="Path to .bdf file")
    parser.add_argument("--out", default="events.csv", help="Output CSV path")
    args = parser.parse_args()

    raw = mne.io.read_raw_bdf(args.bdf, preload=False)
    events = mne.find_events(
        raw,
        stim_channel="Status",
        shortest_event=1,
        mask=255,
        mask_type="and",
    )

    print(events[:10])  # [sample, previous, event_id]
    print("Total events:", len(events))
    print("Unique event IDs:", sorted(set(events[:, 2])))

    pd.DataFrame(events, columns=["sample", "previous", "event_id"]).to_csv(args.out, index=False)
    print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()
