"""Ruudukkoajo: vie kuutio vuorotellen jokaiseen ruutuun ja kirjaa tulokset CSV:hen.

python grid.py                     # 10 x 10 ruutua, 3 toistoa, ilman ikkunaa
python grid.py --n 3 --reps 1 --gui
"""
import argparse
import csv
import time
from collections import Counter
from pathlib import Path

import numpy as np

from scenario import Obstacle, Scenario
from sim import PandaSim
from task import run

# Kiinteä asetelma: vain kohteen paikka vaihtelee.
CUBE_XY = [0.45, 0.30]
OBSTACLE_XY, OBSTACLE_H = [0.50, 0.0], 0.25
X_RANGE, Y_RANGE = (0.25, 0.85), (-0.45, 0.45)
NOISE = 0.005        # kuution todellinen paikka poikkeaa enintään 5 mm suuntaansa
FIELDS = ["x", "y", "rep", "reason", "error_mm", "sim_time"]


def cells(n):
    """Ruutujen keskipisteet."""
    return [(float(x), float(y)) for x in np.linspace(*X_RANGE, n) for y in np.linspace(*Y_RANGE, n)]


def offset(i, rep):
    """Satunnainen poikkeama. Siemen riippuu vain ruudusta ja toistosta, joten eri
    strategiat saavat täsmälleen samat poikkeamat ja vertailu on reilu."""
    return np.random.default_rng([i, rep]).uniform(-NOISE, NOISE, 2)


def run_grid(sim, n, reps):
    rows = []
    for i, (x, y) in enumerate(cells(n)):
        try:
            s = Scenario(cube_xy=CUBE_XY, target_xy=[x, y],
                         obstacle=Obstacle(xy=OBSTACLE_XY, height=OBSTACLE_H))
        except ValueError:            # validaattori: mahdoton tehtävä, ei ohjaimen vika
            rows.append([round(x, 3), round(y, 3), 0, "hylatty", "", ""])
            continue
        for rep in range(reps):
            r = run(sim, s, cube_offset=offset(i, rep))
            rows.append([round(x, 3), round(y, 3), rep, r.reason,
                         round(r.error_mm, 2), round(r.sim_time, 2)])
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--out", default="results/perusohjain.csv")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--gui", action="store_true")
    mode.add_argument("--headless", action="store_true", help="oletus")
    args = ap.parse_args()

    t = time.perf_counter()
    sim = PandaSim(gui=args.gui)
    rows = run_grid(sim, args.n, args.reps)
    sim.close()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([FIELDS, *rows])

    count = Counter(r[3] for r in rows)
    tried = sum(v for k, v in count.items() if k != "hylatty")
    print(f"Ajettu {tried} siirtoa {time.perf_counter() - t:.0f} sekunnissa, "
          f"validaattori hylkäsi {count['hylatty']} ruutua")
    for reason, v in count.most_common():
        if reason != "hylatty":
            print(f"  {reason:14} {v:4}  ({100 * v / tried:.0f} %)")
