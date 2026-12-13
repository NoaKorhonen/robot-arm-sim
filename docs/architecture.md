# Miten tämä toimii

| Tiedosto | Tehtävä |
|---|---|
| `main.py` | Yhden komennon ajo: teksti tai JSON sisään, tulos ulos |
| `llm.py` | Yhteys LM Studioon, vastaus pakotetaan JSON-rakenteeseen |
| `scenario.py` | Skenaarion rakenne, fysikaaliset tarkistukset, tekstin tulkinta |
| `task.py` | Perusohjain, kuution siirto ja lopputuloksen tarkistus |
| `sim.py` | PyBullet: robotti, liikkeet, tarttuminen, ikkuna |

## 1. Teksti skenaarioksi

LLM täyttää lomakkeen: lainaus tekstistä, suuntasana (esim. `left`) ja etäisyys. Koodi muuttaa suuntasanat etumerkeiksi ja laskee suhteelliset paikat ("20 cm kuutiosta oikealle").

**Miksi näin?** Kun malli sai antaa koordinaatit suoraan, se vaihtoi joskus vasemman ja oikean, eikä validaattori voi huomata sitä. Malli on hyvä poimimaan sanoja ja huono laskemaan, joten laskeminen siirrettiin koodille.

Koordinaatisto: robotin jalusta on origo, x eteen, y vasemmalle, z ylös, yksikkö metri.

## 2. Validaattori

Pydantic tarkistaa rakenteen ja tyypit. Lisäksi hylätään fysikaalisesti mahdottomat: kohde yli 85,5 cm päässä (Pandan datalehden ulottuvuus), paikka jalustan päällä, kuutio tai kohde esteen sisällä, kuutio jo kohteessa, kuorma yli 3 kg.

**Miksi raja on väljä?** Validaattori hylkää vain varmasti mahdottomat. Rajatapaukset ratkaisee simulaatio, koska juuri niitä halutaan kartoittaa. Mitattuna työkalu yltää suoraan eteen alle 1 cm virheellä vielä 80 cm päähän, mutta ei enää 82 cm päähän.

## 3. Simulaatio

- **Käänteiskinematiikka:** PyBullet laskee, mitkä nivelkulmat vievät työkalun haluttuun pisteeseen. Nivelten säätimet ajavat kulmat kohdalleen.
- **Suora liike:** matka jaetaan välipisteisiin, jotta työkalu kulkee suoraa viivaa eikä kaarta.
- **Perusohjain:** aina sama reitti: ylhäältä alas, ote, nosto 20 cm korkeudelle, suoraan kohteen ylle, lasku. Estettä ei oteta huomioon. Siksi sille syntyy selvä raja, johon vaihtoehtoisia strategioita voi verrata.
- **Tarttuminen:** kiinnitysrajoite, jonka suurin voima on 20 N. Sormien kosketus kuutioon on pois päältä otteen ajan, koska muuten niiden kitka kantaisi osan kuormasta.

## 4. Lopputulos

Jokaisella simulaatioaskeleella tarkistetaan törmäys, otteen pettäminen ja aikaraja. Lopussa mitataan kuution todellinen paikka. Ohjaimen omaan arvioon ei luoteta.

| Syy | Ehto |
|---|---|
| `ei_ulotu` | työkalu jäi yli 1 cm päähän tavoitepisteestä |
| `tormays` | robotti tai kuutio osui esteeseen |
| `putosi` | kuutio irtosi yli 3 cm tarttujasta |
| `aikakatkaisu` | simuloitu aika ylitti 30 s |
| `ohi_kohteesta` | kuutio jäi yli 2 cm päähän kohteesta |

Maailma rakennetaan alusta ennen jokaista ajoa, joten sama skenaario antaa saman tuloksen.

## Roolit (osin tulossa)

- **Generaattori (LLM):** teksti skenaarioksi. Valmis.
- **Todentaja (koodi):** validaattori ja simulaatio. Valmis. Ei koskaan LLM.
- **Strategianvalitsija (LLM):** valitsee epäonnistuneeseen tilanteeseen valmiiksi kirjoitetun strategian, enintään 3 yritystä. Päivä 5.

## Paikallisuus

Malli ajetaan omalla koneella, joten tehtävien tekstit eivät lähde verkkoon. Koska rajapinta on OpenAI-yhteensopiva, palvelimen ja mallin voi vaihtaa ympäristömuuttujilla.
