# Piano di adattamento

Fase 0 di `SPEC.md`, 28 novembre 2026. Per ogni fonte e builder dell'originale dice cosa lo sostituisce o perché si
elimina. Gli indirizzi, i formati e gli esiti dei download di prova stanno in [`FONTI.md`](FONTI.md); le sigle F01–F23
sono quelle di SPEC §7.

## 1. Esito della ricognizione sull'originale

| Prova | Esito |
| --- | --- |
| Download di `usaciv-source.zip` | 8.008.568 byte, 189 file, sha256 `52b3b2c3…50306314`. Licenza MIT, © 2026 Andrej Karpathy |
| Primo commit | Sorgente intatto (`1a9fbdd`) |
| Test (`unittest discover -s tests`) | 176 test, tutti verdi, in circa 1 secondo |
| `pipeline check` sui dati inclusi | 51 PASS, 1 WARN, 0 FAIL. Il WARN è dell'originale: quattro città con una resa esattamente 0 |
| `pipeline serve` | La mappa si apre in un browser senza errori in console |
| `pipeline list` | 31 fonti, 14 builder |

Unica cosa da sapere: la versione di `uv` di questo ambiente riscrive `uv.lock` in un formato più vecchio. Si usa
`uv run --frozen` e il file resta com'è.

## 2. Differenze tra la struttura reale e SPEC §3

La struttura delle cartelle coincide con quella attesa. Le differenze che contano sono queste.

1. **Sola libreria standard, per scelta.** `pyproject.toml` dichiara `dependencies = []  # standard library only, on
   purpose`. L'originale non legge né shapefile né GeoTIFF: i confini arrivano in KML, il rilievo come CSV
   ricampionato dal server (ERDDAP), l'uso del suolo come testo ricampionato dal server (WCS). Le fonti di SPEC §7
   per confini, rilievo e uso del suolo sono invece shapefile e GeoTIFF. Vedi il punto 6 di questo documento.
2. **In `geo.py` non cambia solo la proiezione.** Oltre a sostituire Albers con UTM 32N servono un lettore di
   shapefile (`.shp` + `.dbf`) e la conversione da ETRS89-LAEA per la griglia di popolazione. Sono poche decine di
   righe ciascuno, sempre in libreria standard.
3. **I builder sono 14, non 7.** SPEC §3 elenca "mondo, città, economia, distretti, meraviglie, lenti, catalogo".
   Nel sorgente ci sono anche `citizens`, `counties`, `states`, `resources`, `infrastructure`, `trade`, `military`,
   `disasters`; "economia" non è un builder ma l'helper `yields.py` usato da `cities` e `states`. Il destino di
   ciascuno è al punto 4.
4. **`catalog` non è un comando.** È un builder: si lancia con `pipeline build catalog`. Esiste invece il comando
   `package`, che SPEC cita solo al §10.
5. **Non esiste un file unico di stringhe.** I testi dell'interfaccia sono sparsi in `web/index.html` e in una
   settantina di moduli JS. SPEC §5 chiede "un unico file di stringhe": è un intervento ampio sul front end, da fare
   in Fase 5, che allontana dal sorgente originale più di quanto SPEC §2 ("differenze minime") lasci intendere.
6. **Il contratto dei dati parla americano nei nomi dei campi.** `states`, `counties`, `fips`, `geoid`, `cbsa`,
   `abbr` compaiono in tutti i file e in tutto il front end. Proposta: i nomi dei campi restano (stato = provincia,
   contea = comune, CBSA = SLL), come ha fatto swissciv, e la corrispondenza si scrive in testa a
   `DATA_CONTRACTS.md`. Rinominare vorrebbe dire toccare quasi ogni modulo JS.
7. **Le regioni non hanno un livello nell'originale.** Sopra gli stati c'è solo la nazione. Le due regioni entrano
   come campo in più sulle province (`region`), deroga da scrivere nel contratto.
