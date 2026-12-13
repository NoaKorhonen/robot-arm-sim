# Simulaatioraportti

Luotu automaattisesti 2026-12-13 komennolla `python raportti.py`. Kaikki luvut on
mitattu simulaatiossa yhdessä asetelmassa, eivätkä ne kuvaa oikean robotin rajoja.

## Tulos

| Lopputulos | Perusohjain | Perusohjain + LLM-strategia |
| --- | --- | --- |
| onnistui | 162/252 (64 %) | 213/252 (85 %) |
| törmäys | 78/252 (31 %) | 27/252 (11 %) |
| ei ulotu | 12/252 (5 %) | 12/252 (5 %) |

Validaattorin hylkäämät ruudut eivät ole mukana osuuksissa.

## Oliko LLM:n valinnasta hyötyä?

Perusohjain epäonnistui 90 kertaa. Taulukko näyttää, kuinka moni niistä korjautui eri tavoilla.

| Tapa valita strategia | Korjautui | Uusia yrityksiä |
| --- | --- | --- |
| Aina korkea ylitys | 45/90 (50 %) | 90 |
| Aina kierto | 45/90 (50 %) | 90 |
| LLM, vain ensimmäinen valinta | 45/90 (50 %) |  |
| **LLM, enintään 3 yritystä** | 51/90 (57 %) | 135 |
| Kiinteä järjestys: ylitys, sitten kierto | 51/90 (57 %) | 135 |
| Kiinteä järjestys: kierto, sitten ylitys | 51/90 (57 %) | 135 |

Kiinteä järjestys kokeilee lopulta molemmat, joten se korjaa kaiken, minkä nämä kaksi strategiaa
voivat korjata. LLM voi voittaa sen vain vähemmillä yrityksillä. Täydellinen valitsija olisi
tarvinnut 51 yritystä: toimiva strategia heti, ja luovutus, kun kumpikaan ei auta.

**Johtopäätös:** vaihtoehtoiset strategiat laajensivat toimivaa aluetta, mutta LLM:n valinta ei ollut parempi kuin kiinteä järjestys.

## Kartat

![Perusohjain](kartta_perusohjain.png)

![LLM-strategia](kartta_vertailu.png)

## Heikkoudet: ruudut, jotka jäivät korjaamatta

| Kohde x (m) | Kohde y (m) | Syy |
| --- | --- | --- |
| 0.517 | -0.15 | törmäys 3x |
| 0.583 | -0.15 | törmäys 3x |
| 0.583 | -0.05 | törmäys 3x |
| 0.583 | 0.05 | törmäys 3x |
| 0.65 | -0.15 | törmäys 3x |
| 0.65 | -0.05 | törmäys 3x |
| 0.65 | 0.05 | törmäys 3x |
| 0.717 | -0.45 | törmäys 3x |
| 0.717 | 0.45 | ei ulotu 3x |
| 0.783 | -0.25 | törmäys 3x |
| 0.783 | 0.25 | ei ulotu 3x |
| 0.85 | -0.05 | ei ulotu 3x |
| 0.85 | 0.05 | ei ulotu 3x |
