"""Demovideo: perusohjain epäonnistuu, LLM valitsee strategian, robotti yrittää uudelleen.
Kuvatekstit tulevat ajon todellisista tuloksista. Vaatii LM Studion.

python demo.py docs/demo.mp4
"""
import sys

import imageio_ffmpeg
import matplotlib
import numpy as np
import pybullet as p
from PIL import Image, ImageDraw, ImageFont

from scenario import Obstacle, Scenario
from sim import HZ, PandaSim
from strategies import STRATEGIES, solve
from task import run

SIZE, FPS = (960, 540), 24
FONT = ImageFont.truetype(matplotlib.get_data_path() + "/fonts/ttf/DejaVuSans.ttf", 24)
TITLE = {"perus": "Perusohjain", "ylita": "LLM valitsi: korkea ylitys", "kierra": "LLM valitsi: kierto"}
RESULT = {"ok": "onnistui", "tormays": "törmäys", "ei_ulotu": "ei ulotu", "putosi": "putosi"}

VIEW = p.computeViewMatrixFromYawPitchRoll([0.4, 0, 0.2], 1.35, 60, -30, 0, 2)
PROJ = p.computeProjectionMatrixFOV(50, SIZE[0] / SIZE[1], 0.05, 5)


def frame(caption):
    rgba = p.getCameraImage(*SIZE, VIEW, PROJ, renderer=p.ER_TINY_RENDERER)[2]
    img = Image.fromarray(np.reshape(rgba, (SIZE[1], SIZE[0], 4)).astype(np.uint8)[:, :, :3])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, SIZE[0], 48], fill=(25, 25, 25))
    d.text((16, 9), caption, font=FONT, fill="white")
    return np.asarray(img).tobytes()


sim = PandaSim()
video = imageio_ffmpeg.write_frames(sys.argv[1], SIZE, fps=FPS, quality=7)
video.send(None)

# Kaksi kohdetta, joissa perusohjain törmää 25 cm esteeseen.
for k, target in enumerate(([0.58, -0.35], [0.717, -0.35]), 1):
    s = Scenario(cube_xy=[0.45, 0.30], target_xy=target, obstacle=Obstacle(xy=[0.5, 0], height=0.25))

    def attempt(name):
        caption = f"Tehtävä {k}/2   {TITLE[name]}"
        plain = PandaSim.step

        def step(self):               # kuva joka 10. askeleella = 24 kuvaa/s
            if self.steps % (HZ // FPS) == 0:
                video.send(frame(caption))
            plain(self)

        PandaSim.step = step
        try:
            r = run(sim, s, STRATEGIES[name])
        finally:
            PandaSim.step = plain
        still = frame(f"{caption}   →   {RESULT.get(r.reason, r.reason)}")
        for _ in range(FPS):          # tulos näkyy sekunnin
            video.send(still)
        return r.reason

    print(target, solve(s, attempt), flush=True)

video.close()
sim.close()
