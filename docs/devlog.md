# Työpäiväkirja

Projekti eteni seitsemässä vaiheessa. Tiedostonimien `paiva1`, `paiva2` ja `paiva3` numerot tarkoittavat samoja vaiheita. Vaiheiden 1 ja 2 merkinnät on kirjoitettu jälkikäteen samana iltana, ja niiden kellonajat ovat tiedostojen aikaleimoista.

## 2026-12-13 noin 22.03: Vaihe 1, ympäristö ja ensimmäinen liike

**Tehtiin:** Miniforge, PyBullet 3.25, Panda-robotti, yhteys LM Studioon.

**Valinta:** conda-forge pipin sijaan, koska PyPI:n uusin valmis Windows-paketti PyBulletille oli Python 3.5:lle ja muuten olisi tarvittu C++-kääntäjä.

**Epäonnistui:**
- Mallin päättely käytti kaikki 2 500 tokenia (57 s) eikä vastausta tullut. Päättely kytkettiin pois.
- Malli antoi pisteen robotin taakse, vaikka tekstissä luki "eteen". Suuntasanat sidottiin ohjeessa akseleihin: samat kuusi lausetta menivät 3/6 → 6/6.

**Mitattiin:** työkalun virhe alle 0,03 mm kolmessa pisteessä, 388 mm liian kaukaisessa pisteessä. Muistinkäyttö noin 150 Mt.

## 2026-12-13 noin 22.15: Vaihe 2, kuution siirto

**Tehtiin:** suora liike, tarttuminen rajoitteella, perusohjain ja lopputuloksen tarkistus.

**Mitattiin:** 7/7 lopputulosta tunnistettiin. 17 cm este meni läpi, 17,5 cm törmäsi. Kuution pohja kulkee 17,5 cm korkeudella, joten raja on odotettu. Sama skenaario antoi kahdesti saman tuloksen.

**Korjattiin myöhemmin (noin 22.20):** otteen piti pettää 20 N kohdalla, mutta 3 kg kuutio (noin 29 N) pysyi kyydissä. Syy oli sormien kitka, joka kantoi osan kuormasta. Sormien kosketus kytkettiin pois otteen ajaksi. Sen jälkeen 1,8 kg pysyi ja 1,9 kg putosi.

## 2026-12-13 noin 22.43: Vaihe 3, teksti skenaarioksi

**Tehtiin:** skenaarion rakenne, validaattori, tulkinta tekstistä, `main.py`.

**Menetelmä:** ohjetta hiottiin kehityslauseilla. Erillinen tarkistusjoukko ajettiin kerran, kun ohje oli lukittu.

**Kokeiltiin (Qwen 9B, 12 kehityslausetta):**

| Rakenne | Oikein | Huomio |
|---|---|---|
| Koordinaatit suoraan | 8/12 | kaikki 4 virhettä menivät läpi huomaamatta |
| Lainaus + koordinaatit | 6/12 | lainaus oikein, etumerkki väärin |
| Lainaus + valinnainen suuntasana | 3/12 | malli jätti suuntasanan tyhjäksi |
| Neljä etäisyyttä, erillinen kenttä puuttuvalle paikalle | 8/12 | suhteelliset paikat ja koordinaatit väärin |
| Neljä etäisyyttä, esimerkit | 8/12 | virheistä 1 meni läpi huomaamatta |
| Sama, negatiiviset sallittu | 6/12 | sama suunta kahdesti, 3 läpi huomaamatta |
| **Pakollinen suuntasana + etäisyys** | **9/12** | 1 läpi huomaamatta, valittiin tämä |

Gemma 26B sai valitulla rakenteella 8/12, joten Qwen säilytettiin.

**Tarkistusjoukko:** 7/10 oikein. Kaksi kolmesta virheestä päätyi hylkäykseen ja yksi meni läpi huomaamatta (sivusuunta jäi pois englanninkielisestä lauseesta).

**Opittiin:** malli poimii sanat luotettavammin kuin laskee etumerkit. Laskeminen kuuluu koodille.

## 2026-12-13 22.57: Vaihe 4, perusohjaimen onnistumiskartta

