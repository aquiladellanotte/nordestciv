# Materiali di lancio

Cartella dei materiali per il lancio di «Nord-Est» (`https://nordest.virtualux.it/`), SPEC §10. Tutto è prodotto
dal sito stesso, con i suoi dati (`web/data/`) e il suo disegno: nessun numero è scritto a mano.

## Che cosa c'è

| File | Che cos'è | Formato |
| --- | --- | --- |
| `trailer.mp4` | Trailer di 37,4 secondi per il post di lancio | 1920×1080, 30 fotogrammi/s, H.264 High, audio AAC stereo 48 kHz; circa 23 MB |
| `province/<sigla>.png` | Nove immagini, una per provincia: BZ, TN, VR, VI, BL, TV, VE, PD, RO | 1600×900 PNG |
| `citta/<n>-<nome>.png` | Dieci schede delle città più popolose (sistemi locali del lavoro), da 01-padova a 10-conegliano | 1600×900 PNG |
| `anteprima-1200x627.png` | Copia dell'immagine di anteprima del link (`web/og-image.png`) | 1200×627 PNG |
| `INSIGHT.md`, `SCHEDA.md` | Fatti per i post e scheda del progetto (scritti a parte) | testo |

## Come sono stati fatti

Serve il server locale: `uv run --frozen python -m pipeline serve --port 8767`.

**Trailer.** Si apre `http://127.0.0.1:8767/dev/trailer.html`, si preme *Render* e, alla fine (alcuni minuti),
*Download MP4*. La storia, le scene e i testi sono in `web/dev/trailer/storyboard.js`; nome, sottotitolo, indirizzo e
crediti vengono da `web/js/strings.js` (`site`). La musica è sintetizzata dal codice (`web/dev/trailer/score.js`).

- Su Chrome per Mac o Windows il file scaricato ha già l'audio: è il trailer finito.
- Chromium su Linux (come la macchina dove è stato prodotto questo file) non ha un codificatore AAC: il generatore fa
  il video muto e lo dice nella riga di stato; *Download score (WAV)* salva la musica. Il `trailer.mp4` di questa
  cartella è il video del generatore, copiato senza ricodifica, con la musica del generatore unita da ffmpeg:
  `ffmpeg -i trailer_video.mp4 -i trailer_audio.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart trailer.mp4`.

**Immagini delle province e delle città.** È il pulsante «Condividi» → «Scarica l'immagine» dell'app.

- Province: si apre la provincia (`#state=VE`), la si ingrandisce finché riempie la mappa e si scarica l'immagine.
- Città: si apre la Vista città (`#city=0528&view=city` per Padova) e si scarica l'immagine. L'elenco e l'ordine
  sono i primi dieci di `web/data/cities.json`, che elenca le città per residenti.

**Anteprima del link.** Si apre `http://127.0.0.1:8767/dev/og.html`, si preme *Download PNG* e si salva come
`web/og-image.png`. La pagina mostra anche la stessa immagine a 600 px, la misura di un post LinkedIn.

**Tutto in una volta.** `node web/dev/lancio.cjs tutto` (oppure `trailer`, `immagini`, `anteprima`) fa gli stessi
clic in un Chromium senza finestra e scrive i file qui e in `web/og-image.png`. Serve Node con Playwright e, per
l'audio del trailer su Linux, ffmpeg; nessuna di queste è una dipendenza del sito.

## Che cosa dice il trailer, e da dove vengono i numeri

Ogni numero è letto dai file di `web/data/` nel momento in cui si genera il trailer; se i dati cambiano, cambia anche
il trailer. Valori al 29 novembre 2026:

