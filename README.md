# robot-arm-sim

Robottikäden testiskenaarioita tekstistä simulaatioon paikallisella kielimallilla (LLM).

Kirjoitat tehtävän tavallisella kielellä. Paikallinen malli muuttaa sen skenaarioksi, koodi tarkistaa skenaarion ja Panda-robotti yrittää siirtää kuution PyBullet-simulaatiossa. Ohjelma kertoo, onnistuiko siirto, ja jos ei, niin miksi.

**Tila:** päivät 1–4 / 7 valmiina. Strategianvalinta ja automaattinen raportti puuttuvat vielä.

![Panda siirtää kuutiota 10 cm esteen yli](docs/siirto.png)

## Putki

```mermaid
flowchart LR
    A[Teksti] --> B[LLM poimii luvut]
    B --> C[Koodi laskee koordinaatit]
    C --> D{Validaattori}
    D -- mahdoton --> E[Hylkäys ja syy]
    D -- kelpaa --> F[PyBullet: kuution siirto]
    F --> G[Tulos: ok tai epäonnistumisen syy]
```

LLM ei ohjaa nivelmoottoreita eikä päätä onnistumisesta. Tarkemmin: [docs/architecture.md](docs/architecture.md). Työpäiväkirja: [docs/devlog.md](docs/devlog.md).

## Asennus (Windows)

PyPI:ssä ei ole PyBulletille valmista Windows-pakettia uusille Python-versioille, joten ympäristö tehdään [Miniforgella](https://github.com/conda-forge/miniforge):

```
conda env create -f environment.yml
conda activate robottikasi
```

Tekstistä luotu skenaario tarvitsee LM Studion, jonka palvelin on portissa 1234 ja jossa on malli `qwen/qwen3.5-9b`. Toisen OpenAI-yhteensopivan palvelimen tai mallin voi vaihtaa ympäristömuuttujilla `LLM_URL`, `LLM_MODEL` ja `LLM_API_KEY`.

## Ajo

```
python main.py "Kuutio on 50 cm edessä ja 20 cm vasemmalla, kohde 50 cm edessä ja 20 cm oikealla." --gui
```

`--gui` näyttää ajon ikkunassa puolella nopeudella, `--headless` ajaa ilman ikkunaa. Ilman LLM:ää skenaario annetaan tiedostosta: `--json skenaario.json`.

Onnistumiskartta tehdään kahdella komennolla (aktivoi ympäristö ensin, muuten kartan piirto kaatuu Windowsissa puuttuvaan DLL-tiedostoon):

```
python grid.py
python kartta.py results/perusohjain.csv docs/kartta_perusohjain.png "Perusohjain"
```

## Onnistumiskartta: perusohjain

![Perusohjaimen onnistumiskartta](docs/kartta_perusohjain.png)

Työalue ylhäältä katsottuna. Robotti vie kuution jokaiseen ruutuun kolme kertaa, ja kuution todellinen lähtöpaikka poikkeaa joka kerta enintään 5 mm suuntaansa.

| Tulos | Siirtoja (252) | Osuus |
|---|---|---|
| Onnistui | 162 | 64 % |
| Törmäys | 78 | 31 % |
| Ei ulotu | 12 | 5 % |

Validaattori hylkäsi lisäksi 16 ruutua, joita ei lasketa osuuksiin. Osuudet koskevat vain tätä asetelmaa: yksi lähtöpaikka ja yksi 25 cm korkea este.

**Havainto:** törmäysruuduista 24/26:ssa esteeseen osui ensin robotin käsi eikä kuutio, ja kahdessa kyynärvarsi. Esteen kiertävän reitin on siis jätettävä tilaa kädelle, ei vain kuutiolle.

## Muut mitatut tulokset

Kaikki luvut on mitattu simulaatiossa tai tällä testijoukolla. Ne eivät kuvaa oikean robotin suorituskykyä.

| Mittaus | Tulos |
|---|---|
| Skenaario tekstistä, 10 uutta lausetta lukitulla ohjeella | 7/10 oikein |
| Näistä väärä skenaario, joka meni läpi huomaamatta | 1/10 |
| Validaattorin testitapaukset | 15/15 |
| Lopputuloksen tunnistus, yksi tapaus per syy | 7/7 |
| Kuution paikkavirhe onnistuneessa siirrossa | 0,1 mm |
| Korkein este, jonka perusohjain ylitti yhdessä testatussa asetelmassa | 17 cm (17,5 cm törmäsi) |
| Yhden siirron laskenta ilman ikkunaa | noin 0,6 s |

Testijoukko on pieni, joten 7/10 on suuntaa antava.

## Rajoitukset

- Tarttuminen on yksinkertaistettu: kuutio kiinnitetään tarttujaan rajoitteella. Kitkaa ei mallinneta. Ote pettää, kun rajoitteen pitäisi kantaa yli 20 N, ja tämä raja on oma valinta eikä Pandan mitattu arvo.
- Robotin törmäämistä itseensä ei tarkisteta.
- Simulaatiossa ei ole välyksiä, anturikohinaa eikä kalibrointivirheitä.
- Este on aina 8 cm leveä laatikko, joka ei liiku.
- LLM voi tulkita lauseen väärin niin, että skenaario on silti mahdollinen. Validaattori ei huomaa sitä, joten tulkittu skenaario tulostetaan aina näkyviin.

## Testit

```
python paiva1_testi.py          # robotti ja LLM-yhteys
python paiva2_testi.py          # siirto ja epäonnistumisen syyt (--gui näyttää ikkunassa)
python paiva3_validaattori.py   # mahdottomien skenaarioiden hylkäys
python paiva3_llm.py tarkistus  # tekstin tulkinnan osumatarkkuus
```
