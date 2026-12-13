"""Päivä 1: toimivatko simulaatio ja LM Studio? Aja: python paiva1_testi.py [--gui]"""
import math
import sys
import time

from pydantic import BaseModel

from llm import AXES, ask_json
from sim import PandaSim


class Point(BaseModel):
    x: float
    y: float
    z: float


# 1) Robotti: aja pisteisiin ja mittaa virhe. Viimeinen on tarkoituksella liian kaukana.
sim = PandaSim(gui="--gui" in sys.argv)
for name, pos in [("edessä", (0.5, 0.0, 0.3)), ("vasemmalla", (0.5, 0.2, 0.1)),
                  ("oikealla", (0.5, -0.2, 0.1)), ("liian kaukana", (1.2, 0.0, 0.3))]:
    sim.reset()                        # jokainen piste samasta aloitusasennosta
    t = time.perf_counter()
    err = sim.move_to(pos)
    print(f"{name:14} {pos}  virhe {err * 1000:7.1f} mm  laskenta {time.perf_counter() - t:.2f} s")
    if name == "vasemmalla":
        sim.photo("paiva1.png")

# 2) LM Studio: teksti -> piste -> robotti liikkuu sinne.
text = "Vie työkalu 45 cm robotin eteen, 10 cm vasemmalle ja 25 cm korkeuteen."
t = time.perf_counter()
pt = ask_json("Convert the request to a point. " + AXES, text, Point)
print(f"LLM: {pt}  ({time.perf_counter() - t:.1f} s)")
assert math.dist((pt.x, pt.y, pt.z), (0.45, 0.10, 0.25)) < 0.001, "LLM antoi väärän pisteen"
sim.reset()
print(f"Virhe LLM:n pisteessä {sim.move_to((pt.x, pt.y, pt.z)) * 1000:.1f} mm")
sim.close()
