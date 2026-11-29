# Scheda del progetto: i numeri, misurati

Come è stata fatta la mappa «Nord-Est» (`https://nordest.virtualux.it/`), in numeri. Ogni numero dice da dove viene:
un file di `web/data/`, un comando o la storia di git. Misure prese il 29 novembre 2026 sul commit `4764e01` del
ramo `fase-6`. I file che altre sessioni stavano cambiando in quel momento (trailer, pacchetto, pagina di aiuto) non
sono committati e non sono contati.

## Le fonti

| Che cosa | Numero | Come si misura |
| --- | --- | --- |
| Fonti nell'Almanacco | 26 | voci di `web/data/sources.json` |
| …di cui usate solo come riscontro e non ripubblicate | 1 (elenco UNESCO) | voce `unesco_whc` |
| Enti | Istat 10 fonti; Wikidata 4; ESA 2; OpenStreetMap 2; MEF, MUR, ISPRA, Eurostat, Commissione europea (JRC), Ministero dell'Ambiente, Natural Earth, UNESCO 1 ciascuno | campo `publisher` |
| File scaricati | 76 | somma delle liste `files` |
| Peso dei file scaricati | 703.987.766 byte (704,0 MB) | somma dei campi `bytes`; il file più grande è l'uso del suolo ESA WorldCover, 329,2 MB in 4 tessere |
| Periodo dei download | dal 28 novembre 2026, 11:51 UTC, al 29 novembre, 18:39 UTC | campi `retrieved` |
| Cartella `data/raw/` sul disco | 105 file, 711.346.959 byte | `find data/raw -type f \| wc -l`, `du -sb data/raw` (comprende file di servizio oltre ai 76 del catalogo) |

Licenze delle 26 fonti (campo `license`):

| Licenza | Fonti |
| --- | --- |
| CC BY 4.0 | 14 |
| CC0 1.0 (Wikidata) | 4 |
| ODbL 1.0 (OpenStreetMap) | 2 |
| CC BY 3.0 IT (MEF) | 1 |
| IODL 2.0 (MUR) | 1 |
| Licenza Copernicus gratuita (rilievo) | 1 |
| Riuso libero citando la fonte (Eurostat) | 1 |
| Pubblico dominio (Natural Earth) | 1 |
| Nessuna licenza aperta (UNESCO: solo riscontro, nulla ripubblicato) | 1 |

## La mappa

| Che cosa | Numero | Dove |
| --- | --- | --- |
| Raggio dell'esagono | 1,5 km | `world.json` → `grid.radius` |
| Esagoni della griglia | 12.160 (95 colonne × 128 righe) | `world.json` → `grid` |
| …terra delle due regioni | 5.323 | `world.json` → `owner` ≥ 0 |
| …acqua | 1.512: 1.028 mare aperto, 421 costa e laguna, 63 lago | `owner` = −1; classi in `water` |
| …terra fuori regione, sotto la nebbia | 5.325 | `owner` = −2 |
| Esagoni abitati | 4.192, con 5.876.746 residenti (censimento 2021) | `world.json` → `pop` > 0 |
| Regioni, province, comuni | 2, 9, 842 | `world.json` → `states`, `counties` |
| Città (sistemi locali del lavoro) | 52 | `cities.json` |
| Residenti al 1° gennaio 2025 | 5.939.724 | `nation.json` → `nation.population` |
| Lenti | 13 voci: 10 calcolate per comune e 3 di uso del suolo, in 4 gruppi | `lenses.json` → `lenses` |
| Distretti delle città | 71, in 51 città su 52 | `districts.json` → `cities[*].districts` |
| Distretti dei comuni | 1.163, in 782 comuni | `districts.json` → `counties[*].districts` |
| Meraviglie | 40: 9 siti UNESCO, 10 parchi, 6 università, 15 beni culturali | `wonders.json` → `wonders`, campo `rule` |
| Centrali | 43, 5.525,6 MW in tutto (solo impianti da 10 MW con potenza indicata in OpenStreetMap: 76 su 534) | `resources.json` → `items`, `coverage` |
| Autostrade | 386 collegamenti tra esagoni vicini | `infrastructure.json` → `roads` |
| Ferrovie principali | 294 collegamenti | `infrastructure.json` → `rail` |
| Aeroporti, porti | 4, 2 | `infrastructure.json` → `airports`, `ports` |
| Fiumi | 28 (in 35 tratti) | `pipeline check`; `world.json` → `rivers` |

I dati definiscono le autostrade e le ferrovie come collegamenti tra i centri di due esagoni vicini, non come
chilometri di strada. Se serve una lunghezza: ogni collegamento è lungo 2,6 km (√3 × 1,5 km), quindi 386 collegamenti
fanno 1.002,9 km di percorso tra centri di esagoni e 294 ne fanno 763,8. È una misura della mappa, non della rete.

## Il peso del sito

| Che cosa | Byte | File | Come si misura |
| --- | --- | --- | --- |
| Dati pubblicati (`web/data/`) | 2.262.086 (2,26 MB) | 13 | `git ls-tree -r -l HEAD web/data` |
| Sito pubblicato (`web/` senza `web/dev/`) | 4.591.298 (4,59 MB) | 89 | `git ls-tree -r -l HEAD web`, meno `web/dev/` |
| …di cui l'immagine di anteprima | 1.026.527 | 1 | `web/og-image.png` |

Dai 704 MB scaricati ai 2,26 MB pubblicati: i dati del sito sono circa 1/311 di quelli grezzi.

## Il codice

