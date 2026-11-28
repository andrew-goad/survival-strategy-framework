"""Potential value of reversing a taken pitch, using the frozen 2018 Tango RE288.

Integers are hundredths of a run, matching the source table's precision. No
2026 game outcomes, pitch coordinates or player identities enter this calculation.
"""
import csv
from functools import lru_cache
from pathlib import Path

MATRIX = Path(__file__).with_name("re288.csv")


@lru_cache(maxsize=1)
def matrix():
    lookup = {}
    with MATRIX.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            outs, bases = int(row.pop("outs")), int(row.pop("base_mask"))
            for count, value in row.items():
                balls, strikes = map(int, count.split("-"))
                lookup[outs, bases, balls, strikes] = int(value)
    expected = {(o, m, b, s) for o in range(3) for m in range(8) for b in range(4) for s in range(3)}
    if set(lookup) != expected or any(v < 0 for v in lookup.values()):
        raise ValueError("Incomplete or invalid frozen RE288 matrix.")
    return lookup


def walk(bases):
    """Return (new base mask, runs forced home) on an ordinary walk."""
    if not 0 <= bases <= 7:
        raise ValueError("Base mask must use first=1, second=2, third=4.")
    for base in (1, 2, 4):
        if not bases & base:
            return bases | base, 0
    return 7, 1


@lru_cache(maxsize=288)
def alternatives(outs, bases, balls, strikes):
    """Expected offense runs conditional on a ball and on a strike, in hundredths.

    Model the isolated call. Runners advance only when forced by a walk; dropped
    third strikes, steals, passed balls and win leverage need another model.
    """
    re = matrix()
    if (outs, bases, balls, strikes) not in re:
        raise ValueError(f"Invalid pre-pitch state: {(outs, bases, balls, strikes)}")
    if balls < 3:
        on_ball = re[outs, bases, balls + 1, strikes]
    else:
        new_bases, runs = walk(bases)
        on_ball = 100 * runs + re[outs, new_bases, 0, 0]
    if strikes < 2:
        on_strike = re[outs, bases, balls, strikes + 1]
    elif outs == 2:
        on_strike = 0
    else:
        on_strike = re[outs + 1, bases, 0, 0]
    return on_ball, on_strike


def potential(outs, bases, balls, strikes):
    """Gain available to the adversely affected team if its call were overturned.

    A batter gains offense runs by changing strike to ball. The defense gains
    the same number in runs prevented by changing ball to strike.
    """
    on_ball, on_strike = alternatives(outs, bases, balls, strikes)
    return on_ball - on_strike
