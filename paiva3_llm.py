"""Päivä 3: kuinka usein LLM tulkitsee tekstin oikein?
Aja: python paiva3_llm.py kehitys   (lauseet, joilla ohjetta saa hioa)
     python paiva3_llm.py tarkistus (ajetaan vasta, kun ohje on lukittu)"""
import sys
import time

from scenario import from_text


def sc(cube, target, obstacle=None, height=None, mass=0.1):
    """Oikea vastaus samassa muodossa kuin skenaario."""
    ob = {"xy": obstacle, "height": height} if obstacle else None
    return {"cube_xy": cube, "target_xy": target, "obstacle": ob, "cube_mass": mass}


# (teksti, oikea skenaario) tai (teksti, sana, joka hylkäyksen syyssä pitää olla)
SETS = {"kehitys": [
    ("Kuutio on 50 cm robotin edessä ja 20 cm vasemmalla. Vie se pisteeseen 50 cm edessä ja "
     "20 cm oikealla. Suoraan edessä 50 cm päässä on 15 cm korkea este.",
     sc([.5, .2], [.5, -.2], [.5, 0], .15)),
    ("Siirrä kuutio 40 cm edestä, 10 cm oikealta pisteeseen 60 cm edessä, 25 cm vasemmalla.",
     sc([.4, -.1], [.6, .25])),
    ("The cube is at x=0.4, y=-0.3 and must go to x=0.6, y=0.1. A 25 cm tall obstacle stands "
     "halfway between them.", sc([.4, -.3], [.6, .1], [.5, -.1], .25)),
    ("Kuutio painaa 500 grammaa ja on 45 cm edessä, keskellä. Kohde on 30 cm siitä vasemmalle.",
     sc([.45, 0], [.45, .3], mass=.5)),
    ("Kuutio on 550 mm edessä ja 150 mm oikealla. Kohde on 350 mm edessä ja 300 mm vasemmalla.",
     sc([.55, -.15], [.35, .3])),
    ("Kuutio on puoli metriä robotin edessä. Siirrä se.", "puuttuu"),
    ("Kuutio on 50 cm edessä ja 20 cm vasemmalla, kohde 50 cm edessä ja 20 cm oikealla. "
     "Välissä on este.", "puuttuu"),
    ("Vie kuutio 50 cm edestä kahden metrin päähän suoraan eteen.", "ulottuu"),
    ("Kuutio on 45 cm robotin edessä ja 25 cm vasemmalla. Kohde on 55 cm edessä ja 15 cm "
     "vasemmalla.", sc([.45, .25], [.55, .15])),
    ("Vie kuutio paikasta 35 cm edessä, 30 cm oikealla paikkaan 60 cm edessä, 10 cm oikealla. "
     "Este: 50 cm edessä, 20 cm oikealla, korkeus 20 cm.",
     sc([.35, -.3], [.6, -.1], [.5, -.2], .2)),
    ("Kuutio on 60 cm edessä keskellä. Siirrä sitä 20 cm oikealle.", sc([.6, 0], [.6, -.2])),
    ("The cube is 40 cm in front and 30 cm to the left. Move it 10 cm further forward and "
     "to 10 cm on the right side.", sc([.4, .3], [.5, -.1])),
], "tarkistus": [
    ("Kuutio odottaa 35 cm robotin edessä ja 25 cm oikealla. Se pitää saada paikkaan, joka on "
     "65 cm edessä ja 5 cm vasemmalla.", sc([.35, -.25], [.65, .05])),
    ("Nosta kuutio kohdasta 60 cm eteen ja 30 cm vasemmalle ja laske se kohtaan 30 cm eteen ja "
     "30 cm oikealle. Reitillä, 45 cm edessä ja keskellä, on 30 cm korkea pylväs.",
     sc([.6, .3], [.3, -.3], [.45, 0], .3)),
    ("Pick up the cube 55 cm ahead and 10 cm to the right. Place it 40 cm ahead and 35 cm to "
     "the left. There is no obstacle.", sc([.55, -.1], [.4, .35])),
    ("Kaksikiloinen kuutio on 50 cm edessä ja 15 cm oikealla. Kohde: 50 cm edessä, 25 cm "
     "vasemmalla.", sc([.5, -.15], [.5, .25], mass=2)),
    ("Kohde on 0,4 m edessä ja 0,2 m vasemmalla. Kuutio on 0,6 m edessä ja 0,2 m oikealla. "
     "Este on 0,5 m edessä keskellä ja sen korkeus on 0,12 m.",
     sc([.6, -.2], [.4, .2], [.5, 0], .12)),
    ("Kuutio on 40 cm edessä ja 20 cm vasemmalla. Siirrä sitä 25 cm poispäin robotista eteenpäin.",
     sc([.4, .2], [.65, .2])),
    ("Cube at (0.5, 0.25), goal at (0.45, -0.25), obstacle at (0.5, 0.05) with height 180 mm.",
     sc([.5, .25], [.45, -.25], [.5, .05], .18)),
    ("Vie kuutio kohtaan 40 cm edessä ja 30 cm oikealla.", "puuttuu"),
    ("Kuutio on 50 cm edessä ja 20 cm vasemmalla. Vie se 50 cm eteen keskelle. Samassa kohdassa, "
     "50 cm edessä keskellä, on 10 cm korkea este.", "sisällä"),
    ("Siirrä kuutio 45 cm edestä ja 20 cm vasemmalta paikkaan 80 cm edessä ja 60 cm oikealla.",
     "ulottuu"),
]}


def flat(x):
    """Skenaario yhdeksi lukulistaksi vertailua varten."""
    ob = x["obstacle"]
    return [*x["cube_xy"], *x["target_xy"], x["cube_mass"], *([*ob["xy"], ob["height"]] if ob else [])]


def same(a, b):
    a, b = flat(a), flat(b)
    return len(a) == len(b) and all(abs(x - y) < 0.001 for x, y in zip(a, b))


if __name__ == "__main__":
    cases = SETS[sys.argv[1]]
    hits = silent = 0
    for text, want in cases:
        t = time.perf_counter()
        try:
            got = from_text(text).model_dump()
            hit = not isinstance(want, str) and same(got, want)
        except ValueError as e:           # myös Pydanticin virhe on ValueError
            got = str(e).replace("\n", " ")[:160]
            hit = isinstance(want, str) and want in got
        hits += hit
        silent += not hit and isinstance(got, dict)   # väärä skenaario meni läpi huomaamatta
        print(f"{'OK   ' if hit else 'VIRHE'} {time.perf_counter() - t:5.1f} s  {text[:70]}")
        if not hit:
            print("      sai:    ", got, "\n      odotus: ", want)
    print(f"{sys.argv[1]}: {hits}/{len(cases)} oikein, {silent} väärää meni läpi huomaamatta")