Regola di conteggio: righe non vuote dei file nel repository (`git show <commit>:<file>`), escluse le righe fatte
solo di spazi. Sono esclusi i dati (`web/data/`, JSON), le immagini, `uv.lock`, `pyproject.toml`, `NOTICE` e `LICENSE`.
«Originale» è il primo commit, `1a9fbdd`: il sorgente di usaciv, non modificato. «Righe ereditate» sono le righe di
oggi che `git blame -w` attribuisce ancora a quel commit.

| Area | Originale: righe (file) | Oggi: righe (file) | Righe ereditate oggi |
| --- | --- | --- | --- |
| Pipeline Python (`pipeline/`) | 9.855 (58) | 10.435 (55) | 2.156 (20,7%) |
| Test Python (`tests/`) | 2.213 (17) | 4.125 (24) | 917 (22,2%) |
| JavaScript del sito (`web/js/`) | 23.438 (72) | 23.530 (70) | 20.055 (85,2%) |
| CSS | 1.305 (3) | 1.342 (3) | 1.254 (93,4%) |
| HTML | 79 (1) | 85 (1) | 39 (45,9%) |
| Pagine di sviluppo (`web/dev/`) | 3.470 (10) | 3.470 (10) | 3.470 (100%) |
| Documenti (`.md`) | 940 (2) | 3.544 (10) | 391 (11,0%) |
| **Totale** | **41.300** | **46.531** | **28.282 (60,8%)** |

In parole semplici: la pipeline dei dati è stata quasi tutta riscritta (resta un quinto delle righe americane), mentre
il motore della mappa e la grafica sono in gran parte quelli dell'originale (85% delle righe JavaScript, 93% del CSS).
Le pagine di sviluppo, al commit misurato, non erano ancora state toccate. Dentro il JavaScript, il file unico dei testi
in italiano (`web/js/strings.js`) è nuovo e conta 1.220 righe.

Differenze con l'originale (`git diff 1a9fbdd 4764e01`):

| Misura | Valore | Comando |
| --- | --- | --- |
| File nel repository | da 189 a 214 | `git ls-tree -r --name-only <commit> \| wc -l` |
| File cambiati | 226: 75 aggiunti, 50 eliminati, 101 modificati | `git diff --name-status -M 1a9fbdd HEAD` |
| Righe aggiunte e tolte, tutti i file | +19.268, −12.919 | `git diff --shortstat 1a9fbdd HEAD` |
| …pipeline Python | +8.254, −7.451 | `git diff --numstat -M`, per cartella |
| …test Python | +3.603, −1.315 | idem |
| …JavaScript del sito | +3.529, −3.471 | idem |
| …CSS e HTML | +134, −91 | idem |
| …documenti | +3.711, −576 | idem |

## Test e controlli

| Che cosa | Esito | Comando |
| --- | --- | --- |
| Test automatici | 324, tutti superati, in 4,3 secondi | `uv run --frozen python -m unittest discover -s tests` |
| Controlli sui dati pubblicati | 96 superati, 0 avvisi, 0 falliti | `uv run --frozen python -m pipeline check` |

I test erano 176 nell'originale americano (resoconto della Fase 0 in `docs/STATO.md`).

## Il tempo

Le ore di lavoro **non sono registrate da nessuna parte nel repository**: la storia di git dice quando è stato salvato
il lavoro, non quanto è durato, e gli intervalli tra un commit e l'altro comprendono le notti e le attese delle
decisioni del committente. Quello che si misura davvero (`git log --format='%h %aI %s'`, orari UTC):

| Misura | Valore |
| --- | --- |
| Primo commit (import del sorgente originale) | 28 novembre 2026, 08:57:22 |
| Ultimo commit al momento della misura | 29 novembre 2026, 22:37:31 |
| Durata di calendario tra i due | 37 ore e 40 minuti, su 2 giorni |
| Commit | 65: 18 il 28 novembre, 47 il 29 |

| Fase | Commit | Primo e ultimo commit della fase |
| --- | --- | --- |
| Import del sorgente originale | 1 | 28/11, 08:57 |
| 0, ricognizione | 3 | 28/11, 09:01 – 09:34 |
| 1, mondo | 3 | 28/11, 12:21 (tre commit alla chiusura) |
| 2, città ed economia, con le correzioni del mattino dopo | 16 | 28/11, 13:00 – 29/11, 08:40 |
| 3, distretti, meraviglie, infrastrutture | 15 | 29/11, 13:00 – 13:57 |
| 4, lenti, Explorer, Almanacco | 16 | 29/11, 14:02 – 18:33 |
| 5, lingua e marchio | 9 | 29/11, 18:50 – 19:35 |
| 6, pubblicazione (in corso) | 2 | 29/11, 22:33 – 22:37 |

La divisione per fase è letta dai messaggi dei commit e dai resoconti di `docs/STATO.md`.

**Ore di lavoro: ______ (da compilare a cura di Filippo, dai propri registri d'uso). Non stimate qui.**

## Il metodo, in tre righe

1. Il lavoro è diviso in fasi (ricognizione, mondo, città ed economia, distretti e meraviglie, lenti, lingua,
   pubblicazione); ognuna si chiude con criteri scritti in anticipo, un resoconto in `docs/STATO.md` e un commit.
2. Una sessione principale pianifica, scrive gli incarichi e verifica i risultati (test, numeri, differenze); il codice
   lo scrivono sottoagenti.
3. Ogni numero viene da un file scaricato dalla pipeline con indirizzo, data e impronta; dove la fonte non dà il dato
   il campo resta vuoto, e dopo ogni fase il committente decide i punti aperti prima di andare avanti.
