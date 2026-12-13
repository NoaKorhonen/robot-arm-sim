"""Vertailu: auttaako strategian valinta LLM:llä enemmän kuin kiinteä sääntö?

python compare.py simuloi   # aja strategiat perusohjaimen epäonnistumisissa
python compare.py valitse   # LLM valitsee, tulokset haetaan edellisestä ajosta
"""
import csv
import sys
import time
from collections import Counter

from grid import CUBE_XY, OBSTACLE_H, OBSTACLE_XY, cells, offset
from scenario import Obstacle, Scenario
from strategies import STRATEGIES, choose, solve

BASE, ALL, LLM = "results/perusohjain.csv", "results/strategiat.csv", "results/llm_strategia.csv"


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([fields, *rows])


def scenario(x, y):
    """Sama asetelma kuin ruudukkoajossa. Tarkka paikka haetaan ruudukosta."""
    target = next(c for c in cells(10) if (round(c[0], 3), round(c[1], 3)) == (x, y))
    return cells(10).index(target), Scenario(
        cube_xy=CUBE_XY, target_xy=list(target), obstacle=Obstacle(xy=OBSTACLE_XY, height=OBSTACLE_H))


def simulate():
    """Aja jokainen strategia jokaisessa epäonnistumisessa, samoilla poikkeamilla."""
    from sim import PandaSim
    from task import run
    sim, rows = PandaSim(), []
    for r in read(BASE):
        if r["reason"] in ("ok", "hylatty"):
            continue
        i, s = scenario(float(r["x"]), float(r["y"]))
        for name in ("ylita", "kierra"):
            res = run(sim, s, STRATEGIES[name], cube_offset=offset(i, int(r["rep"])))
            rows.append([r["x"], r["y"], r["rep"], name, res.reason, round(res.error_mm, 2)])
    sim.close()
    write(ALL, ["x", "y", "rep", "strategy", "reason", "error_mm"], rows)
    for name in ("ylita", "kierra"):
        print(name, dict(Counter(r[4] for r in rows if r[3] == name)))


def select():
    """Simulaatio on toistettava, joten strategian tulos luetaan valmiista ajosta."""
    done = {(r["x"], r["y"], r["rep"], r["strategy"]): r["reason"] for r in read(ALL)}
    cache, first, rows, t = {}, {}, [], time.perf_counter()

    def pick(s, history):             # sama tilanne -> sama vastaus, kysytään kerran
        key = (tuple(s.target_xy), tuple(history))
        if key not in cache:
            cache[key] = choose(s, history)
        if len(history) == 1:
            first[tuple(s.target_xy)] = cache[key]
        return cache[key]

    fixed, llm1, best = Counter(), 0, 0
    for r in read(BASE):
        x, y, rep, reason = r["x"], r["y"], r["rep"], r["reason"]
        if reason in ("ok", "hylatty"):
            rows.append([x, y, rep, reason, "perus" if reason == "ok" else "", 0])
            continue
        _, s = scenario(float(x), float(y))
        history = solve(s, lambda n: reason if n == "perus" else done[x, y, rep, n], pick)
        ok = history[-1][1] == "ok"
        # Jos mikään ei auttanut, kartalla näytetään alkuperäinen syy.
        rows.append([x, y, rep, "ok" if ok else reason, history[-1][0] if ok else "", len(history) - 1])
        results = {n: done[x, y, rep, n] == "ok" for n in ("ylita", "kierra")}
        fixed.update(n for n, hit in results.items() if hit)
        llm1 += results.get(first[tuple(s.target_xy)], False)
        best += any(results.values())
    write(LLM, ["x", "y", "rep", "reason", "strategy", "retries"], rows)

    failed = sum(r["reason"] not in ("ok", "hylatty") for r in read(BASE))
    solved = sum(r[3] == "ok" and r[5] > 0 for r in rows)
    tries = sum(r[5] for r in rows)
    print(f"Perusohjaimen epäonnistumisia {failed}. Näistä korjautui:")
    print(f"  aina ylita, 1 yritys        {fixed['ylita']}")
    print(f"  aina kierra, 1 yritys       {fixed['kierra']}")
    print(f"  LLM:n ensimmäinen valinta   {llm1}")
    print(f"  LLM, enintään 3 yritystä    {solved}  (yrityksiä yhteensä {tries})")
    print(f"  paras mahdollinen valinta   {best}")
    print("LLM:n ensimmäiset valinnat ruuduittain:", dict(Counter(first.values())))
    print(f"LLM-kutsuja {len(cache)}, aikaa {time.perf_counter() - t:.0f} s")


if __name__ == "__main__":
    {"simuloi": simulate, "valitse": select}[sys.argv[1]]()
