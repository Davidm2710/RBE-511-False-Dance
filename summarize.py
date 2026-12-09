#!/usr/bin/env python3
"""Summarize final.csv: robots per choice and per location, for each seed.

usage: python3 summarize.py [results/final.csv] [out.csv] [--joint]
"""
import io
import re
import sys

import pandas as pd

ANSI = re.compile(r"\x1b\[[0-9;]*m")

# Column names for the committed nest (choice 0 = no destination at lock-in).
CHOICE_NAMES = {0: "lost", 1: "green", 2: "red"}


def summarize(csv_path, joint=False):
    """Return one row per seed with robot counts.

    Default columns:  seed, lost, green, red, loc_0, loc_1, loc_2
      lost  = robots with no destination at lock-in (choice 0)
      green = robots committed to nest 1
      red   = robots committed to nest 2
      loc_k = robots standing in nest k at the end (0 = in neither nest)

    With joint=True, columns are instead c{choice}_l{location} for every
    combination seen, e.g. c1_l1 = chose nest 1 and ended in nest 1,
    c1_l0 = chose nest 1 but never arrived.
    """
    # Strip any terminal color codes so raw or already-cleaned files both work.
    with open(csv_path, encoding="utf-8") as f:
        text = ANSI.sub("", f.read())
    df = pd.read_csv(io.StringIO(text))
    df["choice"] = df["choice"].astype(int)
    df["location"] = df["location"].astype(int)

    if joint:
        counts = (
            df.groupby(["seed", "choice", "location"]).size().unstack(["choice", "location"], fill_value=0)
        )
        counts.columns = [f"c{c}_l{l}" for c, l in counts.columns]
        return counts.reset_index()

    by_choice = df.groupby(["seed", "choice"]).size().unstack(fill_value=0)
    by_choice = by_choice.reindex(columns=[0, 1, 2], fill_value=0)
    by_choice.columns = [CHOICE_NAMES[c] for c in by_choice.columns]

    by_loc = df.groupby(["seed", "location"]).size().unstack(fill_value=0)
    by_loc = by_loc.reindex(columns=[0, 1, 2], fill_value=0)
    by_loc.columns = [f"loc_{c}" for c in by_loc.columns]

    return by_choice.join(by_loc, how="outer").fillna(0).astype(int).reset_index()


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    joint = "--joint" in sys.argv
    src = args[0] if args else "results/final.csv"
    out = args[1] if len(args) > 1 else "results/summary.csv"

    table = summarize(src, joint=joint)
    table.to_csv(out, index=False)
    print(table.to_string(index=False))
    print(f"\nwrote {out}")
