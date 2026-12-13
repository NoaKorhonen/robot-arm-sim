"""Automaattinen raportti: lukee results/-kansion CSV:t ja kirjoittaa docs/raportti.md.
Kaikki luvut lasketaan tiedostoista, mitään ei kirjoiteta käsin.

python raportti.py
"""
import datetime
from collections import Counter, defaultdict

from compare import ALL, BASE, LLM, read
from kartta import draw

NAMES = {"ok": "onnistui", "tormays": "törmäys", "ei_ulotu": "ei ulotu", "putosi": "putosi",
         "aikakatkaisu": "aikakatkaisu", "ohi_kohteesta": "ohi kohteesta"}


def share(part, whole):
    return f"{part}/{whole} ({100 * part / whole:.0f} %)"


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in lines)


base = [r for r in read(BASE) if r["reason"] != "hylatty"]
llm = [r for r in read(LLM) if r["reason"] != "hylatty"]
n = len(base)
count = {"perus": Counter(r["reason"] for r in base), "llm": Counter(r["reason"] for r in llm)}

# Kiinteät säännöt ja paras mahdollinen: mitä olisi korjautunut ilman LLM:ää?
hits = defaultdict(set)
for r in read(ALL):
    if r["reason"] == "ok":
        hits[r["strategy"]].add((r["x"], r["y"], r["rep"]))
failed = n - count["perus"]["ok"]
fixed_llm = count["llm"]["ok"] - count["perus"]["ok"]
first_try = sum(r["reason"] == "ok" and r["retries"] == "1" for r in llm)
best = len(hits["ylita"] | hits["kierra"])
# Yritykset: kiinteä järjestys kokeilee toista strategiaa vain, jos ensimmäinen ei auttanut.
tries_llm = sum(int(r["retries"]) for r in llm)
tries_over_first = failed + failed - len(hits["ylita"])
tries_around_first = failed + failed - len(hits["kierra"])
better = fixed_llm == best and tries_llm < min(tries_over_first, tries_around_first)
verdict = ("vaihtoehtoiset strategiat laajensivat toimivaa aluetta, ja LLM löysi ne vähemmillä "
           "yrityksillä kuin kiinteä järjestys." if better else
           "vaihtoehtoiset strategiat laajensivat toimivaa aluetta, mutta LLM:n valinta ei ollut "
           "parempi kuin kiinteä järjestys.")

# Heikkoudet: ruudut, jotka epäonnistuivat vielä strategioidenkin jälkeen.
weak = defaultdict(Counter)
for r in llm:
    if r["reason"] != "ok":
        weak[r["x"], r["y"]][NAMES[r["reason"]]] += 1

draw(BASE, "docs/kartta_perusohjain.png", "Perusohjain")
draw(LLM, "docs/kartta_vertailu.png", "Perusohjain ja strategiat")

reasons = sorted(set(count["perus"]) | set(count["llm"]), key=lambda r: -count["perus"][r])
text = f"""# Simulaatioraportti

Luotu automaattisesti {datetime.date.today()} komennolla `python raportti.py`. Kaikki luvut on
mitattu simulaatiossa yhdessä asetelmassa, eivätkä ne kuvaa oikean robotin rajoja.

## Tulos

{table(["Lopputulos", "Perusohjain", "Perusohjain + LLM-strategia"],
       [[NAMES[r], share(count["perus"][r], n), share(count["llm"][r], n)] for r in reasons])}

Validaattorin hylkäämät ruudut eivät ole mukana osuuksissa.

## Oliko LLM:n valinnasta hyötyä?

Perusohjain epäonnistui {failed} kertaa. Taulukko näyttää, kuinka moni niistä korjautui eri tavoilla.

{table(["Tapa valita strategia", "Korjautui", "Uusia yrityksiä"],
       [["Aina korkea ylitys", share(len(hits["ylita"]), failed), failed],
        ["Aina kierto", share(len(hits["kierra"]), failed), failed],
        ["LLM, vain ensimmäinen valinta", share(first_try, failed), ""],
        ["**LLM, enintään 3 yritystä**", share(fixed_llm, failed), tries_llm],
        ["Kiinteä järjestys: ylitys, sitten kierto", share(best, failed), tries_over_first],
        ["Kiinteä järjestys: kierto, sitten ylitys", share(best, failed), tries_around_first]])}

Kiinteä järjestys kokeilee lopulta molemmat, joten se korjaa kaiken, minkä nämä kaksi strategiaa
voivat korjata. LLM voi voittaa sen vain vähemmillä yrityksillä. Täydellinen valitsija olisi
tarvinnut {best} yritystä: toimiva strategia heti, ja luovutus, kun kumpikaan ei auta.

**Johtopäätös:** {verdict}

## Kartat

![Perusohjain](kartta_perusohjain.png)

![LLM-strategia](kartta_vertailu.png)

## Heikkoudet: ruudut, jotka jäivät korjaamatta

{table(["Kohde x (m)", "Kohde y (m)", "Syy"],
       [[x, y, ", ".join(f"{k} {v}x" for k, v in c.items())] for (x, y), c in weak.items()])
 if weak else "Kaikki ruudut onnistuivat."}
"""
with open("docs/raportti.md", "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print("Kirjoitettu docs/raportti.md")
