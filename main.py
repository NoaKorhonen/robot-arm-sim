"""Koko ketju yhdellä komennolla: teksti -> LLM -> validaattori -> simulaatio -> tulos.

python main.py "Kuutio on 50 cm edessä ja 20 cm vasemmalla, kohde 50 cm edessä ja 20 cm oikealla." --gui
python main.py --json skenaario.json --headless
"""
import argparse
import sys
from pathlib import Path

from scenario import Scenario, from_text
from sim import PandaSim
from strategies import STRATEGIES, solve
from task import run

ap = argparse.ArgumentParser()
ap.add_argument("text", nargs="?", help="tehtävä suomeksi tai englanniksi")
ap.add_argument("--json", help="valmis skenaario tiedostosta, ei tarvitse LLM:ää")
mode = ap.add_mutually_exclusive_group()
mode.add_argument("--gui", action="store_true", help="näytä ikkunassa, hidastettuna")
mode.add_argument("--headless", action="store_true", help="ilman ikkunaa (oletus)")
ap.add_argument("--retry", action="store_true",
                help="anna LLM:n valita uusi strategia, jos perusohjain epäonnistuu")
ap.add_argument("--pause", type=float, default=0, help="pidä ikkuna auki lopuksi (s)")
args = ap.parse_args()

try:
    if args.json:
        s = Scenario.model_validate_json(Path(args.json).read_text(encoding="utf-8"))
    elif args.text:
        s = from_text(args.text)
    else:
        ap.error("anna teksti tai --json")
except ValueError as e:
    sys.exit(f"Skenaario hylättiin: {e}")

print("Skenaario:", s.model_dump_json(), flush=True)
sim = PandaSim(gui=args.gui)


def attempt(name):
    r = run(sim, s, STRATEGIES[name])
    print(f"{name}: {r.reason}, kuutio {r.error_mm:.1f} mm kohteesta, "
          f"simuloitu {r.sim_time:.1f} s", flush=True)
    return r.reason


if args.retry and s.obstacle:         # strategiat koskevat esteen väistämistä
    solve(s, attempt)
else:
    attempt("perus")
sim.hold(args.pause)
sim.close()
