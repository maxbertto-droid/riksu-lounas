# Riksu Lounas

Riksu Lounas on Pythonilla tehty FastAPI-web-sovellus, joka näyttää Riihimäen ravintoloiden tämän päivän lounaslistat ja hinnat. Sovellus toimii mobiilissa ja tietokoneella, ja sen voi julkaista linkin taakse esimerkiksi Renderiin tai Railwayhin.

## Ominaisuudet

- FastAPI-backend
- Jinja2-näkymä
- responsiivinen punainen käyttöliittymä
- ravintolakohtaiset parserimoduulit
- välimuisti JSON-tiedostossa
- automaattinen päivitys joka aamu klo 06.00 Suomen aikaa
- manuaalinen “Päivitä nyt” -toiminto
- “En osaa päättää” -onnenpyörä
- “Päivän motivaatio” -painike, jossa on 25 päivittäin vaihtuvaa lausetta
- virheenkäsittely: yhden ravintolan epäonnistuminen ei kaada sovellusta

## Asennus paikallisesti

```bash
git clone <oma-reposi-url>
cd riksu-lounas
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Käynnistys paikallisesti

```bash
uvicorn app.main:app --reload
```

Avaa selaimessa:

```text
http://127.0.0.1:8000
```

## Projektirakenne

```text
riksu-lounas/
  app/
    main.py
    config.py
    models.py
    services/
      cache.py
      lunch_fetcher.py
      motivation.py
      scheduler.py
    restaurants/
      base.py
      rukola.py
      estela.py
      sali.py
      obelix.py
      papas_smokery.py
      prisma_buffa.py
      teatterihotelli.py
      pancho_villa.py
      little_india.py
      abc.py
      midori.py
      jiang_nan.py
      fasetti.py
      riihitahti.py
      la_fresco.py
      ullan_pakari.py
    templates/
      index.html
    static/
      styles.css
      app.js
    data/
      lunch_cache.json
  requirements.txt
  Procfile
  render.yaml
  README.md
```

## Miten lounastietojen haku toimii

Jokaisella ravintolalla on oma moduuli kansiossa `app/restaurants/`. Moduuli palauttaa parserin, jossa määritetään ravintolan nimi, ensisijainen lähde, mahdollinen varalähde ja fallback-hinta.

Useimmat ravintolat käyttävät yhteistä `GenericLunchParser`-parseria. Se hakee HTML-sivun, etsii kuluvan päivän otsikon ja poimii sen alta lounasrivit sekä hinnan. Jos tarkkaa päivän osiota ei löydy, se yrittää poimia lounasaiheiset rivit. Jos automaattinen haku ei onnistu, sovellus näyttää selkeän fallback-viestin ja lähdelinkin.

`Midori` käyttää valmiiksi `StaticFallbackParser`-parseria, koska some-/tilausalustapohjaiset lounastiedot eivät yleensä ole luotettavasti luettavissa ilman selainautomaatiota.

## Automaattinen päivitys

`app/services/scheduler.py` luo APScheduler-ajastuksen, joka ajaa lounashaun joka aamu klo 06.00 Suomen aikaa.

Välimuisti tallennetaan tiedostoon:

```text
app/data/lunch_cache.json
```

Jos päivän välimuisti puuttuu tai on vanha, sovellus hakee tiedot uudelleen käynnistyksen tai API-kutsun yhteydessä.

## Uuden ravintolan lisääminen

1. Luo uusi tiedosto kansioon `app/restaurants/`, esimerkiksi:

```python
from app.restaurants.base import GenericLunchParser, RestaurantConfig


def get_parser():
    return GenericLunchParser(
        RestaurantConfig(
            name="Uusi Ravintola",
            url="https://ravintolan-sivu.fi/lounas/",
            fallback_url=None,
            fallback_price=None,
            static_note=None,
        )
    )
```

2. Lisää moduuli `app/restaurants/__init__.py`-tiedostoon.
3. Käynnistä sovellus uudelleen.

Jos ravintolan sivu vaatii JavaScript-renderöintiä, tee sille oma parseriluokka ja dokumentoi asia tähän README-tiedostoon.

## Julkaisu Renderiin

1. Luo GitHub-repositorio ja pushaa projekti sinne.
2. Mene Renderiin ja valitse **New Web Service**.
3. Yhdistä GitHub-repositorio.
4. Käytä asetuksia:

```text
Build Command: pip install -r requirements.txt
Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Vaihtoehtoisesti Render voi käyttää projektin `render.yaml`-tiedostoa.

Huomio: ilmaistason palvelu voi nukahtaa, jolloin ajastettu aamuajo ei välttämättä käynnisty täsmälleen klo 06.00. Jos haluat varman päivittäisen päivityksen, käytä aina päällä olevaa web-palvelua tai erillistä cron-ajoa.

## Julkaisu Railwayhin

1. Luo Railway-projekti.
2. Yhdistä GitHub-repositorio.
3. Railway tunnistaa Python-projektin yleensä automaattisesti.
4. Käytä start-komentona:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## API

```text
GET  /              HTML-käyttöliittymä
GET  /api/lunches   Päivän lounasdata JSON-muodossa
POST /api/refresh   Pakotettu lounastietojen päivitys
GET  /api/motivation Päivän motivaatiolause
GET  /health        Terveystarkistus
```

## Jatkokehitysideat

- Ravintolakohtaiset täsmäparserit jokaiselle sivulle
- SQLite-välimuisti historiaa varten
- suosikkiravintoloiden tallennus selaimeen
- hakutoiminto ja filtterit, kuten “kasvis”, “buffet” tai “alle 13 €”
- erillinen cron-palvelu varmistamaan päivitys myös silloin, kun web-palvelu nukkuu

## Päivitys 15.6.2026

Seuraavat lähteet on asetettu ravintolakohtaisiin moduuleihin:

- Estela: https://www.estela.fi/lounaslista
- Papa’s Smokery BBQ: https://www.papassmokery.fi/kopio-uutisia/
- Pizza & Buffa Prisma Riihimäki: https://www.raflaamo.fi/fi/ravintola/riihimaki/pizza-buffa-prisma-riihimaki/menu/lounas
- Pancho Villa: https://panchovilla.fi/ravintolat/riihimaki/

Käyttöliittymä ei näytä erillistä “Hinta ei löytynyt” -tekstiä. Jos hintaa ei saada haettua, hintarivi jätetään tyhjäksi.