| Tempo | Scena | Numeri e testi | Da dove |
| --- | --- | --- | --- |
| 0–3 s | Titolo sulla mappa intera | «Nord-Est», «Mappa strategica di Veneto e Trentino-Alto Adige» | `strings.js` `site` |
| 3–8 s | Dalle Dolomiti al Garda | 5.323 esagoni di 1,5 km di raggio; Copernicus DEM 2021, ESA WorldCover 2021 | esagoni con una provincia in `world.json` (`owner`), raggio `grid.radius`; titoli in `sources.json` |
| 8–13 s | Città della pianura, Verona → Venezia | 52 città; Padova 636.092, Venezia 611.627, Verona 604.988 residenti (1° gennaio 2025) | `cities.json` (numero di voci, `population`), anno `nation.json` `year` |
| 13–19 s | Tre lenti sulla mappa intera | 13 lenti; reddito medio dichiarato (IRPEF 2024, legenda da 19 a 33 mila €), presenze turistiche per abitante (2025, da 0,3 a 400), popolazione in aree a pericolosità da alluvione (IdroGEO, dati 2020, da 0% a 74%) | `lenses.json` (`name`, `unit`, `domain`, `year`, `source`) e `sources.json` |
| 19–25 s | Venezia e la laguna, i livelli della mappa | 2 porti · 4 aeroporti (Eurostat 2025); 40 meraviglie, di cui 9 siti UNESCO; «Venezia e la sua laguna», patrimonio UNESCO dal 1987 | `infrastructure.json` (`ports`, `airports`, `vintage`); `wonders.json` (`wonders`, regola `unesco`, `metrics.year` da Wikidata) |
| 25–31 s | Vista città di Arzignano | «Città della concia»; 207.901 residenti; 5,9 mld € di valore aggiunto (2023); 87.019 addetti (ASIA 2024); anziani 23,3% contro 24,5% del Nord-Est; zona industriale 2,7× e concia del cuoio 29,8× la quota italiana di addetti | `cities.json` (`population`, `gdp`); `districts.json` (`cities.0506`: `emp`, `badge`, `districts`); `citizens.json` (`age.shares.elder`) |
| 31–34 s | Belluno | «Città dell'occhiale»; 48,3× la quota italiana di addetti nella fabbricazione di strumenti e forniture mediche e dentistiche | `districts.json` (`cities.0512`: `badge.label`, `districts[0].sub_lq`, gruppo Ateco 325) |
| 34–37 s | Cartello finale | 26 fonti pubbliche; `nordest.virtualux.it`; «Realizzato da Virtualux. Basato su usaciv di Andrej Karpathy (licenza MIT).» | `sources.json` (numero di voci); `strings.js` `site` |

## Da controllare prima di pubblicare

- **Testi del trailer.** Le frasi sono in `storyboard.js`: «Dalle Alpi alla pianura», «disegnati dai dati», «Colorano
  la mappa per reddito, turismo, rischi naturali…», «ogni numero risale alla sua fonte».
- **«26 fonti pubbliche».** Conta tutte le voci dell'Almanacco, compresa la lista UNESCO usata solo come riscontro e
  la classificazione Ateco. Se si preferisce contare solo le fonti dei dati mostrati, va cambiato il testo.
- **Belluno, «Città dell'occhiale».** Il soprannome viene dalla tabella di `docs/DISTRETTI.md`; il numero (48,3×) è
  quello del gruppo Ateco 325, «strumenti e forniture mediche e dentistiche», che comprende gli occhiali ma non solo.
  Il trailer scrive il nome del gruppo per esteso sotto il numero.
- **Anno UNESCO di Venezia (1987).** Viene da Wikidata (`metrics.year`), come nella mappa.
- **Reddito, turismo, alluvioni.** Le etichette «≤» e «≥» della legenda sono gli estremi della scala colori della
  lente, non il minimo e il massimo dei comuni.
- **Musica.** È composta e sintetizzata nel codice dell'originale (`score.js`, nessun campione, nessun brano di terzi):
  un tema orchestrale generico in re maggiore, scritto per il trailer di usaciv e qui riadattato ai tempi delle nuove
  scene. Decidere se tenerla o sostituirla con una musica con licenza.
- **Immagini.** Le schede di Treviso, Vicenza, Trento, Bassano del Grappa e Conegliano mostrano sulla mappa le etichette dei
  residenti per esagono della Vista città; in quella di Padova una targhetta di distretto spunta da dietro lo
  stendardo. Sono difetti dell'app, segnalati: rigenerare le immagini quando saranno corretti.
- **Peso.** Il trailer è sotto i 25 MB; se si preferisce, lo si tiene fuori da git e lo si carica solo sui social.
