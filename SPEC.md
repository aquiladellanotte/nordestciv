# nordestciv — Specifica per Claude Code

Nov 28, 2026 · @Filippo Campedelli

## 1. Obiettivo

Costruiamo una mappa strategica a esagoni del Nord-Est (Veneto + Trentino-Alto Adige), fatta solo di dati pubblici, come fork di [usaciv](https://karpathy.ai/usaciv/) di Andrej Karpathy.

Il prodotto è un sito statico, in italiano, dove chiunque cerca il proprio comune e lo confronta con i vicini: popolazione, economia, specializzazioni, turismo, rischi naturali.

Serve a Virtualux per tre risultati, in ordine di importanza:

1. **Dimostrazione di competenza.** Decine di fonti pubbliche sparse diventano un prodotto consultabile in pochi giorni di lavoro agentico. È lo stesso lavoro che Virtualux propone sui dati sparsi di un'azienda.
2. **Visibilità locale.** Post LinkedIn, trailer e immagini condivisibili per comune e per città, pensati per imprenditori, albergatori e stampa del territorio.
3. **Contatti.** Ogni pagina porta il credito Virtualux e un invito a parlare del proprio caso.

Non è un gioco: è un atlante da esplorare. Niente turni, combattimenti o simulazioni.

## 2. Decisioni fissate

| Tema | Decisione | Motivo |
| --- | --- | --- |
| Territorio | Regioni Veneto (codice ISTAT 05) e Trentino-Alto Adige/Südtirol (04): 9 province, circa 840 comuni, circa 31.950 km² | Le mappe nazionali esistono già; quella regionale no, per quanto risulta al 28 novembre 2026 |
| Griglia | Esagoni di raggio 1,5 km (circa 5,85 km² l'uno), circa 5.500 esagoni di terra | Stesso ordine di grandezza dell'originale (circa 5.000 esagoni di terra), ma con le valli riconoscibili |
| Dimensione parametrica | Il raggio è una sola costante di configurazione (`HEX_KM`) | Per provare 1 km o 2 km senza riscrivere nulla |
| Lingua | Interfaccia in italiano; nomi dei comuni altoatesini nella forma bilingue ISTAT, con il nome tedesco cercabile | Pubblico italiano, rispetto del bilinguismo |
| Codice | Commenti e nomi nel codice restano in inglese | Differenze minime rispetto al sorgente originale |
| Nome di lavoro | `nordestciv` | Provvisorio: il nome pubblico è tra le decisioni aperte |
| Natura | Sito statico, senza backend né login | Come l'originale; si pubblica su qualsiasi hosting statico |

**Fuori ambito nella versione 1:**

- Meccaniche di gioco, simulazioni e previsioni.
- Dati militari (basi, personale, spesa): nell'originale ci sono, qui non hanno una fonte aperta equivalente.
- Lenti su voto e religione: il sito è uno strumento aziendale e resta neutro.
- Friuli Venezia Giulia e resto d'Italia: l'architettura deve permettere di aggiungerli dopo, ma non si costruiscono ora.
- Dati in tempo reale.

## 3. Punto di partenza: fork di usaciv

Non si riscrive nulla da zero: si parte dal sorgente originale, si tengono motore e grafica, si sostituisce la pipeline dei dati. È la strada già seguita da [swissciv](https://github.com/rotwurstesser/swissciv) per la Svizzera.

**Come ottenere il sorgente.** Su [karpathy.ai/usaciv](https://karpathy.ai/usaciv/) il pannello di aiuto (tasto `?`) ha il link `usaciv-source.zip`, con licenza MIT. Si scarica, si scompatta e si inizializza un repository git nuovo con quel contenuto come primo commit.

**Struttura attesa.** Ricavata dai README di due fork ([poro/usaciv](https://github.com/poro/usaciv) e swissciv), non dallo zip originale: la Fase 0 la conferma leggendo `README.md` e `docs/DATA_CONTRACTS.md` veri.

```
pipeline/
  core/      fetch.py (download con cache e manifest di provenienza), classe base Source,
             geo.py (proiezione), hexgrid.py (griglia), store.py (scrittura JSON atomica)
  sources/   un modulo per fonte: fetch() -> file grezzi, process() -> data/interim/<id>.json
  build/     builder che portano le fonti sulla griglia -> web/data/*.json
  check.py   valida web/data contro docs/DATA_CONTRACTS.md
tests/       unittest, solo libreria standard
web/
  js/        main.js, camera, griglia (specchio di pipeline/core/hexgrid.py)
    render/  livelli della mappa, banner, arte delle tessere
    ui/      pannelli, lenti, Almanacco, minimappa
    app/     API dell'app, ricerca, condivisione, stato nell'URL
    ext/     estensioni: vista città, consiglieri, livelli
  data/      JSON generati, caricati dal browser
  dev/       galleria dell'arte e generatore del trailer
docs/        DATA_CONTRACTS.md
```

**Comandi.** Python 3.11+ gestito da `uv`; il front end è fatto di moduli ES e Canvas 2D, senza framework, npm o build.

| Comando | Cosa fa |
| --- | --- |
| `uv run python -m pipeline serve` | Serve `web/` su http://127.0.0.1:8765 |
| `uv run python -m pipeline list` | Elenca fonti e builder in ordine di costruzione |
| `uv run python -m pipeline fetch` / `process` / `build` | Le tre tappe: grezzo, intermedio, dati per il browser |
| `uv run python -m pipeline all --offline` | Tutto, usando solo la cache |
| `uv run python -m pipeline check` | Valida i dati; esce con 1 se c'è un FAIL |
| `uv run python -m pipeline catalog` | Scrive `sources.json`, la bibliografia dell'Almanacco |
| `uv run python -m unittest discover -s tests` | Test |

**Cosa resta, cosa cambia.**

| Parte | Destino |
| --- | --- |
| `pipeline/core/` (fetch, Source, store, hexgrid) | Resta. In `geo.py` cambia solo la proiezione |
| `pipeline/sources/` | Sostituita: un modulo nuovo per ogni fonte della sezione 7. I moduli statunitensi si eliminano, tranne Natural Earth se utile |
| `pipeline/build/` | Stessi builder (mondo, città, economia, distretti, meraviglie, lenti, catalogo), riscritti sui dati italiani mantenendo la forma dei file prodotti |
| `docs/DATA_CONTRACTS.md` e `check.py` | Restano la legge: i file in `web/data` mantengono la stessa forma. Ogni deroga si scrive nel contratto e nel controllo |
| `web/` motore e arte | Restano. Si adattano scala, testi, valuta e crediti (sezione 5 e Fase 5) |
| Licenza | `LICENSE` MIT e attribuzione a Karpathy restano; si aggiunge un file `NOTICE` che dichiara il fork |

## 4. Geografia e griglia

La mappa copre il rettangolo che contiene le due regioni più un margine; tutto ciò che sta fuori dai confini regionali è terra "nella nebbia", disegnata ma senza dati.

| Elemento | Scelta | Note |
| --- | --- | --- |
| Proiezione | UTM fuso 32N (EPSG:32632 / 25832), coordinate di mappa in km | È la proiezione dei file ISTAT. L'errore d'area stimato è sotto lo 0,2% anche all'estremo est del Veneto, quindi non serve una proiezione equivalente |
| Esagoni | Raggio 1,5 km, larghezza lato-lato 2,6 km, area 5,85 km² | Nell'originale il raggio è 25 km e l'area circa 1.600 km². Orientamento e indicizzazione restano quelli di `hexgrid.py` |
| Estensione | Circa 10,3°–13,2° E e 44,7°–47,2° N, con 15 km di margine | Da ricalcolare sul riquadro reale dei confini ISTAT |
| Terra e acqua | Confini ISTAT per la terra; Adriatico, laguna di Venezia e lago di Garda come acqua | Il Garda è condiviso con la Lombardia: la sponda lombarda è nebbia, il lago è acqua |
| Rilievo | Copernicus DEM GLO-90 (90 m), media e dislivello per esagono | Copre anche Austria, Svizzera e Lombardia, così il bordo non è piatto. TINITALY a 10 m è l'alternativa per il solo lato italiano |
| Uso del suolo | ESA WorldCover 2021 (10 m), classe prevalente per esagono | Classi: bosco, prato, coltivato, edificato, roccia nuda, neve e ghiaccio, acqua, zone umide. Si rimappano sulle tessere esistenti dell'originale |
| Fiumi | Adige, Po, Piave, Brenta, Isarco, Tagliamento al confine | Natural Earth 1:10m se basta; altrimenti OpenStreetMap, solo aste principali |
| Vicini | Lombardia, Emilia-Romagna, Friuli Venezia Giulia, Austria, Svizzera | Solo etichetta e terreno |

**Prove di plausibilità del mondo** (diventano test automatici):

- Gli esagoni di terra dentro i confini sono tra 5.000 e 6.000.
- La somma delle aree degli esagoni assegnati a ogni provincia differisce meno del 2% dalla superficie ISTAT.
- Gli esagoni più alti cadono nei gruppi Ortles-Cevedale e Marmolada; quelli sotto i 5 m nel Polesine e lungo la laguna.
- Ghiaccio presente solo sopra i 2.500 m circa.
- Il centro di Venezia è terra circondata da acqua; Sirmione e la sponda bresciana non hanno dati.

## 5. Unità di gioco

I tre livelli dell'originale (aree metropolitane, stati, contee) diventano sistemi locali del lavoro, province e comuni.

| Originale USA | Nord-Est | Fonte | Ruolo nella mappa |
| --- | --- | --- | --- |
| Area metropolitana (CBSA) | Sistema locale del lavoro 2021 (SLL) | ISTAT, composizione su Situas | È la "città": banner, rese, distretti, vista città |
| Città principale | Comune che dà il nome al SLL | ISTAT | Posizione del banner e nome mostrato |
| Stato | Provincia (9), raggruppate in 2 regioni | ISTAT | Confini marcati, pannello di sintesi, classifiche |
| Contea | Comune (circa 840) | ISTAT, confini al 1° gennaio 2026 | Unità delle lenti e dell'Explorer |
| Nazione | Nord-Est (totale delle due regioni) | Somma | Barra in alto |

Perché i sistemi locali del lavoro: sono aree definite da ISTAT sui flussi casa-lavoro, cioè l'equivalente italiano delle aree metropolitane statunitensi, e hanno già una classificazione ufficiale per specializzazione produttiva.

**Regole.**

1. Un SLL è incluso se il suo comune centrale sta in una delle due regioni. I comuni membri fuori regione non contribuiscono ai valori; il caso si segnala nell'Almanacco.
2. I comuni delle due regioni che appartengono a un SLL con centro fuori regione restano visibili nelle lenti e nell'Explorer, ma senza banner di città.
3. Le tessere "città" si assegnano agli esagoni in base ai residenti reali per esagono, presi dalla griglia di popolazione a 1 km del censimento 2021. Una soglia di residenti per esagono decide quali esagoni diventano urbani.
4. Come in swissciv, un fattore di scala (`pop_scale` in `nation.json`) fa sì che Verona, Padova e Venezia usino la grafica delle grandi città dell'originale. Il fattore si tara in modo che i primi tre SLL per popolazione ricevano il livello grafico massimo.
5. I codici comunali cambiano per fusioni: ogni fonte si riporta alla geografia comunale 2026 con le tabelle di variazione ISTAT prima di qualsiasi somma.
6. Nomi: forma ISTAT. Per l'Alto Adige si mostra la forma bilingue e la ricerca accetta italiano, tedesco e ladino.

**Adattamenti del front end per un territorio piccolo.**

- Limiti di zoom e nebbia ai bordi proporzionali alla dimensione dell'esagono.
- Importi in euro, numeri in formato italiano (1.234,5).
- Testi dell'interfaccia in italiano, in un unico file di stringhe.
- Pannello della città con l'elenco dei comuni membri del SLL.

## 6. Dai dati al linguaggio di gioco

Ogni elemento di gioco nasce da una regola pubblicata e ripetibile, mai da un'assegnazione a mano. Le sigle tra parentesi rimandano al registro della sezione 7.

### Rese delle città

| Resa | Originale | Nord-Est | Regola |
| --- | --- | --- | --- |
| Cibo, Produzione, Scienza, Cultura | Occupati per settore, contati dove vivono | Occupati residenti per settore di attività, per comune (F07), sommati per SLL | Si legge nel sorgente come l'originale raggruppa i settori NAICS nelle quattro rese e si applica la corrispondenza verso ATECO/NACE. La tabella di corrispondenza va in `docs/RESE.md` |
| Oro | PIL per contea | Valore aggiunto delle imprese per comune (F05), sommato per SLL | In interfaccia e Almanacco si scrive "valore aggiunto delle imprese di industria e servizi", non "PIL": mancano agricoltura, finanza e settore pubblico |
| Popolazione | Stime annuali | Residenti per comune, serie annuale (F04) | Serve anche alla lente di crescita |

### Distretti e soprannomi

Un SLL riceve un distretto quando un gruppo di settori pesa lì molto più che in Italia. La misura è il quoziente di localizzazione: quota di addetti del settore nel SLL divisa per la stessa quota in Italia (F06, che quindi va scaricata per tutta Italia e non solo per le due regioni).

- Soglie e tipi di distretto si copiano dall'originale; se l'originale non ha una soglia esplicita si usa quoziente ≥ 1,5 con un minimo di addetti, e lo si documenta.
- Si aggiunge un tipo che l'originale non ha: **distretto turistico**, da addetti di alloggio e ristorazione e da presenze per abitante (F09).
- Il soprannome ("città dell'occhiale", "città della concia") viene dal settore con il quoziente più alto, tramite una tabella settore → etichetta scritta una volta in `docs/DISTRETTI.md`.
- Nel pannello della città si mostra anche la classe ufficiale ISTAT di specializzazione del SLL (F03), come riscontro.

**Prove di plausibilità.** Se i SLL esistono nella geografia 2021, ci si aspetta: Arzignano concia, Montebelluna calzatura sportiva, Belluno e Cadore occhialeria, Vicenza oreficeria e meccanica, Venezia turismo e porto, valli dolomitiche e sponda del Garda turismo. Se non escono, si controlla la pipeline; non si forza il risultato.

### Meraviglie

Circa 40, ognuna con la regola che l'ha scelta:

1. Siti del patrimonio mondiale UNESCO che ricadono nel territorio (F13).
2. Parchi nazionali e naturali, in ordine di superficie (F14).
3. Università, in ordine di iscritti (F15).
4. Beni culturali, in ordine di numero di versioni linguistiche di Wikipedia, come fa swissciv (F13).

### Risorse e infrastrutture

| Elemento | Regola | Fonte | Versione |
| --- | --- | --- | --- |
| Centrali elettriche | Impianti da 10 MW in su, icona per fonte | F16 | 1 |
| Autostrade e ferrovie principali | Tracciati sugli esagoni attraversati | F17 | 1 |
| Aeroporti | Scali con traffico passeggeri, ordinati per passeggeri | F18 | 1 |
| Porti | Venezia e Chioggia, con tonnellate movimentate | F18 | 1 |
| Vigneti e meleti | Comuni sopra una soglia di ettari coltivati | F19 | 1.1 |
| Impianti di risalita | Comprensori sciistici | F17, F20 | 1.1 |
| Rotte | I flussi pendolari più grandi tra SLL, come archi | F08 | 1.1 |
| Basi militari | Eliminate | — | — |

### Lenti

Dieci lenti nella versione 1, ciascuna con anno, fonte e avvertenza:

| Lente | Unità | Fonte |
| --- | --- | --- |
| Densità abitativa | Comune | F04 |
| Crescita della popolazione 2019–2025 | Comune | F04 |
| Indice di vecchiaia | Comune | F04 |
| Reddito medio dichiarato | Comune | F10 |
| Valore aggiunto per addetto | Comune | F05 |
| Quota di addetti nella manifattura | Comune | F06 |
| Presenze turistiche per abitante | Comune | F09 |
| Altitudine media | Comune | F11 |
| Popolazione in aree a pericolosità da frana o alluvione | Comune | F12 |
| Uso del suolo | Esagono | F02 |

Nella versione 1.1: laureati, fotovoltaico per abitante, valori immobiliari, gruppi linguistici dell'Alto Adige.

### Funzioni dell'originale

- **Explorer, Almanacco, ricerca, link condivisibili, immagini di condivisione:** si mantengono.
- **Consiglieri:** si mantengono solo se i testi nascono dai dati; se sono scritti per gli Stati Uniti si disattivano nella versione 1.
- **Trailer:** si adatta lo storyboard; serve per il lancio.

## 7. Registro delle fonti

Ventitré fonti, nessuna ancora scaricata: la Fase 0 le conferma una per una prima di scrivere codice.

Due stati possibili. **Individuata**: la pagina o l'archivio è emerso dalla ricerca del 28 novembre 2026. **Da verificare**: la fonte esiste per quanto noto, ma indirizzo, livello di dettaglio o licenza vanno confermati.

| ID | Fonte | Serve per | Dettaglio | Licenza e credito | Stato |
| --- | --- | --- | --- | --- | --- |
| F01 | [ISTAT, confini amministrativi 2026](https://www.istat.it/it/archivio/222527) | Terra, comuni, province | Shapefile, versione generalizzata | CC BY 4.0 | Individuata |
| F02 | [ESA WorldCover 2021](https://registry.opendata.aws/esa-worldcover-vito/) | Uso del suolo | Raster 10 m, bucket pubblico senza account | CC BY 4.0, con il credito richiesto dal progetto | Individuata |
| F03 | [ISTAT, sistemi locali del lavoro 2021](https://www.istat.it/statistiche-per-temi/focus/informazioni-territoriali-e-cartografiche/statistiche-sul-territorio/sistemi-locali-del-lavoro-e-distretti-industriali/) e [classi di specializzazione](https://www.istat.it/?p=118202) | Città, riscontro dei distretti | Composizione per comune sul portale Situas; 515 SLL in Italia | CC BY 4.0 | Individuata |
| F04 | ISTAT, popolazione residente per comune ed età (demo.istat.it) | Popolazione, crescita, vecchiaia | Comune, annuale | CC BY 4.0 | Da verificare |
| F05 | [ISTAT, risultati economici delle imprese a livello territoriale](https://www.istat.it/tavole-di-dati/risultati-economici-delle-imprese-e-delle-multinazionali-a-livello-territoriale-anno-2023/) | Oro, valore aggiunto per addetto | Comune; anno 2023, stima anticipata 2024 | CC BY 4.0 | Individuata |
| F06 | ISTAT, addetti delle unità locali per settore ATECO, su [IstatData](https://esploradati.istat.it/) | Distretti, quota manifattura | Da confermare quale dettaglio settoriale esiste per comune; serve tutta Italia | CC BY 4.0 | Da verificare |
| F07 | ISTAT, censimento permanente: occupati residenti per settore ([risultati](https://www.istat.it/statistiche-per-temi/censimenti/popolazione-e-abitazioni/risultati/)) | Rese | Comune | CC BY 4.0 | Da verificare |
| F08 | [ISTAT, matrice del pendolarismo per lavoro 2021](https://www.istat.it/notizia/matrice-di-pendolarismo-per-lavoro/) | Rotte (versione 1.1) | Flussi tra comuni | CC BY 4.0 | Individuata |
| F09 | ISTAT, movimento dei clienti negli esercizi ricettivi, dati comunali; riscontri: [ASTAT](https://geonetwork1.civis.bz.it/geonetwork/srv/api/records/p_bz:Astat:TouristOvernightStays), [Regione Veneto](https://statistica.regione.veneto.it/banche_dati_economia_turismo.jsp), ISPAT Trento | Distretto turistico, lente turismo | Comune, annuale | CC BY 4.0 per ISTAT; le altre da leggere | Da verificare |
| F10 | [MEF, open data comunali IRPEF](https://www1.finanze.gov.it/finanze/pagina_dichiarazioni/public/dichiarazioni.php) | Lente reddito | Comune, per anno d'imposta | Da leggere | Individuata |
| F11 | [ISTAT, altimetria dei comuni](https://www.istat.it/it/archivio/156224) | Lente altitudine | Comune, file xlsx | CC BY 4.0 | Individuata |
| F12 | [ISPRA IdroGEO](https://idrogeo.isprambiente.it/) | Lente rischi naturali | Indicatori di rischio per comune, con API | Riuso con citazione di ISPRA; da leggere | Individuata |
| F13 | Wikidata, via interrogazione SPARQL | Siti UNESCO, beni culturali, coordinate | Elemento | CC0 | Da verificare |
| F14 | Elenco ufficiale delle aree protette (Ministero dell'Ambiente) o banca dati europea delle aree designate | Parchi | Poligoni | Da leggere | Da verificare |
| F15 | MUR, dati sull'istruzione superiore | Università e iscritti | Ateneo | Da leggere | Da verificare |
| F16 | OpenStreetMap per posizione e potenza; [GSE Atlaimpianti](https://www.gse.it/dati-e-scenari/atlaimpianti) come riscontro | Centrali | Impianto | ODbL; GSE con citazione della fonte | Da verificare |
| F17 | OpenStreetMap | Autostrade, ferrovie, impianti di risalita | Tracciati | ODbL, credito ai contributori; i file derivati restano ODbL | Da verificare |
| F18 | Eurostat, traffico per aeroporto e per porto | Aeroporti, porti | Scalo, annuale | Riuso con citazione | Da verificare |
| F19 | ISTAT, 7° censimento dell'agricoltura 2020 | Vigneti e meleti (versione 1.1) | Ettari per coltura e comune | CC BY 4.0 | Da verificare |
| F20 | [Open Data Hub Alto Adige](https://docs.opendatahub.bz.it/) (NOI Techpark) | Extra per l'Alto Adige: turismo, mobilità, comprensori | API REST in JSON, oltre 150 dataset | Varia per singolo dato: usare solo quelli con licenza aperta | Individuata |
| F21 | [Eurostat, griglia di popolazione del censimento 2021](https://ec.europa.eu/eurostat/web/gisco/geodata/population-distribution/geostat) | Tessere urbane | Celle di 1 km, proiezione LAEA da convertire | Condizioni Eurostat, da leggere | Individuata |
| F22 | [Copernicus DEM GLO-90](https://registry.opendata.aws/copernicus-dem/); alternativa [TINITALY](https://tinitaly.pi.ingv.it/) | Rilievo | 90 m, bucket pubblico; TINITALY 10 m | Licenza Copernicus gratuita; TINITALY CC BY 4.0 | Individuata |
| F23 | Natural Earth (già nel sorgente originale) | Fiumi, paesi vicini | 1:10m | Pubblico dominio | Da verificare |

**Criteri di scelta.**

- Quando una fonte nazionale copre tutti i comuni, si usa quella sola; le fonti provinciali e regionali servono da riscontro.
- Per ogni fonte si prende l'ultimo anno disponibile e lo si dichiara accanto al numero.
- Una fonte che richiede login, una richiesta manuale o un'esportazione a mano dal sito non entra nella pipeline: si passa alla riserva e lo si annota.

## 8. Fasi di lavoro

Sette fasi in sequenza; ognuna si chiude con un commit, un aggiornamento di `docs/STATO.md` e i criteri qui sotto tutti soddisfatti. Dopo la Fase 0 e prima del rilascio ci si ferma e si aspetta l'approvazione di Filippo.

| Fase | Cosa si fa | Si chiude quando |
| --- | --- | --- |
| 0. Ricognizione | Scaricare e avviare l'originale. Leggere README e contratto dei dati. Scrivere `docs/PIANO.md`: per ogni fonte e builder statunitense, cosa lo sostituisce o perché si elimina. Scrivere `docs/FONTI.md`: per ogni riga della sezione 7, indirizzo esatto del file, formato, anno, licenza, esito del download di prova | L'originale gira in locale e i suoi test passano. Ogni fonte ha un esito; quelle fallite hanno una riserva proposta. **Stop: approvazione di Filippo** |
| 1. Mondo | Proiezione, griglia, confini, rilievo, uso del suolo, acqua, fiumi, nebbia ai bordi | Passano le prove di plausibilità della sezione 4. La mappa si apre e mostra Alpi, pianura, laguna e Garda riconoscibili |
| 2. Città ed economia | Comuni, SLL, province; popolazione; rese; oro; tessere urbane | La popolazione sommata per provincia coincide con il totale ISTAT. L'oro sommato per provincia coincide con il totale provinciale della stessa fonte. I primi dieci SLL per popolazione sono plausibili. Nessuna città ha rese mancanti senza una nota |
| 3. Distretti, meraviglie, infrastrutture | Quozienti di localizzazione, soprannomi, meraviglie, centrali, strade, ferrovie, aeroporti, porti | Passano le prove di plausibilità della sezione 6, oppure ogni scostamento è spiegato. Ogni meraviglia cita la regola e la fonte |
| 4. Lenti, Explorer, Almanacco | Le dieci lenti; tabelle per comuni, SLL e province; bibliografia completa | Ogni lente ha anno, fonte e avvertenza. L'Almanacco elenca per ogni fonte indirizzo, data di scaricamento, impronta del file e licenza |
| 5. Lingua e marchio | Interfaccia in italiano, euro, nomi bilingui, crediti, invito al contatto, rimozione delle parti statunitensi rimaste | Nessuna stringa in inglese e nessun riferimento agli Stati Uniti nell'interfaccia. Il sito è usabile da telefono |
| 6. Verifica e rilascio | Controllo finale, verifica a campione, pacchetto, pubblicazione, trailer e immagini | `check` senza FAIL e test verdi. Venti numeri scelti a caso confrontati a mano con la fonte, elencati in `docs/VERIFICA.md`. `web/data` sotto i 10 MB circa. **Stop: approvazione di Filippo prima di pubblicare** |

Stima di impegno: l'originale ha richiesto circa 7 ore di lavoro dell'agente partendo da zero. Qui motore e grafica esistono già, ma le fonti italiane sono più frammentate: conviene mettere in conto due o tre sessioni di lavoro, con la Fase 0 a parte.

## 9. Regole per Claude Code

Queste regole valgono in ogni fase e prevalgono sulla fretta di finire: il valore del prodotto è che ogni numero sia tracciabile.

**Dati.**

1. Ogni numero mostrato risale a un file in `data/raw/` scaricato tramite `pipeline/core/fetch.py`, con indirizzo, data e impronta nel manifest di provenienza. Niente download fuori da quel meccanismo.
2. Nessun valore inventato, stimato a occhio o preso dalla memoria del modello. Se un dato manca, il campo è `null` e l'interfaccia lo dice.
3. Una stima è ammessa solo se è una regola scritta, applicata a tutti e spiegata nell'Almanacco (esempio: ripartire un totale provinciale in proporzione agli addetti).
4. I valori oscurati dalla fonte per riservatezza statistica restano `null`; non si ricostruiscono per differenza.
5. Se una fonte non risponde o ha cambiato formato, non la si sostituisce in silenzio: si annota in `docs/FONTI.md`, si usa la riserva prevista e lo si segnala nel resoconto di fase.
6. `web/data/` si genera solo dalla pipeline. Mai modifiche a mano ai file prodotti.
7. Solo statistiche aggregate. Nessun dato su singole persone o singole imprese, nessuna raccolta da pagine che richiedono login.

**Codice.**

8. Prima di scrivere un modulo nuovo, leggere il modulo dell'originale che fa la stessa cosa e seguirne forma, nomi e stile.
9. La forma dei file in `web/data/` resta quella del contratto. Se una deroga è inevitabile, si aggiornano insieme `docs/DATA_CONTRACTS.md`, `check.py` e il codice che legge quel file.
10. Dipendenze: si usano quelle dell'originale. Una libreria nuova entra solo se serve davvero, con una riga di motivazione in `docs/PIANO.md`. Il front end resta senza npm e senza build.
11. Test con la sola libreria standard, come l'originale. Si aggiungono test per la conversione di coordinate, l'assegnazione comune → esagono, il quoziente di localizzazione e le prove di plausibilità delle sezioni 4 e 6.
12. Commit piccoli e frequenti, uno o più per fase, con messaggi che dicono cosa è cambiato nei dati.
13. Dopo il primo download si lavora con `--offline`, per non riscaricare e per non pesare sui server delle fonti.

**Licenze e nomi.**

14. `LICENSE` MIT e nome di Karpathy restano. Il file `NOTICE` dichiara: fork di usaciv, cosa è stato cambiato, da chi.
15. Ogni fonte compare nell'Almanacco con la formula di attribuzione che la sua licenza richiede. I file derivati da OpenStreetMap si marcano come ODbL in `sources.json`.
16. Non si usano nome, logo o grafica del videogioco Civilization. La grafica è quella del sorgente di usaciv; nei testi si parla di "mappa strategica".

**Come riferire.**

17. A fine fase, un resoconto breve in `docs/STATO.md`: cosa è fatto, quali criteri passano, cosa è `null` e perché, quali decisioni servono da Filippo.
18. Un criterio non soddisfatto si dichiara come tale. Non si abbassa la soglia e non si riscrive il test per farlo passare.

## 10. Pubblicazione e materiali di lancio

Il sito è la cartella `web/` così com'è: si carica su un hosting statico, senza passaggi di build.

**Prima di pubblicare.**

- Sostituire `karpathy.ai/usaciv` con l'indirizzo definitivo in `web/index.html`, in `SITE_URL` dentro `web/js/app/share.js` e in `web/dev/trailer/storyboard.js`.
- Titolo, descrizione e immagine di anteprima (1200×627 px) in italiano, per l'anteprima del link su LinkedIn.
- Crediti nel pannello di aiuto e nell'Almanacco: "Realizzato da Virtualux. Basato su usaciv di Andrej Karpathy (licenza MIT)."
- Un solo invito al contatto, nel pannello di aiuto e in fondo all'Almanacco, con un link tracciato verso la pagina scelta da Filippo.
- Statistiche di visita senza cookie, per non dover mostrare un banner.
- Escludere le pagine di sviluppo (`web/dev/`) dal sito pubblico, come fa il comando `package`.

**Materiali che la Fase 6 deve consegnare** in una cartella `lancio/`:

| Materiale | Come si ottiene | Uso |
| --- | --- | --- |
| Trailer di 30–45 secondi | Generatore `web/dev/trailer.html` con storyboard adattato | Post di lancio |
| 9 immagini, una per provincia | Funzione di condivisione dell'app | Un post per provincia |
| 10 schede città | Stessa funzione, sui primi dieci SLL | Commenti e risposte |
| `INSIGHT.md` con 5–10 fatti sorprendenti | Estratti dai dati, ciascuno con numero, anno, fonte e link alla vista sulla mappa | Testo dei post |
| Scheda del progetto | Numero di fonti, di esagoni, di comuni, ore di lavoro e righe di codice, misurati davvero | Racconto di come è stato fatto |

I post LinkedIn non si scrivono in questo progetto: si preparano dopo, a mappa finita, partendo da `INSIGHT.md`.

Dopo la pubblicazione conviene proporre la mappa all'elenco [EarthCiv](https://github.com/earthciv/earthciv), che accetta anche mappe di regioni: è un link in ingresso e una vetrina internazionale a costo zero.

## 11. Decisioni aperte

Nove scelte spettano a Filippo; le prime tre servono prima della Fase 1, le altre prima della Fase 5.

- [ ] **Territorio.** Confermare Veneto + Trentino-Alto Adige, oppure aggiungere il Friuli Venezia Giulia per avere il Triveneto completo (circa 7.900 km² e 1.350 esagoni in più).
- [ ] **Dimensione degli esagoni.** Confermare 1,5 km, oppure provare 1 km dopo la Fase 1 (circa 12.300 esagoni: più dettaglio nelle valli, mappa più pesante).
- [ ] **Limite di utilizzo.** Karpathy ha dichiarato di aver consumato metà della quota settimanale di Claude: decidere su quante sessioni distribuire il lavoro.
- [ ] **Nome pubblico e dominio.** `nordestciv` è provvisorio. Valutare un nome senza "civ", che richiama un marchio altrui, e un sottodominio di Virtualux.
- [ ] **Repository.** Pubblico su GitHub (credibilità, possibilità di essere elencati e citati) oppure privato.
- [ ] **Hosting e statistiche.** Quale servizio statico e quale strumento di misura senza cookie.
- [ ] **Invito al contatto.** Dove porta il link: pagina dedicata, calendario o modulo.
- [ ] **Tedesco.** Interfaccia anche in tedesco per l'Alto Adige, nella versione 1 o dopo.
- [ ] **Lente sui gruppi linguistici dell'Alto Adige.** Dato pubblico e distintivo, ma tema sensibile sul territorio: includerla nella 1.1 o lasciarla fuori.

## 12. Prompt di avvio

Si esporta questo documento in Markdown, lo si salva come `SPEC.md` in una cartella vuota, si apre Claude Code in quella cartella e si incolla il testo qui sotto. Il primo giro fa solo la Fase 0.

```
Leggi SPEC.md per intero prima di fare qualsiasi cosa.

Il progetto è un fork di usaciv di Andrej Karpathy, adattato a Veneto e
Trentino-Alto Adige. SPEC.md è la fonte di verità. Se trovi un conflitto tra
SPEC.md e il sorgente originale, fermati e chiedimelo.

Esegui solo la Fase 0 (sezione 8):

1. Crea CLAUDE.md: rimanda a SPEC.md e riporta le regole della sezione 9.
2. Scarica usaciv-source.zip dal pannello di aiuto di
   https://karpathy.ai/usaciv/, scompattalo in questa cartella e fai il
   primo commit con il sorgente intatto.
3. Avvia l'originale e i suoi test. Dimmi se funzionano.
4. Leggi README.md e docs/DATA_CONTRACTS.md. Confronta la struttura reale
   con la sezione 3 di SPEC.md ed elenca le differenze.
5. Scrivi docs/PIANO.md e docs/FONTI.md come descritto nella Fase 0. Per
   ogni fonte della sezione 7 fai un download di prova e riporta indirizzo
   esatto del file, formato, anno più recente, licenza ed esito.
6. Non scrivere ancora codice della pipeline e non modificare web/.

Alla fine fermati e dammi un resoconto: cosa funziona, quali fonti hanno
problemi e quale riserva proponi, quali decisioni della sezione 11 ti
servono per proseguire.
```

Per le fasi successive basta un messaggio per volta: "Esegui la Fase N di SPEC.md e fermati ai criteri di chiusura".

## Fonti di questa specifica

- [usaciv](https://karpathy.ai/usaciv/), pagina del progetto originale.
- [poro/usaciv](https://github.com/poro/usaciv), fork il cui README descrive struttura, comandi e fonti dell'originale.
- [swissciv](https://github.com/rotwurstesser/swissciv), fork svizzero: adattamenti per un territorio piccolo.
- [EarthCiv](https://github.com/earthciv/earthciv), elenco delle mappe derivate.
- [ISTAT, note legali](https://www.istat.it/note-legali/), licenza CC BY 4.0 dei dati.

Le pagine dei dati della sezione 7 sono state individuate con la ricerca, non aperte e scaricate: per questo la Fase 0 le verifica.