**Tehtiin:** `grid.py` (10 × 10 kohdetta, 3 toistoa) ja `kartta.py`.

**Mitattiin:** 252 siirtoa 138 sekunnissa. 162 onnistui, 78 törmäsi, 12 ei ulottunut. Validaattori hylkäsi 16 ruutua.

**Epäonnistui:** kartan piirto kaatui DLL-virheeseen, kun ympäristöä ei ollut aktivoitu. Aktivoituna se toimii, ja tämä lisättiin README:hen.

**Tarkistettiin:** ruutu (0,78; -0,25) törmäsi, vaikka kuution reitti kiertää esteen. Osumakohdat selvitettiin ajamalla jokainen törmäysruutu kerran ilman poikkeamaa: 24 ruudussa osui käsi, kahdessa kyynärvarsi, ei kertaakaan kuutio ensin. Kartta oli oikein.

**Opittiin:** 5 mm poikkeama ei muuttanut yhdenkään ruudun tulosta. Tässä asetelmassa tuloksen ratkaisee reitti eikä kuution paikan pieni epätarkkuus.

## 2026-12-13 23.05: Vaihe 5, strategiat ja niiden valinta

**Tehtiin:** korkea ylitys, kierto ja Qwenin tekemä valinta, enintään 3 yritystä.

**Mitattiin:** kumpikin strategia korjasi 45/90 epäonnistumista, yhdessä 51/90. Onnistumiset nousivat 162 → 213 / 252.

**Ei toiminut toivotusti:** Qwen valitsi kaikissa 30 ruudussa ensin kierron. Se ei myöskään jättänyt yrittämättä silloin, kun kumpikaan strategia ei auttanut. Tulos ja yritysten määrä (135) olivat samat kuin kiinteällä järjestyksellä "kierto, sitten ylitys".

**Opittiin:** ilman vertailua kiinteään sääntöön parannus olisi näyttänyt LLM:n ansiolta. Ohjetta ei hiottu tämän jälkeen, koska sama ruudukko on myös mittari ja hiominen olisi kaunistellut tulosta.

## 2026-12-13 23.05: Vaihe 6, automaattinen raportti

**Tehtiin:** `raportti.py` laskee kaikki luvut CSV:istä, piirtää kartat ja listaa korjaamatta jääneet ruudut. Myös johtopäätös lasketaan luvuista.

**Jatkoideoita:** kaatuva tai siirrettävä este ja työntöstrategia, useampi esteen korkeus, valintaohjeen kehitys erillisellä ruudukolla.

## 2026-12-13 23.10: Vaihe 7, demovideo ja julkaisu

**Tehtiin:** `demo.py` tallentaa 31 sekunnin videon kahdesta tehtävästä. Kuvatekstit tulevat ajon tuloksista. Toisessa tehtävässä Qwenin ensimmäinen valinta (kierto) törmää ja vasta toinen (korkea ylitys) onnistuu.

**Korjattiin:** ensimmäisestä versiosta puuttui kohteen merkintä ja robotin yläosa rajautui pois.

**Tarkistettiin:** vaiheen 2 testit, validaattorin testit, pieni ruudukkoajo ja puuttuvan tiedon hylkäys menivät läpi lopullisella koodilla. Projekti on yksityisessä GitHub-repositoriossa.

## 2026-12-13 23.27: Dokumentoinnin viimeistely

**Tehtiin:** README kirjoitettiin uudelleen niin, että demo ja päätulos näkyvät heti. Mukaan tuli lyhyt englanninkielinen tiivistelmä.

**Korjattiin:** vanha README väitti, ettei kiinteä sääntö pysty tulkitsemaan tekstiä. Sitä ei ollut mitattu, joten väite poistettiin. Työpäiväkirjan "päivät" muutettiin vaiheiksi, koska kaikki tehtiin samana iltana.

**Tarkistettiin:** linkit ja pääluvut koodilla. Paikallinen Gemma-malli luki README:n ilman taustatietoja ja ymmärsi päätuloksen oikein. Sille epäselvät termit selitettiin.
