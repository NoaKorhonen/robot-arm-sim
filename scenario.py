"""Skenaarion rakenne, fysikaaliset tarkistukset ja luonti tekstistä LLM:llä."""
import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from llm import ask_json

CUBE = 0.025          # kuution sivun puolikas (kuutio on 5 cm)
OBSTACLE = 0.04       # esteen leveyden puolikas (este on 8 cm leveä)
PLACE_TOL = 0.02      # kuution on jäätävä 2 cm päähän kohteesta
MAX_REACH = 0.855     # Pandan suurin ulottuvuus datalehdestä (m)
MIN_REACH = 0.15      # tätä lähempänä on robotin oma jalusta
MAX_MASS = 3.0        # Pandan suurin kuorma datalehdestä (kg)

XY = Annotated[list[float], Field(min_length=2, max_length=2)]


class Obstacle(BaseModel):
    xy: XY
    height: float = Field(gt=0, le=1.0)


class Scenario(BaseModel):
    """Tarkistettu skenaario. Virheellistä ei voi edes luoda: Pydantic heittää virheen."""
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")
    cube_xy: XY
    target_xy: XY
    obstacle: Obstacle | None = None
    cube_mass: float = Field(default=0.1, gt=0, le=MAX_MASS)

    @model_validator(mode="after")
    def physical_checks(self):
        # Hylätään vain varmasti mahdottomat. Rajatapaukset ratkaisee simulaatio.
        for name, xy in (("kuutio", self.cube_xy), ("kohde", self.target_xy)):
            r = math.hypot(*xy)
            if r > MAX_REACH:
                raise ValueError(f"{name} on {r:.2f} m päässä, robotti ulottuu {MAX_REACH} m")
            if r < MIN_REACH:
                raise ValueError(f"{name} on robotin jalustan päällä")
            if self.obstacle and overlap(xy, self.obstacle.xy):
                raise ValueError(f"{name} on esteen sisällä")
        if self.obstacle and math.hypot(*self.obstacle.xy) < MIN_REACH + OBSTACLE:
            raise ValueError("este on robotin jalustan päällä")
        # Muuten siirto "onnistuisi", vaikka robotti ei tekisi mitään.
        if math.dist(self.cube_xy, self.target_xy) <= PLACE_TOL:
            raise ValueError("kuutio on jo kohteessa")
        return self


def overlap(xy, obstacle_xy):
    """Menevätkö kuutio ja este päällekkäin ylhäältä katsottuna?"""
    return all(abs(a - b) < CUBE + OBSTACLE for a, b in zip(xy, obstacle_xy))


class Place(BaseModel):
    """Paikka niin kuin teksti sen sanoo. Malli vain poimii, koodi laskee.
    Suunta on sana eikä etumerkki, koska malli erehtyi etumerkeissä."""
    quote: str
    depth_word: Literal["forward", "backward", "none"]
    depth: float = Field(ge=0)
    side_word: Literal["left", "right", "middle", "none"]
    side: float = Field(ge=0)
    measured_from: Literal["robot", "cube"]

    def xy(self, cube_xy=None):
        x = self.depth * {"forward": 1, "backward": -1, "none": 0}[self.depth_word]
        y = self.side * {"left": 1, "right": -1, "middle": 0, "none": 0}[self.side_word]
        if x == y == 0:
            return None                       # tekstissä ei ollut paikkaa
        if self.measured_from == "cube" and cube_xy:
            x, y = x + cube_xy[0], y + cube_xy[1]
        return [x, y]

class Draft(BaseModel):
    """Mallin vastaus ennen tarkistusta."""
    cube: Place
    target: Place
    has_obstacle: bool
    obstacle: Place
    obstacle_height: float | None
    cube_mass: float | None


PROMPT = """Extract a pick-and-place task from the text. Do not calculate sums, only copy numbers.
cube = where the cube is now, target = where it must go, obstacle = what stands in the way.
For each place:
- quote: the words of the text that give the place, "" if the text does not give it
- depth_word and depth: forward or backward, and how many metres
- side_word and side: left or right, and how many metres. middle and 0 if it is in the middle
- measured_from: "cube" if the distance starts from the cube or tells how much to move it, otherwise "robot"
Distances are never negative. Use none and 0 for a direction the text does not mention.
Finnish: edessä/eteen/edestä = forward, takana/taakse = backward, vasemmalla/vasemmalle/vasemmalta = left,
oikealla/oikealle/oikealta = right, keskellä = middle.
Coordinates (x, y): x is forward. Positive y is left, negative y is right.
Convert cm and mm to metres and grams to kilograms. Never guess: a missing place has both directions none,
a missing obstacle_height or cube_mass is null.

Examples of single places:
"70 cm edessä ja 5 cm oikealla" -> forward 0.7, right 0.05, measured_from robot
"30 cm edestä, 5 cm vasemmalta" -> forward 0.3, left 0.05, measured_from robot
"35 cm edestä" -> forward 0.35, none 0, measured_from robot
"x=0.3, y=-0.15" -> forward 0.3, right 0.15, measured_from robot
"(0.35, 0.4)" -> forward 0.35, left 0.4, measured_from robot
"kohde on 12 cm kuutiosta oikealle" -> none 0, right 0.12, measured_from cube
"siirrä sitä 8 cm taaksepäin" -> backward 0.08, none 0, measured_from cube"""

def from_text(text):
    """Teksti -> LLM -> tarkistettu skenaario. Virhe, jos tieto puuttuu tai on mahdoton."""
    d = ask_json(PROMPT, text, Draft)
    cube = d.cube.xy()
    data = {"cube_xy": cube, "target_xy": d.target.xy(cube)}
    if d.has_obstacle:
        data["obstacle"] = {"xy": d.obstacle.xy(cube), "height": d.obstacle_height}
    missing = [k for k, v in {**data, **data.get("obstacle", {})}.items() if v is None]
    if missing:
        raise ValueError("tekstistä puuttuu: " + ", ".join(missing))
    if d.cube_mass is not None:
        data["cube_mass"] = d.cube_mass
    return Scenario(**data)
