"""Kuution siirto A:sta B:hen perusohjaimella ja lopputuloksen tarkistus."""
from dataclasses import dataclass

import numpy as np
import pybullet as p

from scenario import CUBE, OBSTACLE, PLACE_TOL
from sim import HZ

CARRY_Z = 0.20        # perusohjaimen kiinteä kuljetuskorkeus
REACH_TOL = 0.01      # työkalun on päästävä 1 cm päähän tavoitteesta
DROP_TOL = 0.03       # ote on pettänyt, jos kuutio on yli 3 cm irti tarttujasta


@dataclass
class Result:
    ok: bool
    reason: str                   # ok, ei_ulotu, tormays, putosi, aikakatkaisu, ohi_kohteesta
    error_mm: float               # kuution etäisyys kohteesta lopussa
    sim_time: float               # simuloitu aika sekunteina


class Failure(Exception):
    """Keskeyttää siirron heti, kun jokin menee pieleen. Viesti on syy."""


def transfer(sim, s, cube, z, via=()):
    """Siirrä kuutio: ylhäältä alas, ote, nosto korkeudelle z, välipisteet, lasku."""
    def go(xy, height):
        if sim.move_line((*xy, height)) > REACH_TOL:
            raise Failure("ei_ulotu")

    go(s.cube_xy, z)              # kuution yläpuolelle
    go(s.cube_xy, CUBE)           # alas
    sim.grab(cube, CUBE)
    go(s.cube_xy, z)              # nosto
    for xy in via:
        go(xy, z)
    go(s.target_xy, z)            # kohteen yläpuolelle
    go(s.target_xy, CUBE + 0.002) # lasku, 2 mm ilmaa alle
    sim.release()
    go(s.target_xy, z)            # tarttuja pois tieltä


def baseline(sim, s, cube):
    """Perusohjain: aina sama reitti, este jätetään kokonaan huomiotta."""
    transfer(sim, s, cube, CARRY_Z)

def run(sim, s, controller=baseline, max_time=30.0, cube_offset=(0.0, 0.0)):
    """Aja yksi skenaario ja palauta tulos.
    cube_offset siirtää kuutiota ohjaimen tietämättä, kuten oikeassa solussa."""
    sim.reset()
    real_xy = (s.cube_xy[0] + cube_offset[0], s.cube_xy[1] + cube_offset[1])
    cube = sim.add_box((*real_xy, CUBE), [CUBE] * 3, s.cube_mass, [0.9, 0.2, 0.2, 1])
    obstacle = None
    if s.obstacle:
        h = s.obstacle.height / 2
        obstacle = sim.add_box((*s.obstacle.xy, h), [OBSTACLE, OBSTACLE, h], 0, [0.3, 0.3, 0.3, 1])

    def cube_pos():
        return np.array(p.getBasePositionAndOrientation(cube)[0])

    def check():                  # ajetaan jokaisella simulaatioaskeleella
        if obstacle is not None and (p.getContactPoints(sim.robot, obstacle)
                                     or p.getContactPoints(cube, obstacle)):
            raise Failure("tormays")
        if sim.grip is not None and np.linalg.norm(cube_pos() - sim.tool_pos()) > DROP_TOL:
            raise Failure("putosi")
        if sim.steps / HZ > max_time:
            raise Failure("aikakatkaisu")

    sim.on_step = check
    try:
        controller(sim, s, cube)
        sim.wait(0.5)             # kuutio saa pysähtyä ennen mittausta
        reason = "ok"
    except Failure as f:
        reason = str(f)
    # Onnistuminen mitataan kuution todellisesta paikasta, ei ohjaimen omasta arviosta.
    error = float(np.linalg.norm(cube_pos() - [*s.target_xy, CUBE]))
    if reason == "ok" and error > PLACE_TOL:
        reason = "ohi_kohteesta"
    return Result(reason == "ok", reason, error * 1000, sim.steps / HZ)
