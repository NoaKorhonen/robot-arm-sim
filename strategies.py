"""Vaihtoehtoiset strategiat ja niiden valinta LLM:llä.
LLM valitsee vain nimen listasta. Liikkeet on kirjoitettu valmiiksi tänne."""
from typing import Literal

from pydantic import BaseModel

from llm import ask_json
from scenario import CUBE, OBSTACLE
from task import baseline, transfer

MAX_RETRIES = 3
OVER_MARGIN = 0.05    # ylityksessä kuution alle jää 5 cm ilmaa
HAND_MARGIN = 0.10    # kierrossa tilaa kädelle (käsi on noin 20 cm leveä)


def over(sim, s, cube):
    """Ylitä: nosta kuutio selvästi esteen yläpuolelle."""
    transfer(sim, s, cube, s.obstacle.height + CUBE + OVER_MARGIN)


def around(sim, s, cube):
    """Kierrä: kulje matalalla esteen ja robotin välistä."""
    x = s.obstacle.xy[0] - OBSTACLE - HAND_MARGIN
    transfer(sim, s, cube, 0.20, via=[(x, s.cube_xy[1]), (x, s.target_xy[1])])


STRATEGIES = {"perus": baseline, "ylita": over, "kierra": around}


class Choice(BaseModel):
    """Perustelu ennen valintaa, jotta malli käy tilanteen läpi ensin."""
    reason: str
    strategy: Literal["ylita", "kierra", "luovuta"]


PROMPT = """A robot arm moves a cube past an obstacle. The base is at (0, 0), x is forward, y is left, metres.
The previous attempt failed. Choose the next strategy:
- ylita: lift the cube high above the obstacle and go straight to the target. The higher the arm is, the shorter its reach.
- kierra: stay low and go around the obstacle on the robot's side of it, then straight out to the target.
- luovuta: give up, when no route can help.
Failure reasons: tormays = robot or cube hit the obstacle, ei_ulotu = the arm does not reach the point,
putosi = the cube fell. Straight down the arm reaches about 0.80 m from the base at low height.
Do not choose a strategy that was already tried. Give the reason in one short sentence."""


def describe(s, history):
    """Tilanne tekstinä. Malli saa vain sen, minkä ohjainkin tietää."""
    ob = f"obstacle at {s.obstacle.xy}, height {s.obstacle.height}" if s.obstacle else "no obstacle"
    tried = ", ".join(f"{name}: {reason}" for name, reason in history)
    return f"cube at {s.cube_xy}, target at {s.target_xy}, {ob}. Attempts so far: {tried}"


def choose(s, history):
    return ask_json(PROMPT, describe(s, history), Choice).strategy


def solve(s, attempt, pick=choose):
    """Perusohjain ensin, sitten enintään 3 uutta yritystä.
    attempt(nimi) ajaa strategian ja palauttaa syyn, pick valitsee seuraavan."""
    history = [("perus", attempt("perus"))]
    while history[-1][1] != "ok" and len(history) <= MAX_RETRIES:
        name = pick(s, history)
        if name == "luovuta" or name in [h[0] for h in history]:
            break                     # sama strategia antaisi saman tuloksen
        history.append((name, attempt(name)))
    return history
