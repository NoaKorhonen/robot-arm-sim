"""Päivä 3: hylkääkö validaattori mahdottomat skenaariot? Ei tarvitse LLM:ää eikä robottia."""
import sys

from pydantic import ValidationError

from scenario import Scenario

OK = {"cube_xy": [0.5, 0.2], "target_xy": [0.5, -0.2], "obstacle": {"xy": [0.5, 0], "height": 0.15}}

# (nimi, muutos kelvolliseen skenaarioon, sana joka virheessä pitää olla; None = pitää kelvata)
CASES = [
    ("kelvollinen", {}, None),
    ("ilman estettä", {"obstacle": None}, None),
    ("kohde juuri ulottuvilla", {"target_xy": [0.85, 0]}, None),
    ("este aivan kuution vieressä", {"obstacle": {"xy": [0.5, 0.134], "height": 0.1}}, None),
    ("kohde liian kaukana", {"target_xy": [0.7, 0.5]}, "ulottuu"),
    ("kuutio jalustan päällä", {"cube_xy": [0.05, 0.05]}, "jalustan"),
    ("kohde esteen sisällä", {"target_xy": [0.52, 0.01]}, "kohde on esteen"),
    ("kuutio esteen sisällä", {"cube_xy": [0.5, 0.05]}, "kuutio on esteen"),
    ("este jalustan päällä", {"obstacle": {"xy": [0.1, 0], "height": 0.1}}, "este on robotin"),
    ("kuutio jo kohteessa", {"target_xy": [0.5, 0.19]}, "jo kohteessa"),
    ("liian painava", {"cube_mass": 4}, "less_than_equal"),
    ("negatiivinen esteen korkeus", {"obstacle": {"xy": [0.5, 0], "height": -0.1}}, "greater_than"),
    ("kolme koordinaattia", {"cube_xy": [0.5, 0.2, 0.1]}, "too_long"),
    ("ei ole luku", {"cube_xy": [float("nan"), 0.2]}, "finite_number"),
    ("tuntematon kenttä", {"väri": "punainen"}, "extra_forbidden"),
]

wrong = 0
for name, change, want in CASES:
    try:
        Scenario(**{**OK, **change})
        got = None
    except ValidationError as e:
        got = str(e)
    hit = got is None if want is None else got is not None and want in got
    wrong += not hit
    print("OK   " if hit else "VIRHE", name, "->", "kelpaa" if got is None else "hylätty")
print(f"{len(CASES) - wrong}/{len(CASES)} oikein")
sys.exit(1 if wrong else 0)
