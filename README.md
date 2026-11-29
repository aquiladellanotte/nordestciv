# Nord-Est: mappa strategica di Veneto e Trentino-Alto Adige

**Sito: [nordest.virtualux.it](https://nordest.virtualux.it/)**

![La mappa: Alpi, pianura, laguna e lago di Garda a esagoni, con i banner delle città](docs/images/fase5-mappa.jpg)

Una mappa a esagoni, disegnata come una mappa strategica, che mostra il Veneto e il Trentino-Alto Adige **veri**:
il rilievo e l'uso del suolo, le città con le loro cifre, i distretti produttivi, le infrastrutture, undici lenti da
accendere sul territorio. Ogni numero viene da una fonte pubblica (ISTAT, Ministero dell'Economia, ISPRA, Eurostat,
OpenStreetMap e altre) e nell'**Almanacco** del sito si può risalire al file da cui è stato preso.

È uno strumento da consultare, non un gioco. È un sito statico: moduli JavaScript e Canvas 2D, senza framework, senza
npm e senza passaggi di build. I dati li prepara una piccola pipeline in Python che usa solo la libreria standard.

Realizzato da [Virtualux](https://www.virtualux.it/). Basato su [usaciv](https://karpathy.ai/usaciv/) di Andrej
Karpathy (licenza MIT), che ha fatto la stessa cosa per gli Stati Uniti: da lì vengono il motore della mappa e tutta
la grafica. Che cosa è stato cambiato è scritto in [`NOTICE`](NOTICE).

<table>
  <tr>
    <td><img src="docs/images/fase4-lente-reddito.jpg" alt="La lente del reddito medio dichiarato, con anno, fonte e avvertenza nella legenda"></td>
    <td><img src="docs/images/fase5-vista-citta.jpg" alt="La vista città di Venezia con i suoi distretti"></td>
  </tr>
  <tr>
    <td><img src="docs/images/fase4-laguna.jpg" alt="La laguna di Venezia da vicino, con le meraviglie sull'isola"></td>
    <td><img src="docs/images/fase5-explorer.jpg" alt="L'Explorer: la tabella dei comuni e un grafico"></td>
  </tr>
</table>

## Che cosa c'è

- **La mappa.** 12.160 esagoni di 1,5 km di raggio: boschi, coltivi, colline, cime innevate, la laguna, il Garda, i
  fiumi. Fuori dalle due regioni c'è la nebbia, con i nomi dei vicini.
- **Le città** sono i 52 sistemi locali del lavoro di ISTAT con il centro nelle due regioni: aree definite dagli
  spostamenti casa-lavoro, più grandi del comune che dà loro il nome. Sotto ci sono le 9 province e gli 842 comuni.
- **Le rese.** Cibo, Produzione, Valore aggiunto, Scienza e Cultura, per città e per provincia. Sono addetti per
  settore e valore aggiunto delle imprese: come si calcolano è spiegato in [`docs/RESE.md`](docs/RESE.md).
- **I distretti.** Una città riceve un distretto quando un settore pesa lì molto più che in Italia; dal settore più
  specializzato viene il soprannome («Città della concia», «Città dell'occhiale»). Le regole sono in
  [`docs/DISTRETTI.md`](docs/DISTRETTI.md).
- **Le meraviglie.** Quaranta, ognuna scelta da una regola dichiarata: siti UNESCO, parchi, università, beni
  culturali.
- **Infrastrutture e centrali.** Autostrade, ferrovie principali, aeroporti e porti con il loro traffico, centrali
  elettriche da 10 MW in su.
- **Le lenti.** Densità, crescita della popolazione, indice di vecchiaia, reddito dichiarato, valore aggiunto per
  addetto, manifattura, presenze turistiche, altitudine, residenti in aree a pericolosità da frana e da alluvione,
  uso del suolo. Ogni lente dice anno, fonte e che cosa non misura: [`docs/LENTI.md`](docs/LENTI.md).
- **La vista città**, i **consiglieri** (Economia, Persone, Territorio, Energia) e l'**Explorer**, che mette in
  tabella e in grafico qualsiasi colonna per comuni, città e province.
- **Ricerca** per comune, città e provincia, anche con i nomi tedeschi e ladini; **link** che riaprono la stessa
  vista; **immagini da condividere**; funziona sul telefono.

## Avvio rapido

Serve [uv](https://docs.astral.sh/uv/), che procura da solo un Python adatto (3.11 o successivo). Nient'altro.

```bash
uv run --frozen python -m pipeline serve        # http://127.0.0.1:8765
```

I dati già costruiti (`web/data/`, circa 2,3 MB) sono nel repository: basta questo per vedere la mappa. `web/` è un
sito statico completo.

Per rifare i dati dalle fonti:

```bash
uv run --frozen python -m pipeline all          # scarica (con cache) → elabora → costruisce web/data → controlla
uv run --frozen python -m pipeline check        # il controllo di qualità: esce con 1 se c'è un FAIL
uv run --frozen python -m unittest discover -s tests
```

Il primo giro scarica i file delle fonti in `data/raw/`, che non è nel repository. Due avvertenze: l'API di ISTAT
blocca per uno o due giorni chi fa più di cinque richieste al minuto (la pipeline aspetta venti secondi tra una e
l'altra), e la costruzione del mondo impiega circa quattro minuti.

Per preparare il pacchetto da pubblicare:

```bash
uv run --frozen python -m pipeline package
```

## Come è fatto

```
pipeline/
  core/       download con registro di provenienza (fetch.py), proiezione (geo.py), griglia a esagoni, lettori di
              GeoTIFF e shapefile scritti a mano
  sources/    un modulo per fonte: scarica i file e li riduce a JSON ordinato in data/interim/
  build/      i costruttori: portano le fonti sugli esagoni e scrivono web/data/*.json
  check.py    confronta web/data con il contratto dei dati e stampa il rapporto di qualità
tests/        test con la sola libreria standard
web/
  js/         il motore della mappa, la grafica (render/art), i pannelli (ui), ricerca e condivisione (app),
              le estensioni (ext): vista città, consiglieri, livelli della mappa
  js/strings.js   tutti i testi dell'interfaccia, in un solo file
  data/       i JSON che il browser carica
docs/         il contratto dei dati, le fonti, le regole, il resoconto di ogni fase
```

Il percorso è sempre **fonte → file intermedio → costruttore → `web/data`**. Il costruttore `catalog` scrive
`sources.json` dal registro dei download: indirizzo, data, impronta sha256 e dimensione di ogni file. È la
bibliografia dell'Almanacco, e resta giusta da sola.

## Le regole del progetto

- Ogni numero mostrato risale a un file scaricato dalla pipeline, con indirizzo, data e impronta.
- Nessun valore inventato o stimato a occhio. Se un dato manca, il campo è vuoto e l'interfaccia lo dice.
- Una stima è ammessa solo come regola scritta, applicata a tutti e spiegata.
- I valori che la fonte oscura per riservatezza statistica restano vuoti.
- Solo statistiche aggregate: nessun dato su singole persone o singole imprese.

## Documenti

| File | Che cosa contiene |
| --- | --- |
| [`docs/STATO.md`](docs/STATO.md) | Il resoconto di ogni fase: cosa è fatto, cosa manca, le scelte |
| [`docs/FONTI.md`](docs/FONTI.md) | Ogni fonte: indirizzo, formato, anno, licenza, riserve |
| [`docs/VERIFICA.md`](docs/VERIFICA.md) | Venti numeri scelti a caso e confrontati con la fonte |
| [`docs/RESE.md`](docs/RESE.md), [`docs/DISTRETTI.md`](docs/DISTRETTI.md), [`docs/LENTI.md`](docs/LENTI.md) | Le regole, in parole semplici |
| [`docs/DATA_CONTRACTS.md`](docs/DATA_CONTRACTS.md) | La forma di ogni file di `web/data` (in inglese, come il codice) |
| [`SPEC.md`](SPEC.md) | Le specifiche del progetto |

## Licenze

Il codice è sotto licenza MIT ([`LICENSE`](LICENSE)); il nome di Andrej Karpathy e la sua nota di copyright restano.
La licenza MIT riguarda solo il codice: ogni fonte di dati conserva la propria licenza e la propria formula di
attribuzione, elencate nell'Almanacco e in `docs/FONTI.md`. I file derivati da OpenStreetMap restano sotto ODbL.

Il progetto non è legato ad alcun editore di videogiochi.
