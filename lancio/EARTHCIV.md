# Proporre la mappa a EarthCiv

[EarthCiv](https://earthciv.org/) è l'elenco delle mappe fatte nello stile di usaciv. Accetta anche mappe di una
regione. Per farsi elencare si compila un modulo su GitHub; qui sotto ci sono i valori già pronti da incollare.
**La proposta non è stata inviata**: va fatta da Filippo, dal suo account GitHub, a sito pubblicato.

Modulo: <https://github.com/earthciv/earthciv/issues/new?template=add-your-map.yml>

Prima conviene cercare «nordest» o `aquiladellanotte/nordestciv` nella casella di ricerca di earthciv.org: l'elenco è
nato da ricerche su GitHub e la mappa potrebbe esserci già. In quel caso nel modulo si sceglie «Correct my map's
listing».

## Valori per il modulo

| Campo | Valore |
| --- | --- |
| What should happen? | Add my map |
| Map name | Nord-Est (Veneto e Trentino-Alto Adige) |
| Repository | https://github.com/aquiladellanotte/nordestciv |
| Live address | https://nordest.virtualux.it/ |
| Places it covers | Veneto and Trentino-Alto Adige/Südtirol, Italy (IT) |
| Languages | Italian |
| One-sentence description | Veneto and Trentino-Alto Adige (north-east Italy) as a hex strategy map of 52 labour-market areas, 9 provinces and 842 municipalities, built from ISTAT, MEF, ISPRA, Eurostat and OpenStreetMap open data. |
| Licence | MIT |
| Your Twitter / X handle | facoltativo: lo decide Filippo |
| Anything else | Made by Virtualux (https://www.virtualux.it/), based on usaciv by Andrej Karpathy. Please credit the map to "Virtualux". |

I numeri della descrizione vengono dai dati pubblicati (`web/data/cities.json`, `states.json`, `counties.json`).

## Due cose da sapere

- **La mappa si apre dentro EarthCiv, in un riquadro.** EarthCiv elenca una mappa pubblicata solo se il sito si lascia
  incorniciare. Il nostro sito non manda intestazioni che lo impediscano (`X-Frame-Options` o `frame-ancestors`): da
  ricontrollare a sito pubblicato, aprendo la pagina che EarthCiv crea per la mappa.
- **Il nome e la foto dell'autore** EarthCiv li prende dall'account GitHub che possiede il repository
  (`aquiladellanotte`). Per essere accreditati come «Virtualux», con il link al sito al posto del profilo, va chiesto
  nel campo «Anything else», come scritto sopra.

## In alternativa, una pull request

L'elenco è il file `web/data/ports.json` del repository di EarthCiv. La voce sarebbe:

```json
{
  "id": "nordest",
  "name": "Nord-Est (Veneto e Trentino-Alto Adige)",
  "emblem": "⛰️",
  "status": "live",
  "scope": "region",
  "region": "Europe",
  "countries": ["IT"],
  "center": [11.6, 46.0],
  "languages": ["it"],
  "license": "MIT",
  "repo": "aquiladellanotte/nordestciv",
  "author": "Virtualux",
  "author_url": "https://www.virtualux.it/",
  "url": "https://nordest.virtualux.it/",
  "embed": true,
  "description": "Veneto and Trentino-Alto Adige (north-east Italy) as a hex strategy map of 52 labour-market areas, 9 provinces and 842 municipalities, built from ISTAT, MEF, ISPRA, Eurostat and OpenStreetMap open data."
}
```

`center` è il baricentro degli esagoni di terra delle due regioni (longitudine 11,6; latitudine 46,0), calcolato da
`web/data/world.json`. Se in Italia c'è già una mappa con il segnaposto vicino, EarthCiv chiede di spostare il
proprio un poco. Chi manda la pull request deve anche aggiornare il conteggio `CATALOG_PORT_COUNT` e lanciare il
test indicato nel README di EarthCiv.
