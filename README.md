# robot-arm-sim

**Robottikäden testausta simulaatiossa: tehtävä annetaan tavallisella kielellä, ja ohjelma mittaa, missä robotti onnistuu ja miksi se epäonnistuu.**

![Robotti törmää esteeseen, valitsee uuden reitin ja onnistuu](docs/demo.gif)

*Perusohjain törmää esteeseen, minkä jälkeen kielimalli valitsee uuden reitin valmiista vaihtoehdoista. Toisessa tehtävässä myös ensimmäinen uusi reitti törmää. Nopeus 1,6x, [video](docs/demo.mp4).*

> **In English:** A robot arm test bench in simulation (Python, PyBullet). A local language model turns a plain-text task into a test scenario, code validates it, and a simulated Franka Panda arm tries to move a cube past an obstacle. Adding two alternative routes raised the success count from 162 to 213 out of 252 simulated transfers. Letting the language model choose the route was no better than a fixed order, and the report says so.

## Tulokset lyhyesti

Perusohjain vie kuution aina samaa reittiä 20 cm korkeudella eikä väistä esteitä. Se on vertailukohta, johon muita reittejä verrataan.

| | Perusohjain | Perusohjain + kaksi vaihtoehtoista reittiä |
|---|---|---|
| Onnistui | 162/252 (64 %) | **213/252 (85 %)** |
| Törmäsi esteeseen | 78/252 (31 %) | 27/252 (11 %) |
| Ei ulottunut kohteeseen | 12/252 (5 %) | 12/252 (5 %) |

- **Vaihtoehtoiset reitit auttoivat.** Ne korjasivat 51 perusohjaimen 90 epäonnistumisesta.
- **Kielimallin valinta ei auttanut.** Kiinteä järjestys "kierrä, sitten ylitä" korjasi samat 51 yhtä monella yrityksellä (135).
- **Törmäyksen aiheuttaa robotin käsi, ei kuutio.** Käsi osui esteeseen ensin 24:ssä ja kyynärvarsi kahdessa niistä 26 kohteesta, joissa perusohjain törmäsi. Reitin on siis jätettävä tilaa kädelle.

Luvut on mitattu simulaatiossa yhdessä asetelmassa: yksi lähtöpaikka ja yksi 25 cm korkea este. Ne eivät kerro oikean robotin suorituskyvystä.

| Perusohjain | Vaihtoehtoiset reitit mukana |
|---|---|
| ![Kartta: perusohjain onnistuu lähellä ja vasemmalla, törmää esteen takana](docs/kartta_perusohjain.png) | ![Kartta: uudet reitit korjaavat suurimman osan oikean puolen törmäyksistä](docs/kartta_vertailu.png) |

*Työalue ylhäältä katsottuna. Robotti vei kuution jokaiseen ruutuun kolme kertaa, ja kuution todellinen lähtöpaikka poikkesi joka kerta enintään 5 mm suuntaansa.*

## Miten se toimii

```mermaid
flowchart LR
    A[Tehtävä tekstinä] --> B[Kielimalli poimii tiedot]
    B --> C[Koodi laskee koordinaatit]
    C --> D{Onko tehtävä mahdollinen?}
    D -- ei --> E[Hylkäys ja syy]
    D -- kyllä --> F[Simulaatio: kuution siirto]
    F --> G{Onnistuiko?}
    G -- kyllä --> H[Tulos]
    G -- ei --> I[Kielimalli valitsee uuden reitin, enintään 3 yritystä]
    I --> F
```

**Kielimalli ei ohjaa robottia eikä päätä, onnistuiko siirto.** Se tulkitsee tekstin ja valitsee valmiista reiteistä. Liikkeet, tarkistukset ja mittaukset ovat tavallista koodia. Kun malli arvaa väärin, robotti ei siis tee mitään, mitä ei ole ohjelmoitu etukäteen.

## Mitä projektissa tehtiin

| Aihe | Toteutus | Koodi |
|---|---|---|
| Robotiikka ja simulaatio | Panda-robotin liikkeet käänteiskinematiikalla, tarttuminen voimarajalla, törmäysten tunnistus | [sim.py](sim.py), [task.py](task.py) |
| Testaus ja mittaaminen | 252 siirron ruudukkoajo, toistettavat tulokset, syy jokaiselle epäonnistumiselle | [grid.py](grid.py), [compare.py](compare.py) |
| Validointi | Mahdottomat tehtävät hylätään ennen simulaatiota, 15/15 testitapausta oikein | [scenario.py](scenario.py) |
| Paikallinen kielimalli | Qwen 9B omalla koneella, vastaus pakotetaan JSON-rakenteeseen | [llm.py](llm.py), [strategies.py](strategies.py) |
| Raportointi | Kartat ja [tulosraportti](docs/raportti.md) syntyvät suoraan mittausdatasta | [raportti.py](raportti.py), [kartta.py](kartta.py) |

