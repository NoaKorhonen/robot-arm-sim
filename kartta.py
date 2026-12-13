"""Piirrä onnistumiskartta ruudukkoajon CSV:stä.
python kartta.py results/perusohjain.csv docs/kartta_perusohjain.png "Perusohjain"
python kartta.py results/llm_strategia.csv docs/kartta_vertailu.png "LLM-strategia"
Jos CSV:ssä on strategia-sarake, strategian korjaamat ruudut näytetään omalla värillään.
"""
import csv
import sys
from collections import Counter, defaultdict

import matplotlib
matplotlib.use("Agg")                 # piirretään suoraan tiedostoon, ei ikkunaa
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Patch, Rectangle

from grid import CUBE_XY, OBSTACLE_H, OBSTACLE_XY
from scenario import CUBE, MAX_REACH, OBSTACLE

INK, MUTED, EMPTY = "#191919", "#666666", "#e7e7e7"
LOW, HIGH = (0.80, 0.89, 0.99), (0.09, 0.34, 0.67)   # yksi sävy: vaalea 0 %, tumma 100 %
FIXED = "#00b894"                     # ruutu, jonka vasta vaihtoehtoinen strategia korjasi
LETTER = {"tormays": "T", "ei_ulotu": "U", "putosi": "P", "aikakatkaisu": "A", "ohi_kohteesta": "O"}
NAMES = {"T": "törmäys", "U": "ei ulotu", "P": "putosi", "A": "aikakatkaisu", "O": "ohi kohteesta"}


def shade(share):
    return tuple(a + (b - a) * share for a, b in zip(LOW, HIGH))


def load(path):
    """Ruutu -> lista syistä (yksi per toisto) ja ruutu -> onnistunut strategia."""
    out, strategy = defaultdict(list), {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = float(r["x"]), float(r["y"])
            out[key].append(r["reason"])
            if r.get("strategy") not in (None, "", "perus"):
                strategy[key] = r["strategy"]
    return out, strategy


def draw(path, png, title):
    data, strategy = load(path)
    xs, ys = sorted({k[0] for k in data}), sorted({k[1] for k in data})
    dx, dy = xs[1] - xs[0], ys[1] - ys[0]
    fig, ax = plt.subplots(figsize=(8.4, 8.2))
    used = set()
    # Ylhäältä katsottuna: robotti alhaalla, eteen = ylös, vasen = vasemmalla.
    for (x, y), reasons in data.items():
        skipped = reasons == ["hylatty"]
        share = reasons.count("ok") / len(reasons)
        ax.add_patch(Rectangle((y - dy / 2, x - dx / 2), dy, dx, edgecolor="white", linewidth=2,
                               facecolor=EMPTY if skipped else
                               FIXED if (x, y) in strategy else shade(share)))
        if (x, y) in strategy:
            ax.text(y, x, {"ylita": "Y", "kierra": "K"}[strategy[x, y]], ha="center", va="center",
                    fontsize=11, color=INK)
        bad = Counter(r for r in reasons if r not in ("ok", "hylatty"))
        if bad:
            letter = LETTER[bad.most_common(1)[0][0]]
            used.add(letter)
            text = letter if share == 0 else f"{letter} {reasons.count('ok')}/{len(reasons)}"
            ax.text(y, x, text, ha="center", va="center", fontsize=11,
                    color="white" if share > 0.5 else INK)

    ax.add_patch(Rectangle((OBSTACLE_XY[1] - OBSTACLE, OBSTACLE_XY[0] - OBSTACLE),
                           2 * OBSTACLE, 2 * OBSTACLE, facecolor=INK, zorder=3))
    ax.add_patch(Rectangle((CUBE_XY[1] - CUBE, CUBE_XY[0] - CUBE), 2 * CUBE, 2 * CUBE,
                           facecolor="#f47230", edgecolor="white", linewidth=2, zorder=3))
    ax.add_patch(Circle((0, 0), MAX_REACH, fill=False, color=MUTED, linestyle="--", linewidth=1))
    ax.plot(0, 0, marker="^", markersize=14, color=MUTED)
    ax.annotate("robotti", (0, 0), xytext=(12, -4), textcoords="offset points", color=MUTED)

    ax.set_xlim(ys[-1] + dy * 0.7, ys[0] - dy * 0.7)
    ax.set_ylim(-0.06, xs[-1] + dx * 0.8)
    ax.set_aspect("equal")
    ax.set_xlabel("vasen (+)   ←   y (m)   →   oikea (−)", color=MUTED)
    ax.set_ylabel("etäisyys robotista eteen, x (m)", color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    for side in ax.spines.values():
        side.set_visible(False)

    runs = [r for v in data.values() for r in v if r != "hylatty"]
    ok = runs.count("ok")
    reps = max(len(v) for v in data.values())
    ax.set_title(f"{title}: {ok}/{len(runs)} siirtoa onnistui simulaatiossa\n", loc="left",
                 color=INK, fontsize=14)
    ax.text(0, 1.015, f"Ruutu = kohteen paikka, {reps} toistoa. Este {OBSTACLE_H * 100:.0f} cm korkea.",
            transform=ax.transAxes, color=MUTED)
    handles = [Patch(color=shade(1), label="perusohjain onnistui" if strategy else "kaikki onnistuivat"),
               Patch(color=shade(0), label="kaikki epäonnistuivat"),
               Patch(color=EMPTY, label="validaattori hylkäsi"),
               Patch(color="#f47230", label="kuution lähtöpaikka"),
               Patch(color=INK, label="este")]
    handles += [Patch(color="none", label=f"{k} = {NAMES[k]}") for k in sorted(used)]
    if strategy:
        handles.insert(1, Patch(color=FIXED, label="strategia korjasi"))
        names = {"ylita": "Y = korkea ylitys", "kierra": "K = kierto"}
        handles += [Patch(color="none", label=names[k]) for k in sorted(set(strategy.values()))]
    handles.append(plt.Line2D([], [], color=MUTED, linestyle="--", label="ulottuvuus 85,5 cm"))
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3,
              frameon=False, labelcolor=MUTED)
    fig.savefig(png, dpi=130, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    draw(*sys.argv[1:4])
