# robot-arm-sim

Robottikäden testiskenaarioita tekstistä simulaatioon paikallisella kielimallilla (LLM).

Kirjoitat tehtävän tavallisella kielellä. Paikallinen malli muuttaa sen skenaarioksi, koodi tarkistaa skenaarion ja Panda-robotti yrittää siirtää kuution PyBullet-simulaatiossa. Ohjelma kertoo, onnistuiko siirto, ja jos ei, niin miksi.

**Päätulos (simulaatiossa, yksi asetelma):** perusohjain onnistui 162/252 siirrossa. Kaksi vaihtoehtoista strategiaa nosti luvun 213/252:een. Kielimallin tekemä strategian valinta ei kuitenkaan ollut parempi kuin yksinkertainen kiinteä järjestys.

Demovideo: [docs/demo.mp4](docs/demo.mp4). Koko raportti: [docs/raportti.md](docs/raportti.md).

![Panda siirtää kuutiota 10 cm esteen yli](docs/siirto.png)

## Putki

```mermaid
flowchart LR
    A[Teksti] --> B[LLM poimii luvut]
    B --> C[Koodi laskee koordinaatit]
    C --> D{Validaattori}
    D -- mahdoton --> E[Hylkäys ja syy]
    D -- kelpaa --> F[PyBullet: kuution siirto]
    F --> G{Onnistuiko?}
    G -- kyllä --> H[Raportti ja kartat]
    G -- ei --> I[LLM valitsee valmiin strategian, enintään 3 yritystä]
    I --> F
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

`--retry` antaa kielimallin valita uuden strategian, jos perusohjain epäonnistuu.

Tulokset ja raportti tehdään alusta näin (aktivoi ympäristö ensin, muuten karttojen piirto kaatuu Windowsissa puuttuvaan DLL-tiedostoon):

```
python grid.py              # perusohjain, 10 x 10 kohdetta, 3 toistoa
python compare.py simuloi   # molemmat strategiat epäonnistuneissa
python compare.py valitse   # LLM valitsee strategiat
python raportti.py          # kartat ja docs/raportti.md
python demo.py docs/demo.mp4
```

## Onnistumiskartat

| Perusohjain | Perusohjain ja strategiat |
|---|---|
| ![Perusohjaimen kartta](docs/kartta_perusohjain.png) | ![Vertailukartta](docs/kartta_vertailu.png) |

Työalue ylhäältä katsottuna. Robotti vie kuution jokaiseen ruutuun kolme kertaa, ja kuution todellinen lähtöpaikka poikkeaa joka kerta enintään 5 mm suuntaansa.

| Tulos | Perusohjain | Perusohjain ja strategiat |
|---|---|---|
| Onnistui | 162/252 (64 %) | 213/252 (85 %) |
| Törmäys | 78/252 (31 %) | 27/252 (11 %) |
| Ei ulotu | 12/252 (5 %) | 12/252 (5 %) |

Validaattori hylkäsi lisäksi 16 ruutua, joita ei lasketa osuuksiin. Osuudet koskevat vain tätä asetelmaa: yksi lähtöpaikka ja yksi 25 cm korkea este.

**Havainto:** törmäysruuduista 24/26:ssa esteeseen osui ensin robotin käsi eikä kuutio, ja kahdessa kyynärvarsi. Esteen kiertävän reitin on siis jätettävä tilaa kädelle, ei vain kuutiolle.

## Oliko kielimallin valinnasta hyötyä?

Ei tässä asetelmassa. Perusohjaimen 90 epäonnistumisesta korjautui:

| Tapa valita strategia | Korjautui | Uusia yrityksiä |
|---|---|---|
| Qwen 9B, enintään 3 yritystä | 51/90 | 135 |
| Kiinteä järjestys: kierto, sitten ylitys | 51/90 | 135 |

Malli valitsi jokaisessa 30 ruudussa ensin kierron, joten se toimi täsmälleen kuin kiinteä sääntö. Parannus tuli valmiiksi kirjoitetuista strategioista, ei mallin päätöksistä. Parannettavaa on: täydellinen valitsija olisi tarvinnut 51 yritystä 135:n sijaan.

Kielimallista oli hyötyä tekstin muuttamisessa skenaarioksi, mihin kiinteä sääntö ei pysty.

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