Valintojen perustelut: [docs/architecture.md](docs/architecture.md). Kokeilut, virheet ja korjaukset: [docs/devlog.md](docs/devlog.md).

## Mitä opittiin

1. **Parannuksen syy pitää mitata.** Pelkkä luku 162 → 213 näyttäisi kielimallin ansiolta. Vertailu kiinteään järjestykseen osoitti, että hyöty tuli reiteistä: malli valitsi jokaisessa tilanteessa ensin saman reitin.
2. **Kielimalli poimii sanoja paremmin kuin laskee.** Kun malli antoi koordinaatit itse, se sekoitti joskus vasemman ja oikean. Nyt malli poimii suuntasanan ja etäisyyden, ja koodi laskee koordinaatit.
3. **Simulaatiokin pitää tarkistaa.** Otteen piti pettää 20 newtonin kohdalla, mutta noin 29 newtonin kuorma pysyi kyydissä. Syy oli sormien kitka, joka kantoi osan kuormasta. Korjauksen jälkeen raja toimi odotetusti: 1,8 kg pysyi ja 1,9 kg putosi.

## Muut mittaukset

| Mittaus | Tulos |
|---|---|
| Tekstin tulkinta, 10 lausetta, joita ei käytetty kehityksessä | 7/10 oikein |
| Näistä virhe, jota ohjelma ei huomannut | 1/10 |
| Lopputuloksen tunnistus, yksi testi kullekin lopputulokselle | 7/7 |
| Kuution paikkavirhe onnistuneessa siirrossa (esimerkkiajo) | 0,1 mm |
| Korkein este, jonka perusohjain ylitti yhdessä testatussa asetelmassa | 17 cm (17,5 cm törmäsi) |

Kymmenen lausetta on pieni joukko, joten 7/10 on vain suuntaa antava.

## Rajoitukset

- Tarttuminen on yksinkertaistettu: kuutio kiinnitetään tarttujaan, eikä kitkaa mallinneta. Ote pettää, kun kuorma ylittää 20 newtonia (noin 2 kg). Raja on oma valinta, joten se ei kerro, mitä oikea Panda jaksaa kantaa.
- Simulaatiossa ei ole välyksiä, anturikohinaa eikä kalibrointivirheitä. Robotin törmäämistä itseensä ei tarkisteta.
- Este on aina 8 cm leveä laatikko, joka ei liiku.
- Kielimalli voi tulkita lauseen väärin niin, että tehtävä on silti mahdollinen. Siksi tulkittu tehtävä tulostetaan aina näkyviin.

**Seuraavaksi kannattaisi kokeilla** useita esteen korkeuksia ja kehittää reitin valintaa erillisellä testialueella. Täydellinen valitsija olisi korjannut samat 51 tapausta 51 yrityksellä 135:n sijaan.

## Kokeile itse (Windows)

Ympäristö tehdään [Miniforgella](https://github.com/conda-forge/miniforge), koska PyBulletille ei ole valmista pip-pakettia uusille Python-versioille Windowsissa.

```
conda env create -f environment.yml
conda activate robottikasi
python main.py "Kuutio on 45 cm edessä ja 30 cm vasemmalla, kohde 58 cm edessä ja 35 cm oikealla. Este on 50 cm edessä keskellä ja 25 cm korkea." --gui --retry
```

`--gui` näyttää ajon ikkunassa ja `--headless` ajaa ilman sitä. `--retry` sallii uudet reitit epäonnistumisen jälkeen.

Tekstin tulkinta tarvitsee [LM Studion](https://lmstudio.ai), jonka palvelin on portissa 1234 ja jossa on malli `qwen/qwen3.5-9b`. Muun OpenAI-yhteensopivan palvelimen voi valita ympäristömuuttujilla `LLM_URL`, `LLM_MODEL` ja `LLM_API_KEY`. Ilman kielimallia tehtävän voi antaa tiedostosta: `--json skenaario.json`.

<details>
<summary>Tulosten toistaminen ja testit</summary>

Aktivoi ympäristö ensin, muuten karttojen piirto kaatuu Windowsissa puuttuvaan DLL-tiedostoon.

```
python grid.py              # perusohjain: 10 x 10 kohdetta, 3 toistoa
python compare.py simuloi   # molemmat vaihtoehtoiset reitit epäonnistuneissa
python compare.py valitse   # kielimalli valitsee reitit
python raportti.py          # kartat ja docs/raportti.md
python demo.py docs/demo.mp4

python paiva1_testi.py          # robotti ja yhteys kielimalliin
python paiva2_testi.py          # siirto ja epäonnistumisen syyt
python paiva3_validaattori.py   # mahdottomien tehtävien hylkäys
python paiva3_llm.py tarkistus  # tekstin tulkinnan osumatarkkuus
```

</details>