8. **La grafica delle città dipende da soglie di popolazione scritte nel JS** (150 mila, 400 mila, 1,5 milioni,
   5 milioni in `render/art/city.js`; altre in `render/banners.js`). Il fattore `pop_scale` di SPEC §5 è un campo
   nuovo in `nation.json` e una modifica in circa sei punti del front end, come in swissciv.
9. **Le tessere urbane nell'originale vengono dall'uso del suolo** (edificato ≥ 30% dell'esagono), non dai
   residenti. SPEC §5 regola 3 chiede i residenti per esagono: la regola cambia e si scrive nel contratto.
10. **Molte distanze sono costanti in km pensate per esagoni di 25 km**: margine di 200 km, passo di campionamento
    di 2 km per l'uso del suolo e di 4 km per le strade, semplificazione dei fiumi, dimensione delle etichette
    (14–110 km), cella di 100 km dell'indice spaziale. Vanno tutte espresse in funzione di `HEX_KM`.
11. **I pannelli mostrano campi che in Italia non hanno una fonte comunale aperta**: affitto mediano, valore delle
    case, incidenza dell'affitto. Restano `null` e l'interfaccia li nasconde, come in swissciv.
12. **L'Explorer è uno dei "consiglieri".** SPEC §6 dice di tenere l'Explorer e di disattivare i consiglieri se
    scritti per gli Stati Uniti: l'Explorer vive in `web/js/ext/advisors/views/explorer.js`, quindi l'impalcatura dei
    consiglieri resta comunque. Gli altri nove sono cruscotti generati dai dati, ma con colonne e testi americani.
13. **Natural Earth nell'originale è alla scala 1:50m** per paesi, laghi e fiumi, e 1:10m solo per strade e
    ferrovie. SPEC §4 chiede 1:10m per i fiumi: cambia la scala, non la fonte.
14. **L'immagine di anteprima è 1200×630**, SPEC §10 chiede 1200×627. Si rigenera in Fase 6.

Nessuna di queste differenze contraddice gli obiettivi di SPEC. Le uniche che chiedono una scelta a Filippo sono
la 1 (punto 6 qui sotto), la 5 e la 12: stanno in `STATO.md`.

## 3. Fonti dell'originale: cosa le sostituisce

| Fonte USA (`id`) | A cosa serviva | Destino | Sostituto |
| --- | --- | --- | --- |
| `census_boundaries` | Terra, confini di stati e contee | Sostituita | F01, confini ISTAT 2026 di comuni, province, regioni |
| `census_gazetteer` | Posizione delle città, superficie delle contee | Sostituita | F01 (superficie) e F21: il banner sta sulla cella da 1 km più popolata del comune centrale del SLL |
| `cbsa_delineation` | Composizione delle aree metropolitane | Sostituita | F03, composizione comune → SLL 2021 |
| `acs_1yr` | Rese, pannelli di città e stato, barra nazionale, cittadini | Sostituita in parte | Rese da F07 (o riserva, vedi `FONTI.md`); popolazione da F04; reddito da F10. Affitto, valore case, incidenza affitto: `null` |
| `acs_5yr` | Lenti per contea | Sostituita | F04, F05, F06, F09, F10, F11, F12 (le dieci lenti di SPEC §6) |
| `pep_population` | Crescita e serie della popolazione | Sostituita | F04, serie 2019–2025 riportata ai confini 2026 |
| `bea_gdp` | Oro (PIL) | Sostituita | F05, valore aggiunto delle imprese per comune |
| `bls_qcew` | Distretti e soprannomi | Sostituita | F06, addetti delle unità locali per settore, tutta Italia |
| `etopo` | Rilievo, profondità del mare | Sostituita | F22, Copernicus DEM GLO-90 |
| `nlcd` | Uso del suolo | Sostituita | F02, ESA WorldCover 2021 |
| `natural_earth` | Paesi vicini, laghi, fiumi | Resta, a scala 1:10m | F23 |
| `natural_earth_roads` | Strade e ferrovie | Sostituita | F17, OpenStreetMap; Natural Earth resta come riserva |
| `eia_860m` | Centrali elettriche | Sostituita | F16 |
| `eia_coal`, `msha_mines`, `eia_shale_plays` | Miniere, giacimenti | Eliminate | Nessun equivalente rilevante nel territorio. Vigneti e meleti (F19) entrano come risorse agricole nella 1.1 |
| `usace_ports` | Porti | Sostituita | F18, Eurostat |
| `faa_airports` | Aeroporti | Sostituita | F18, Eurostat |
| `faf5` | Rotte commerciali | Rimandata alla 1.1 | F08, flussi pendolari tra SLL |
| `ipeds`, `herd` | Università, spesa in ricerca | Sostituite | F15, iscritti per ateneo. Non c'è l'equivalente della spesa in ricerca: le università si ordinano per iscritti, come dice SPEC §6 |
| `nps_boundaries`, `nps_visits` | Parchi nazionali, visitatori | Sostituite | F14 (poligoni e superficie). I visitatori non hanno una fonte: i parchi si ordinano per superficie |
| `nhl_landmarks` | Monumenti scelti a mano | Sostituita | F13, Wikidata: siti UNESCO e beni culturali ordinati per versioni linguistiche di Wikipedia. Nessuna scelta a mano |
| `mirta`, `dmdc_personnel`, `oldcc_spending` | Basi, personale e spesa militare | Eliminate | Fuori ambito (SPEC §2) |
| `usrc_2020` | Lenti sulla religione | Eliminata | Fuori ambito (SPEC §2) |
| `cdc_places` | Lente sul benessere | Eliminata | Nessun equivalente comunale |
| `fema_declarations`, `noaa_billions` | Lente e cruscotto dei disastri | Eliminate | La lente sui rischi naturali viene da F12 (ISPRA) |

I moduli di servizio `_resource_util.py` (lettura di xlsx con la libreria standard, download con controllo del
contenuto) restano e si riusano.

Fonti nuove che non sostituiscono nulla dell'originale: F09 (turismo), F10 (redditi), F11 (altimetria), F12 (rischi),
F19 e F20 (versione 1.1), F21 (griglia di popolazione).

## 4. Builder dell'originale: cosa diventano

| Builder | File prodotto | Destino | Note |
| --- | --- | --- | --- |
| `world` | `world.json`, `_world` | Riscritto, stessa forma | Proiezione UTM 32N, `HEX_KM`, confini F01, rilievo F22, uso del suolo F02, fiumi e vicini F23. Le soglie di rilievo dell'originale (deviazione standard 85 m e 260 m, media 2.300 m e 2.700 m) sono tarate su esagoni di 25 km: si rivedono sulle prove di plausibilità di SPEC §4 e si scrivono nella tabella `tables.relief` |
| `cities` + `yields.py` + `growth.py` | `cities.json`, `nation.json` | Riscritto, stessa forma | Città = SLL. Aggiunge `pop_scale` in `nation.json` e l'elenco dei comuni membri |
| `states` | `states.json` | Riscritto, stessa forma | Stati = 9 province, con il campo `region` in più |
| `counties` | `counties.json` | Riscritto, stessa forma | Contee = comuni. È la tabella dell'Explorer |
| `lenses` | `lenses.json` | Riscritto, stessa forma | Le dieci lenti di SPEC §6 |
| `districts` | `districts.json` | Riscritto, stessa forma | Quozienti di localizzazione su F06. Soglie dell'originale: quoziente ≥ 1,25 con almeno 1.000 addetti o l'1% del totale; specialità con quoziente ≥ 3. Si copiano, come dice SPEC §6. Catalogo dei distretti rifatto su ATECO, con il distretto turistico in più |
| `wonders` | `wonders.json` | Riscritto, stessa forma | Quattro regole di SPEC §6; nessuna voce `curated` |
| `infrastructure` | `infrastructure.json` | Riscritto, stessa forma | Autostrade e ferrovie da F17, porti e aeroporti da F18 |
| `resources` | `resources.json` | Riscritto, ridotto | Solo centrali ≥ 10 MW (F16). Via miniere e giacimenti |
| `citizens` | `citizens.json` | Da decidere | Alimenta le file di figurine della vista città: occupazione, età, spostamenti, istruzione, origine. SPEC non lo cita e nessuna fonte di §7 lo copre, tranne l'età (F04). Proposta: nella versione 1 solo la riga dell'età; le altre righe `null` (il contratto lo ammette) e nascoste |
| `trade` | `trade.json` | Rimandato alla 1.1 | File opzionale: il sito funziona senza |
| `military` | `military.json` | Eliminato | File opzionale. Si toglie anche l'estensione nel front end (Fase 5) |
| `disasters` | `disasters.json` | Eliminato | File opzionale. La lente sui rischi vive in `lenses.json` |
| `catalog` | `sources.json` | Resta invariato | Si alimenta da solo dai manifest; va solo verificato che la formula di attribuzione di ogni licenza compaia |
| `check.py` | — | Adattato insieme al contratto | Stessi controlli, con i conteggi attesi del Nord-Est e le prove di plausibilità di SPEC §4 e §6 |

## 5. Front end: cosa si tocca

Nella Fase 0 `web/` non si modifica. Dalla Fase 1 in poi, in ordine:

| Fase | Intervento |
| --- | --- |
| 1 | Limiti di zoom, nebbia ai bordi, passo delle etichette e minimappa proporzionali a `grid.radius` invece che a 25 km |
| 2 | `pop_scale` nelle soglie della grafica delle città e dei banner; pannello della città con i comuni membri del SLL |
| 3 | Icone dei distretti e dei soprannomi nuovi (turistico e i settori del Nord-Est); nessuna icona nuova per le basi militari |
| 4 | Lenti: solo dati; legenda e Almanacco leggono già fonte, anno e avvertenza dal file |
| 5 | Stringhe in italiano in un file unico, euro e numeri in formato italiano (`format.js` oggi usa `$` e `en-US`), nomi bilingui e ricerca per nome tedesco e ladino, crediti, invito al contatto, rimozione dei consiglieri americani e dell'estensione militare |
| 6 | Indirizzo del sito, immagine di anteprima, storyboard del trailer |

## 6. Dipendenze

Proposta: **nessuna dipendenza nuova**, come l'originale. Le tre letture che la libreria standard non offre già si
scrivono a mano in `pipeline/core/`, con i loro test:

| Formato | Serve per | Come |
| --- | --- | --- |
| Shapefile (`.shp` + `.dbf`) | F01 | Lettore di poligoni con `struct`: il formato è pubblico e semplice |
| GeoTIFF | F02, F22 | Vedi `FONTI.md`: dipende da compressione e struttura interna dei file, verificate nel download di prova |
| ETRS89-LAEA → geografiche | F21 | Formule di Snyder, come già fa `geo.py` per Albers |

Se il lettore GeoTIFF si rivelasse troppo fragile, l'alternativa è una dipendenza usata **solo dalla pipeline**
(`rasterio` oppure `tifffile` + `numpy`): il sito pubblicato non cambia, ma si rinuncia a "sola libreria standard".
È una delle decisioni in `STATO.md`.

## 7. Rese: corrispondenza provvisoria dei settori

L'originale raggruppa così i settori (in `pipeline/build/yields.py`), contando gli occupati dove vivono:

| Resa | Settori NAICS nell'originale | Sezioni ATECO 2007 corrispondenti |
| --- | --- | --- |
| Cibo | Agricoltura, silvicoltura, pesca e caccia | A |
| Produzione | Manifattura, costruzioni, estrazione | C, F, B |
| Scienza | Attività professionali, scientifiche e tecniche; informazione | M, J |
| Cultura | Arte, spettacolo e tempo libero | R |
| Oro | PIL, tutti i settori | Valore aggiunto delle imprese di industria e servizi (F05) |

La tabella definitiva va in `docs/RESE.md` in Fase 2, dopo aver visto quante classi di settore la fonte pubblica
davvero per comune (vedi F07 in `FONTI.md`).
