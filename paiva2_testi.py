"""Päivä 2: tunnistaako tarkistus jokaisen lopputuloksen? Aja: python paiva2_testi.py [--gui]"""
import sys
import time

from scenario import Obstacle, Scenario
from sim import PandaSim
from task import baseline, run

A, B, MID = [0.5, 0.2], [0.5, -0.2], [0.5, 0.0]


def make(target=B, height=None, mass=0.1):
    obstacle = Obstacle(xy=MID, height=height) if height else None
    return Scenario(cube_xy=A, target_xy=target, obstacle=obstacle, cube_mass=mass)


def misplace(sim, s, cube):
    """Tahallaan virheellinen ohjain: vie kuution 5 cm ohi kohteesta."""
    wrong = make(target=[s.target_xy[0] + 0.05, s.target_xy[1]])
    baseline(sim, wrong, cube)


# (nimi, skenaario, odotettu tulos, muut asetukset)
CASES = [
    ("ei estettä", make(), "ok", {}),
    ("matala este 10 cm", make(height=0.10), "ok", {}),
    ("korkea este 25 cm", make(height=0.25), "tormays", {}),
    ("kohde liian kaukana", make(target=[0.84, 0.0]), "ei_ulotu", {}),
    ("liian painava 3 kg", make(mass=3.0), "putosi", {}),
    ("aikaraja 3 s", make(), "aikakatkaisu", {"max_time": 3.0}),
    ("virheellinen ohjain", make(), "ohi_kohteesta", {"controller": misplace}),
]

sim = PandaSim(gui="--gui" in sys.argv)
wrong = 0
for name, s, want, kw in CASES:
    t = time.perf_counter()
    r = run(sim, s, **kw)
    wrong += r.reason != want
    print(f"{'OK ' if r.reason == want else 'VIRHE'} {name:21} -> {r.reason:13} "
          f"kuutio {r.error_mm:6.1f} mm kohteesta, simuloitu {r.sim_time:4.1f} s, "
          f"laskenta {time.perf_counter() - t:.2f} s")
    if name.startswith("korkea"):
        sim.photo("paiva2_tormays.png")

# Sama skenaario kahdesti: tuloksen pitää olla täsmälleen sama.
same = run(sim, CASES[1][1]) == run(sim, CASES[1][1])
print("Toistettavuus:", "sama tulos" if same else "TULOS VAIHTELEE")
sim.close()
sys.exit(1 if wrong or not same else 0)
