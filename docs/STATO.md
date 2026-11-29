# Stato del progetto

## Fase 6, verifica e rilascio — pronta, in attesa dell'approvazione di Filippo (29 novembre 2026)

![L'immagine di anteprima del sito](../lancio/anteprima-1200x627.png)

**Il sito non è stato pubblicato.** SPEC §8 chiede l'approvazione di Filippo prima di pubblicare: tutto è pronto e
fermo a quel punto.

### Cosa è fatto

- **Verifica a campione**: venti numeri estratti a caso e confrontati con i file d'origine, senza usare la pipeline.
  Coincidono tutti e venti. Vedi [`VERIFICA.md`](VERIFICA.md); gli script per rifarla sono in `docs/verifica/`.
- **Pacchetto**: `uv run --frozen python -m pipeline package` costruisce `dist/nordest/`, cioè la radice del sito
  pronta da servire, e lo stesso contenuto in `dist/nordest.zip`. Non contiene le pagine di sviluppo né nulla
  dell'originale americano.
- **Codice sorgente**: nell'aiuto c'è il link al repository GitHub, al posto dello zip.
- **Statistiche senza cookie**: PostHog è integrato ma **spento** finché non si inserisce la chiave del progetto.
  Conta le viste aperte e i clic su «Contatta Virtualux» e sul link al repository; non manda il testo cercato né la
  posizione sulla mappa; non si carica se il browser chiede di non essere tracciato.
- **README** in italiano, sul nostro progetto. Tolte le immagini degli Stati Uniti.
- **Materiali di lancio** nella cartella `lancio/`: trailer, nove immagini delle province, dieci schede città,
  immagine di anteprima per i link, dieci fatti dalla mappa (`INSIGHT.md`), scheda del progetto (`SCHEDA.md`), e
  `LEGGIMI.md` che dice come è stato fatto ogni file e come rifarlo.
- **Quattro difetti dell'app corretti**, emersi producendo le immagini: vedi sotto.
- **Test**: 338, tutti verdi. `pipeline check`: 96 PASS, 0 WARN, 0 FAIL. 38 viste aperte nel browser, su schermo
  grande e telefono, senza errori e senza richieste fallite.

Il codice è stato scritto da sottoagenti su Opus; la sessione principale ha pianificato, verificato e fatto i commit.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| `check` senza FAIL e test verdi | **Soddisfatto**: 96 PASS, 0 FAIL; 338 test |
| Venti numeri scelti a caso confrontati a mano con la fonte, in `docs/VERIFICA.md` | **Soddisfatto**: 20 su 20 coincidono, 11 identici e 9 entro l'arrotondamento con cui la mappa li mostra |
| `web/data` sotto i 10 MB circa | **Soddisfatto**: 2,3 MB |
| Approvazione di Filippo prima di pubblicare | **In attesa** |

### La verifica a campione

I venti numeri sono stati estratti con un generatore a seme fisso, divisi per tipo perché ogni genere di cifra
avesse la sua parte: popolazione e rese delle città, province, lenti per comune, distretti, meraviglie, aeroporti e
porti, centrali, residenti di un esagono. Per ognuno si è partiti dal file scaricato in `data/raw/` e si è rifatto
il conto con un lettore scritto apposta. La sessione principale ne ha ricontrollati due di persona (reddito di
Cavalese, passeggeri dell'aeroporto di Venezia). Le impronte di tutti i 78 file scaricati coincidono con il registro.

Il campione non ha toccato, tra le altre cose, il valore aggiunto delle province, i comuni nati da fusione, le lenti
di frane e alluvioni e nessun valore vuoto: l'elenco completo è in `VERIFICA.md`.

### I materiali di lancio

| File | Che cos'è |
| --- | --- |
| `lancio/trailer.mp4` | 37 secondi, 1920×1080, 23 MB. Ogni numero è letto dai dati al momento della ripresa |
| `lancio/province/*.png` | Nove immagini, una per provincia, fatte con il pulsante «Condividi» |
| `lancio/citta/*.png` | Dieci schede, le dieci città più popolose |
| `lancio/anteprima-1200x627.png` | L'immagine che compare quando si incolla il link (è anche `web/og-image.png`) |
| `lancio/INSIGHT.md` | Dieci fatti, ognuno con numero, anno, fonte, link alla vista e avvertenza |
| `lancio/SCHEDA.md` | Le cifre del progetto, misurate |
| `lancio/LEGGIMI.md` | Come è stato prodotto ogni file e come rifarlo |

Cinque dei dieci fatti sono stati ricalcolati dalla sessione principale, compreso il più sorprendente (la provincia
di Trento ha la quota più alta di residenti in aree a pericolosità da alluvione, 25,9%), direttamente dal file ISPRA.

Dalla scheda: 26 fonti e 76 file scaricati (704 MB); 12.160 esagoni, di cui 5.323 di terra nelle due regioni; del
codice originale resta il 61%, quasi tutto nel motore e nella grafica; 65 commit in 37 ore e 40 minuti di calendario.
Le ore di lavoro non sono registrate da nessuna parte nel repository: la scheda lascia lo spazio a Filippo.

### Difetti dell'app corretti in questa fase

| Difetto | Correzione |
| --- | --- |
| Selezionando una provincia la mappa non si avvicinava | Era rimasto un limite di zoom tarato sugli esagoni americani |
| Le schede città condivise erano piene delle etichette dei residenti per esagono | Nelle immagini condivise non compaiono più |
| Nelle immagini condivise un'etichetta finiva sotto il banner della città | Le etichette ora si spostano |
| L'indirizzo di una vista città a volte apriva solo la scheda rapida (da 16 a 19 volte su 20 riusciva) | Era una corsa tra l'indirizzo e il caricamento dell'estensione: ora 60 su 60 |

### Limiti e cose da sapere

- **PostHog e la promessa «niente cookie».** In modalità senza cookie PostHog non salva nulla sul dispositivo, ma
  all'avvio la sua libreria scrive e cancella subito due valori di prova nella memoria locale del browser. Se questo
  basti a restare senza banner è una valutazione legale di Filippo. L'alternativa è mandare gli eventi senza la
  libreria di PostHog.
- **Niente statistiche per paese o città**: in quella modalità gli eventi perdono l'indirizzo IP prima
  dell'elaborazione.
- **Il sito salva tre preferenze nel browser**, nessun cookie: le ultime lenti usate, la legenda della vista città
  aperta o chiusa, le colonne scelte nell'Explorer.
- **Valore aggiunto per addetto.** ISTAT pubblica anche un proprio rapporto, calcolato su addetti non arrotondati.
  La lente usa la regola scritta; nei comuni con una ventina di addetti i due valori differiscono fino al 2% circa.
- **Colonna sonora del trailer**: è quella dell'originale, sintetizzata dal codice, senza campioni di terzi.
- **Immagine condivisa della vista iniziale**: ha i lati vuoti, perché le due regioni sono alte e strette e la scheda
  è larga. L'anteprima per i link è fatta a parte e non ha questo difetto.
- **`lancio/` pesa 70 MB** ed è nel repository.
- **Pubblicazione da Git non provata.** L'esclusione delle pagine di sviluppo (`web/.vercelignore`) è scritta secondo
  la documentazione di Vercel ma si può verificare solo con un deploy vero: dopo il primo va controllato che
  `/dev/art.html` risponda 404.
- **Sottodominio**: il connettore Vercel di questa sessione può leggere l'account ma non creare progetti (risposta
  403). `virtualux.it` ha già i DNS su Vercel, quindi il sottodominio nasce quando Filippo lo aggiunge al progetto.

### Come si pubblica (dopo l'approvazione)

1. Su Vercel: «Add New → Project», importare il repository GitHub `aquiladellanotte/nordestciv`.
2. «Root Directory»: `web`. «Framework Preset»: Other. «Build Command»: attivare Override e lasciare vuoto.
3. Deploy. Attenzione: Vercel pubblica subito il ramo predefinito su un indirizzo `*.vercel.app`.
4. Controllare che `https://<progetto>.vercel.app/dev/art.html` risponda 404.
5. «Settings → Domains»: aggiungere `nordest.virtualux.it`.
6. Per le statistiche: creare un progetto su PostHog Cloud europeo, attivare «Enable cookieless tracking» nelle
   impostazioni del progetto, incollare la chiave pubblica in `POSTHOG_KEY` (`web/js/app/analytics.js`) e pubblicare
   di nuovo.

Da quel momento ogni push sul ramo di produzione pubblica il sito. Se si vuole un passaggio in più, in
«Settings → Environments → Production → Branch Tracking» si può indicare un ramo `release` al posto di `main`.

In alternativa, senza Git: `uv run --frozen python -m pipeline package` e poi caricare la cartella `dist/nordest`.

### Decisioni che servono da Filippo

1. **Approvazione alla pubblicazione.**
2. **PostHog.** Va bene la libreria di PostHog con le due scritture di prova, o preferisci l'invio diretto senza
   libreria? In entrambi i casi serve la chiave del progetto europeo.
3. **Ramo di produzione su Vercel**: `main`, oppure un ramo `release` che si aggiorna solo quando decidi tu.
4. **Valore aggiunto per addetto**: tenere la nostra divisione o mostrare il rapporto pubblicato da ISTAT.
5. **Colonna sonora del trailer**: tenerla o toglierla.
6. **`lancio/` nel repository** (70 MB): tenerla lì o spostarla fuori.
7. **Ore di lavoro** da scrivere in `lancio/SCHEDA.md`.
8. Dopo la pubblicazione, SPEC §10 suggerisce di proporre la mappa all'elenco EarthCiv: lo fai tu o preparo io il
   testo?

---

## Fase 5, lingua e marchio — chiusa il 29 novembre 2026

![La mappa in italiano, con i nomi dei vicini sulla nebbia](images/fase5-mappa.jpg)

Altre viste: [il pannello di aiuto con crediti e invito al contatto](images/fase5-aiuto.jpg),
[la vista città di Venezia](images/fase5-vista-citta.jpg),
[l'Explorer](images/fase5-explorer.jpg),
[il sito sul telefono](images/fase5-telefono.jpg).

### Cosa è fatto

- **Interfaccia in italiano.** Tutti i testi stanno in un solo file, `web/js/strings.js` (circa 1.200 righe), con le
  istruzioni in testa per correggere una frase senza toccare il resto. Una seconda lingua si aggiunge copiando
  quell'elenco; il tedesco non è nella versione 1, come deciso.
- **Nome e indirizzo**: «Nord-Est» nella barra in alto, titolo «Nord-Est · Mappa strategica di Veneto e
  Trentino-Alto Adige», indirizzo `nordest.virtualux.it`.
- **Crediti e contatto**, nel pannello di aiuto e in fondo all'Almanacco: «Realizzato da Virtualux. Basato su usaciv
  di Andrej Karpathy (licenza MIT).» e un solo invito, con il pulsante «Contatta Virtualux» verso il modulo di
  contatto del sito, con parametri di tracciamento. Logo e colori sono quelli delle linee guida del marchio.
- **Ricerca**: trova città, province e tutti gli 842 comuni; accetta i nomi tedeschi e ladini («Bozen», «Urtijëi»)
  e ignora gli accenti. 151 comuni e 17 città hanno nomi alternativi.
- **Nomi dei vicini sulla nebbia**: Austria, Svizzera, Lombardia, Emilia-Romagna, Friuli-Venezia Giulia, presi dai
  confini ISTAT e da Natural Earth, con una regola per la posizione.
- **Consiglieri**: restano Economia, Persone, Territorio, Energia e l'Explorer; gli altri cinque sono stati tolti.
  Quelli rimasti non hanno più campi, soglie o confronti americani.
- **Vista città**: solo ciò che ha dati (età, distretti, economia, addetti, risorse, confronto); i confronti sono con
  il Nord-Est; le etichette dei residenti non compaiono più sugli esagoni disabitati.
- **Testi dei dati**: le descrizioni delle fonti e le regole ancora in inglese sono state tradotte all'origine,
  nella pipeline. «GDP» è ovunque «valore aggiunto».
- **Telefono**: barra in alto, ricerca, pannelli, lenti, Almanacco, consiglieri e vista città provati a 390 e a
  360 punti di larghezza; i riquadri dei livelli ora si aprono anche con un tocco.
- **Dolomiti**: dopo la correzione di Filippo su Wikidata l'anno di iscrizione (2009) arriva da Wikidata e coincide
  con l'elenco ufficiale.

Il codice è stato scritto da sottoagenti su Opus; la sessione principale ha pianificato, verificato e fatto i commit.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| Nessuna stringa in inglese e nessun riferimento agli Stati Uniti nell'interfaccia | **Soddisfatto**, con le eccezioni dovute elencate sotto. Verificato leggendo tutto il testo visibile di 19 viste, su schermo grande e su telefono, e con un test automatico sui file del sito |
| Il sito è usabile da telefono | **Soddisfatto**, con alcuni punti stretti elencati nei limiti |

Che cosa resta in un'altra lingua, e perché:

- Le **formule di attribuzione** che le licenze chiedono testuali: Copernicus, Natural Earth, «© OpenStreetMap
  contributors», la frase delle condizioni d'uso dell'UNESCO.
- I **nomi propri** di prodotti e banche dati: «Copernicus DEM GLO-90», «ESA WorldCover», «JRC Open Power Plants
  Database», «Explorer».
- I **nomi tedeschi e ladini** dei comuni, che sono la forma ufficiale.
- Le **etichette di OpenStreetMap** citate nelle regole delle centrali (`plant:source=hydro`) e gli indirizzi dei
  file nell'Almanacco.

### Scelte fatte in questa fase, da conoscere

| Tema | Scelta | Perché |
| --- | --- | --- |
| Nome mostrato | «Nord-Est» | Filippo ha dato il dominio, non il nome: è una riga del file di stringhe |
| Vocabolario | provincia, città (sistema locale del lavoro), comune; valore aggiunto, mai PIL; addetti dove si lavora, occupati dove si abita | SPEC §5 e §6 |
| Stella nella barra in alto | Sostituita da una montagna | Richiamava la bandiera americana |
| Consigliere Persone | Il grafico «età e immigrazione» è diventato «indice di vecchiaia e crescita» per comune | Il dato sull'immigrazione non c'è; quello nuovo usa dati già sulla mappa |
| Classifiche dei consiglieri | Solo città da 20.000 residenti in su (42 su 52) | Nei sistemi alpini più piccoli uno stabilimento sposta molto i valori per abitante |
| Specializzazione nel consigliere Economia | Confronto con il Nord-Est; i quozienti dei distretti restano sul confronto con l'Italia | Sono due misure diverse, entrambe dichiarate a schermo |
| Medaglie nella vista città | Oro ai primi 3, argento ai primi 10 | Le soglie dell'originale erano pensate per 900 aree |
| Interruttore «Autostrade» | Non «Strade» | I dati hanno solo le autostrade |
| Regola degli aeroporti | Tolto dal testo il riferimento all'ente americano da cui viene la soglia | Resta nel codice e nei documenti |

### Limiti e cose rimaste indietro

- **Il pacchetto di pubblicazione si chiama ancora `usaciv`** e contiene il README originale in inglese con le
  immagini degli Stati Uniti; manca il file `NOTICE`. Il link «codice sorgente» nell'aiuto punta a quel pacchetto.
  È lavoro della Fase 6.
- **Immagine di anteprima** (`og-image.png`): non è più quella degli Stati Uniti, ma una ripresa provvisoria della
  mappa. Quella definitiva si fa in Fase 6.
- **Pagine di sviluppo** (`web/dev/`): ancora in inglese e non pubblicate. Il trailer si adatta in Fase 6.
- **Telefono, punti stretti**: «V. aggiunto» va su due righe a 360 punti; i nomi lunghi nelle tabelle sono troncati
  («Bassano del Gra…»); il riquadro di una meraviglia è alto; il pannello dei consiglieri copre metà mappa.
- **Venezia**: nell'esagono di San Marco la targhetta di Ca' Foscari non trova posto e non viene disegnata; l'icona
  e il riquadro ci sono.
- **Nomi ladini da Wikidata**: alcuni sono dubbi («Unieja» per Venezia). Servono solo alla ricerca e non si vedono
  se non li si cerca.
- **Tione di Trento** resta a un esagono dall'abitato.

### Dopo la chiusura

Filippo ha risposto il 29 novembre: nome e invito al contatto confermati, ruoli dei consiglieri tenuti per ora, link
al repository al posto dello zip, PostHog senza cookie, README in italiano. Le decisioni sono in `CLAUDE.md`.

---

## Fase 4, lenti, Explorer, Almanacco — chiusa il 29 novembre 2026

![La lente del reddito medio dichiarato](images/fase4-lente-reddito.jpg)

Altre viste: [la lente delle alluvioni](images/fase4-lente-alluvioni.jpg),
[la tabella dei comuni nell'Explorer](images/fase4-explorer.jpg),
[le fonti nell'Almanacco](images/fase4-almanacco.jpg),
[Venezia dopo la correzione delle meraviglie](images/fase4-laguna.jpg).

### Cosa è fatto

- **Undici lenti per comune e per esagono**, come deciso (frane e alluvioni separate). Dieci sono nuove e colorano
  gli esagoni con il valore del comune; l'uso del suolo resta nelle tre lenti della Fase 1 (bosco, coltivi,
  edificato). Ognuna è spiegata in parole semplici in `docs/LENTI.md`.
- **Tabella dei comuni** (`counties.json`): gli 842 comuni con popolazione, superficie, rese, i valori delle lenti e
  i conteggi da cui nascono (contribuenti, presenze, residenti esposti). Per città e province i valori si ottengono
  sommando numeratori e denominatori dei comuni, mai facendo la media dei rapporti.
- **Explorer** su tre livelli: comuni, città, province. Colonne, grafico e filtri sono quelli di questa mappa; le
  colonne dell'originale senza fonte non vengono offerte.
- **Almanacco**: per ognuna delle 25 fonti titolo, ente, licenza, a che cosa serve e, per ognuno dei 75 file,
  indirizzo, data di scaricamento, impronta sha256 e dimensione. La pagina delle lenti elenca anno, fonti e
  avvertenza di ciascuna.
- **Tre fonti nuove per le lenti**: redditi IRPEF (MEF), altimetria dei comuni (ISTAT), frane e alluvioni (ISPRA).
- **Correzioni alla Fase 3** decise da Filippo: vedi più sotto.
- **Test**: 304, tutti verdi. `pipeline check`: 92 PASS, 0 WARN, 0 FAIL. 49 viste del sito aperte in un browser senza
  errori. `web/data` pesa 2,3 MB.

Il codice è stato scritto da sottoagenti su Opus; la sessione principale ha pianificato, verificato e fatto i commit.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| Ogni lente ha anno, fonte e avvertenza | **Soddisfatto**: 13 voci su 13 nel file (un controllo automatico lo impone) e nella legenda, anche sul telefono |
| L'Almanacco elenca per ogni fonte indirizzo, data di scaricamento, impronta del file e licenza | **Soddisfatto**: 25 fonti, 75 file, nessuno senza uno dei quattro dati |

### Le lenti

| Lente | Unità | Anno | Fonte | Che cosa non dice |
| --- | --- | --- | --- | --- |
| Densità abitativa | abitanti per km² | 2025 | ISTAT, popolazione e superfici | Dentro un comune i residenti sono distribuiti in modo uniforme |
| Crescita della popolazione | variazione 2019–2025 | 2019–2025 | ISTAT, popolazione | Non distingue nascite, morti e trasferimenti |
| Indice di vecchiaia | anziani ogni 100 giovani | 2025 | ISTAT, popolazione per età | Confronta solo due fasce d'età |
| Reddito medio dichiarato | € per contribuente | 2024 | MEF, dichiarazioni IRPEF | È il reddito dichiarato al fisco, non quello delle famiglie |
| Valore aggiunto per addetto | € per addetto | 2023 | ISTAT, risultati delle imprese | Non è il PIL; vuoti Arsiero e Laghi, oscurati |
| Quota di addetti nella manifattura | quota degli addetti | 2024 | ISTAT, registro delle unità locali | Solo imprese, contate dove si lavora |
| Presenze turistiche per abitante | notti per residente | 2025 | ISTAT, movimento dei clienti | Il 2025 include gli affitti privati; 147 comuni non pubblicati |
| Altitudine media | m s.l.m. | 2021 | ISTAT, altimetria dei comuni | È la media di tutto il territorio, non la quota del paese |
| Residenti in aree a pericolosità da frana | quota dei residenti | 2024 | ISPRA IdroGEO | Residenti del 2021; non sono le frane avvenute |
| Residenti in aree a pericolosità da alluvione | quota dei residenti | 2020 | ISPRA IdroGEO | Residenti del **2011**; scenario di pericolosità media |
| Uso del suolo (bosco, coltivi, edificato) | quota della terra | 2021 | ESA WorldCover | Copertura vista dal satellite, non destinazione d'uso |

Qualche valore, per farsi un'idea: il reddito medio dichiarato va da 13.391 € (Dambel) a 41.554 € (San Vito di
Cadore), con mediana 25.101 €; le presenze per abitante da 0,1 a 902 (Campitello di Fassa); la quota di residenti in
aree a pericolosità da alluvione arriva al 97,9% a Salgareda.

### Riscontri indipendenti

- Reddito medio di Verona, Padova, Venezia e Dambel ricalcolato dalla sessione principale direttamente dal file del
  MEF: coincide.
- Quote di frane e alluvioni di Salgareda, Verona e Moso in Passiria ricalcolate dal file ISPRA: coincidono.
- Reddito medio della provincia di Padova ricalcolato dai suoi comuni: 27.394 €, come nella tabella.
- I residenti distribuiti sugli esagoni dalla lente della densità sommano al totale delle province, senza scarti.

### Correzioni alla Fase 3 (decise da Filippo il 29 novembre)

| Decisione | Che cosa è cambiato |
| --- | --- |
| Tetto di 2 meraviglie per esagono su tutte le regole | Escono Piazza San Marco, Canal Grande, Arena di Verona e cappella degli Scrovegni; entrano i duomi di Padova e di Verona, la Basilica Palladiana e San Zeno. Solo il centro di Venezia ne ha tre (sito UNESCO e due università, che hanno la precedenza) |
| Le icone spostate restano sull'isola | A Venezia nessuna meraviglia compare più in terraferma |
| Soglia minima dei distretti | Un distretto di città ha almeno 250 addetti: da 88 a 71 distretti, nessun soprannome cambia. Non vale per i distretti dei singoli comuni |
| Coordinate dei porti da Wikidata | Stessi due porti, sugli stessi esagoni. La fonte UN/LOCODE è stata tolta |
| Anno dei siti UNESCO dal file ufficiale | **Non applicata come decisa**: vedi sotto |
| Turismo 2025, due lenti per frane e alluvioni | Applicate |

**L'anno dei siti UNESCO.** Le condizioni d'uso di `whc.unesco.org` dicono che ogni ripubblicazione dei suoi dati
richiede un'autorizzazione scritta. Quindi l'elenco ufficiale è usato solo come riscontro e nessun suo dato entra
nel sito. L'anno mostrato è quello di Wikidata, dove coincide con l'elenco ufficiale: otto siti su nove. Per le
Dolomiti i due anni non coincidono e l'anno non è indicato. Un commit intermedio del ramo `fase-4`, pubblico su
GitHub, contiene i nove anni presi dall'elenco: è stato corretto dal commit successivo ma resta nella storia.

### Cosa è `null` e perché

- **Presenze turistiche di 147 comuni**: sotto la soglia di riservatezza, non pubblicati da ISTAT. Sulla mappa sono
  grigi e la legenda li conta («nessun dato»).
- **Valore aggiunto per addetto di Arsiero e Laghi**: oscurato dalla fonte. Per questo è vuoto anche quello della
  città di Schio.
- **Anno di iscrizione delle Dolomiti**: vedi sopra.
- **Nove colonne dell'originale nella tabella dei comuni** (valore delle case, povertà, età mediana, nati
  all'estero, laureati, banda larga, pendolarismo, case di proprietà, assicurazione sanitaria): nessuna fonte in
  questa versione. Restano nel file per rispetto del contratto, vuote, e l'Explorer non le offre.

### Limiti e cose da sapere

- **Densità: la mappa e la tabella usano due superfici.** Sulla mappa i residenti si dividono per la terra
  dell'esagono; nella tabella per la superficie ufficiale del comune, che comprende laguna e laghi. Per Venezia la
  mappa dà circa 1.364 abitanti per km², la tabella 596. La legenda lo dice.
- **Reddito**: diviso per tutti i contribuenti, come nella scheda della fonte. Dividendo solo per chi dichiara un
  reddito verrebbe circa il 2% in più.
- **Comuni piccoli, valori estremi**: Dambel (517 contribuenti) ha il reddito più basso; la crescita più alta è
  +28,7% a Ponte Gardena (251 residenti). Sono valori veri: non c'è una soglia minima di dimensione.
- **Scale dei colori**: vanno dal 2° al 98° percentile degli esagoni. Nella lente delle frane la pianura è tutta
  scura (quasi nessun residente esposto); nell'indice di vecchiaia i pochi comuni oltre 390 hanno lo stesso colore.
- **Tre comuni nati da fusione nel 2024**: per altitudine, frane e alluvioni il valore è ricostruito dai comuni
  fusi con una regola scritta nella lente.
- **Consiglieri**: Conoscenza ora mostra solo la classifica della Scienza; Commercio, Cultura, Militare e Prosperità
  restano nascosti. Da decidere in Fase 5.
- **Venezia**: nell'esagono di San Marco la targhetta di Ca' Foscari copre in parte l'icona di Palazzo Ducale.
- **L'interfaccia è ancora in inglese** («UNITED STATES», «Counties», «Metros», «GDP»). In questa fase sono state
  tolte le affermazioni false rimaste nell'Almanacco e nei consiglieri, compreso un riferimento alle «rese di
  Civilization» che violava la regola 16. I testi sono la Fase 5.

### Dopo la chiusura

Filippo ha risposto il 29 novembre a tutti i punti aperti di questa fase: ha corretto la data delle Dolomiti su
Wikidata (ora l'anno compare), la storia del ramo non si riscrive, reddito e densità restano come sono. Le decisioni
per la Fase 5 sono state prese lo stesso giorno e sono in `CLAUDE.md`.

---

## Fase 3, distretti, meraviglie, infrastrutture — chiusa il 29 novembre 2026

![Pianura veneta con autostrade, ferrovie e meraviglie](images/fase3-mappa.jpg)

Altre viste: [la laguna con le meraviglie di Venezia](images/fase3-laguna.jpg),
[Belluno, «Città dell'occhiale»](images/fase3-belluno.jpg),
[i distretti di Venezia](images/fase3-venezia-distretti.jpg).

### Cosa è fatto

- **Distretti**: 88 distretti in 51 città su 52, dal quoziente di localizzazione degli addetti rispetto all'Italia.
  Ogni città ha un soprannome («Città della concia», «Città dell'occhiale»…), la classe ufficiale ISTAT del suo
  sistema locale come riscontro e le presenze turistiche per abitante. C'è il tipo nuovo «distretto turistico».
  Le regole sono spiegate in `docs/DISTRETTI.md`.
- **Meraviglie**: 40, da quattro regole: 9 siti UNESCO, 10 parchi, 6 università, 15 beni culturali. Ognuna mostra
  nel riquadro la regola che l'ha scelta e la fonte.
- **Infrastrutture**: autostrade (386 collegamenti tra esagoni) e ferrovie principali (294) da OpenStreetMap;
  4 aeroporti e 2 porti da Eurostat.
- **Centrali**: 43 impianti da 10 MW in su con potenza indicata in OpenStreetMap, 5.526 MW in tutto, con il
  riepilogo per provincia nel pannello della provincia.
- **Dieci fonti nuove** scaricate tramite la pipeline; dettagli e riserve in `docs/FONTI.md`.
- **Front end**: interruttori della mappa per strade, ferrovie, porti e aeroporti, meraviglie; riquadri con unità,
  fonte e licenza presi dai file dei dati; distretti nel pannello e nella vista della città; consigliere dell'energia
  di nuovo visibile.
- **Test**: 268, tutti verdi. `pipeline check`: 62 PASS, 0 WARN, 0 FAIL. 24 viste del sito aperte in un browser
  senza errori (mancano solo i file previsti: rotte, militare, comuni).

Il codice è stato scritto da sottoagenti su Opus. La sessione principale ha pianificato, verificato e fatto i commit;
ha corretto di persona un solo carattere, un segnaposto non sostituito nel testo di una regola.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| Le prove di plausibilità di SPEC §6 passano, o ogni scostamento è spiegato | **Soddisfatto con due scostamenti spiegati** (calzatura «sportiva», meccanica di Vicenza): tabella qui sotto |
| Ogni meraviglia cita la regola e la fonte | **Soddisfatto**: 40 su 40 nel file, e il riquadro sulla mappa le mostra |

Prove di plausibilità. QL è il quoziente di localizzazione: 1 vuol dire «come in Italia».

| Attesa di SPEC §6 | Che cosa esce | Esito |
| --- | --- | --- |
| Arzignano: concia | Gruppo ATECO 151 (concia e pelletteria), QL 29,8, 9.493 addetti. «Città della concia» | Passa |
| Montebelluna: calzatura sportiva | Gruppo 152 (calzature), QL 22,1, 4.047 addetti. «Città della calzatura» | Passa, **senza «sportiva»**: la classificazione a tre cifre non distingue la calzatura sportiva, e il gruppo degli articoli sportivi (323) ha 265 addetti |
| Belluno e Cadore: occhialeria | Gruppo 325, che contiene l'occhialeria: Belluno QL 48,3 (6.758 addetti), Pieve di Cadore 54,4 (1.368), Agordo 130,5 (4.349). «Città dell'occhiale» | Passa. Il nome ufficiale del gruppo è «strumenti e forniture mediche e dentistiche»: che siano occhiali lo dice la tabella delle etichette, e lo conferma la classe ISTAT («gioielli, occhiali, strumenti musicali») |
| Vicenza: oreficeria e meccanica | Gruppo 321 (gioielleria), QL 12,8, 2.857 addetti. «Città dell'oro». Meccanica (divisioni 25 e 28): QL 1,57, 11.174 addetti | Oreficeria passa. **La meccanica si vede nei numeri ma non ha un distretto suo**: sta dentro la zona industriale |
| Venezia: turismo e porto | Distretto turistico (QL 1,5; 25,5 presenze per abitante) e porto (QL 10,2; 5.775 addetti) | Passa. Il distretto «porto» conta il trasporto per acqua: a Venezia sono soprattutto passeggeri in laguna (4.824 addetti). Le merci del porto stanno nello strato dei porti: 28,5 milioni di tonnellate |
| Valli dolomitiche: turismo | I sistemi locali che ISTAT classifica come turistici nelle province di Bolzano, Trento e Belluno: 14 su 14 hanno il distretto turistico | Passa |
| Sponda del Garda: turismo | Lazise, Malcesine e Arco: 3 su 3 | Passa |

Un riscontro in più: tutti i 17 sistemi locali che ISTAT classifica come «turistici» hanno il nostro distretto
turistico; noi ne troviamo altri 9 (tra cui Venezia, Bolzano, Lazise, Arco).

### Le meraviglie

| Regola | Quante | Quali | Fonte |
| --- | --- | --- | --- |
| Siti UNESCO nelle due regioni, uno per sito | 9 | Venezia e la laguna, Vicenza e le ville palladiane, Verona, Orto botanico di Padova, Dolomiti, siti palafitticoli, opere di difesa veneziane, Colline del Prosecco, affreschi di Padova | Wikidata |
| I parchi nazionali e naturali più estesi | 10 su 16 | Stelvio, Adamello Brenta, Gruppo di Tessa, Vedrette di Ries-Aurina, Fanes-Sennes-Braies, Paneveggio-Pale di San Martino, Colli Euganei, Dolomiti Bellunesi, Delta del Po, Dolomiti di Sesto | Elenco ufficiale delle aree protette, 2010 |
| Università, per iscritti 2024/2025 | 6 | Padova 72.543, Verona 26.322, Ca' Foscari 18.941, Trento 16.923, Iuav 4.821, Bolzano 3.422 | Ministero dell'Università |
| Beni culturali con più pagine nei progetti Wikimedia, al più 2 per esagono | 15 | San Marco, Palazzo Ducale, Piazza San Marco, Canal Grande, la Salute, Arena di Verona, basilica del Santo, cappella degli Scrovegni, il Redentore, Teatro Olimpico, Ponte della Libertà, Ponte Pietra, Osservatorio di Asiago, cattedrale di San Vigilio a Trento, Palazzo Chiericati | Wikidata |

### Infrastrutture e centrali

| Elemento | Risultato |
| --- | --- |
| Aeroporti, passeggeri 2025 | Venezia 11.836.223, Verona 4.008.002, Treviso 3.198.306. Bolzano sulla mappa senza passeggeri, con la nota che la serie Eurostat si ferma al 2012 |
| Porti, merci 2025 | Venezia 28.488.000 t, Chioggia 1.005.000 t |
| Centrali sulla mappa | 33 idroelettriche (2.557 MW), 4 a gas (1.507), 1 a carbone (976), 2 di pompaggio (388), 1 solare (70), 1 a biomasse (17), 1 termovalorizzatore (11) |
| Riscontro delle centrali | La banca dati europea JRC (2019) ne ha 76 sopra i 10 MW nelle due regioni, la mappa 43; 29 coincidono entro 3 km |

### Cosa è `null` e perché

- **Anno di iscrizione dei siti UNESCO**: quello di Wikidata è dubbio per le Dolomiti e l'elenco ufficiale dell'UNESCO
  respinge la pipeline. Nessun anno mostrato.
- **Passeggeri di Bolzano**: Eurostat non li pubblica dopo il 2012.
- **Merci degli aeroporti; traffico nazionale ed estero dei porti**: le tabelle scaricate non li danno.
- **Retribuzioni e variazione annua dei distretti**: l'originale le aveva, la nostra fonte no. Nascoste.
- **Presenze turistiche di 147 comuni**: sotto la soglia di riservatezza, ISTAT non li pubblica. In 27 città il dato
  è un minimo e porta il segno «≥».
- **Centrali senza potenza in OpenStreetMap**: 458 su 534. Non compaiono, e la mappa dice che il conto non è la
  potenza installata.

### Limiti e cose da sapere

- **Venezia è affollata.** Nove meraviglie cadono su tre esagoni del centro storico. Il motore non disegna
  meraviglie sulla tessera di una città e le sposta sull'esagono libero più vicino: cinque finiscono in terraferma,
  così Piazza San Marco e il Canal Grande compaiono verso Mestre (vedi la schermata della laguna). Il riquadro dice
  che sono spostate, ma l'effetto è strano. Padova e Verona hanno lo stesso problema in piccolo. Decisione 1.
- **Soprannomi usciti dalla regola**: Verona è «Città della carne» (lavorazione delle carni, QL 5,6), Treviso e
  Conegliano «Città degli elettrodomestici», Vicenza e Bassano «Città dell'oro». 24 città sono «Città turistica».
  Egna non ha distretti né soprannome: nessun gruppo supera le soglie. Decisione 2.
- **Distretti minuscoli.** Le soglie copiate dall'originale ammettono un distretto con l'1% degli addetti della
  città: 15 distretti hanno meno di 200 addetti (Malcesine, svago: 30 addetti). Decisione 3.
- **Distretti che mancano per come è fatta la fonte.** Il registro delle imprese non conta università statali,
  scuole, ospedali pubblici e pubblica amministrazione: il «campus» esce solo a Padova e Trento, il distretto dei
  teatri in nessuna città, quelli del governo e militare sono stati tolti.
- **Turismo 2025**: usato l'ultimo anno, che include gli affitti privati e non è confrontabile con gli anni prima.
  L'avvertenza di ISTAT è mostrata accanto al numero. Decisione 6.
- **Coordinate dei porti da UN/LOCODE**: licenza dei dati non chiara e file non fissato a una versione. Decisione 4.
- **Classe degli aeroporti**: la regola è quella americana dell'originale (quota dei passeggeri nazionali); qui dà
  «grande» a tutti e tre e non dice molto.
- **Dolomiti Bellunesi**: l'elenco ufficiale dà 150 km² da decreto e 310 km² misurati sul perimetro. Si usa il
  decreto, come scritto in `docs/FONTI.md`: il parco è ottavo; con la superficie misurata sarebbe tra i primi cinque.
- **Stelvio**: la mappa mostra solo la parte nelle due regioni (122 esagoni; altri 95 sono in Lombardia).
- **Posizioni indicative**: il porto di Venezia cade nel centro storico, non a Marghera; le università stanno nel
  centro del comune della sede; la centrale di Ponti sul Mincio (Lombardia) cade su un esagono veronese.
- **Fusina** risulta a carbone perché è il primo combustibile indicato in OpenStreetMap.
- **Tre aeroporti fuori**: Verona-Boscomantico (serie Eurostat troppo vecchia), Trento e Padova (assenti da Eurostat).
- **Consiglieri**: torna Energia. Commercio e Cultura restano nascosti: sono costruiti su dati americani.
- **L'interfaccia è ancora in inglese**: «UNITED STATES», «Roads», «GDP», «metro». In questa fase sono state tolte
  solo le affermazioni false (tonnellate americane, fonti federali, «aeroporto solo merci»). I testi sono la Fase 5.
- **Vecchi difetti che restano**: Tione di Trento a un esagono dall'abitato; tre soli banner nella vista iniziale
  sul telefono.

### Dopo la chiusura

Filippo ha deciso il 29 novembre su tutti i punti aperti di questa fase: le correzioni sono descritte nel resoconto
della Fase 4, in cima a questo documento. Dopo quelle correzioni i distretti sono 71 e le meraviglie di Venezia e
di Verona sono cambiate; i numeri qui sopra sono quelli alla chiusura della Fase 3.

---

## Fase 2, città ed economia — chiusa il 28 novembre 2026

![La mappa con le città](images/fase2-mappa.jpg)

Altre due viste: [pianura veneta e laguna](images/fase2-pianura.jpg), [Verona con il pannello della città](images/fase2-verona.jpg).

### Cosa è fatto

- **52 città**: i sistemi locali del lavoro (SLL 2021) con il comune centrale nelle due regioni. Ognuna ha banner,
  popolazione 2019–2025, cinque rese, addetti per settore, elenco dei comuni membri e impronta sugli esagoni.
- **9 province e il riepilogo del Nord-Est** con le stesse cifre.
- **Comuni riportati ai confini 2026** prima di ogni somma: 863 codici del 2019 sugli 842 attuali, solo fusioni.
- **Residenti sugli esagoni** dalla griglia ISTAT a 1 km del censimento 2021: 5.876.746 persone su 4.192 esagoni.
- **Sei fonti nuove** scaricate tramite la pipeline: composizione dei SLL e raccordo dei codici, popolazione per età,
  griglia di popolazione, valore aggiunto delle imprese, addetti per settore, occupati residenti.
- **Front end**: grafica delle città in scala (Padova, Venezia e Verona usano la grafica delle grandi città),
  tessere abitate dove vive la gente, euro e numeri all'italiana, pannello della città con i comuni membri, campi
  senza fonte nascosti invece che vuoti.
- **Test**: 151, tutti verdi. `pipeline check`: 42 PASS, 0 WARN, 0 FAIL.
- `docs/RESE.md` spiega in parole semplici che cosa conta ogni resa.

Il codice di questa fase è stato scritto da sottoagenti su Opus; la sessione principale ha pianificato, verificato e
fatto i commit, come chiesto da Filippo.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| La popolazione sommata per provincia coincide con il totale ISTAT | **Soddisfatto**: in tutte e 9 le province, e in tutti gli anni 2019–2025. Totale 2025: 5.939.724 |
| L'oro sommato per provincia coincide con il totale provinciale della stessa fonte | **Soddisfatto**: a Vicenza lo scarto sono i due comuni oscurati; nelle altre otto province sta entro l'arrotondamento della fonte, tolleranza approvata da Filippo il 29 novembre |
| I primi dieci SLL per popolazione sono plausibili | **Da giudicare a occhio**: Padova 636.092, Venezia 611.627, Verona 604.988, Treviso 318.883, Vicenza 292.485, Trento 221.965, Bassano del Grappa 210.869, Arzignano 207.901, Bolzano 190.339, Conegliano 163.896 |
| Nessuna città ha rese mancanti senza una nota | **Soddisfatto**: nessuna resa mancante. Schio ha l'oro incompleto, segnalato con «≥» |

Oro per provincia: totale pubblicato da ISTAT meno somma dei comuni.

| Provincia | Scarto | Spiegazione |
| --- | --- | --- |
| Vicenza | +74.442.000 € | Arsiero e Laghi, oscurati da ISTAT e lasciati `null` |
| Bolzano, Trento, Verona, Belluno, Treviso, Venezia, Padova, Rovigo | Da −5.000 € a +4.000 € | Arrotondamento della fonte, che pubblica migliaia di euro |

L'accordo con Filippo diceva «scarto spiegato per intero dai comuni oscurati». Nelle otto province senza comuni
oscurati lo scarto non è zero: è di qualche migliaio di euro su miliardi. Il controllo automatico lo accetta fino a
500 € per comune, cioè metà dell'unità in cui la fonte pubblica. Filippo ha approvato questa tolleranza il 29 novembre.

Arzignano davanti a Bolzano può sorprendere: il SLL di Arzignano ha 32 comuni, quello di Bolzano 16. È la
composizione ufficiale ISTAT.

### Riscontri indipendenti

- Popolazione e rese di tutte le 52 città sono state ricalcolate da zero dalla sessione principale, con un secondo
  programma, e coincidono.
- ISTAT pubblica anche il valore aggiunto per SLL. Per i 49 SLL interamente dentro le due regioni la somma dei comuni
  dà quel totale, entro l'arrotondamento; l'unico scarto è Schio, per i due comuni oscurati.
- Città più i 17 comuni di SLL con centro fuori regione: 5.880.113 + 59.611 = 5.939.724, il totale delle province.

### Le cifre del Nord-Est

| Voce | Valore | Anno | Fonte |
| --- | --- | --- | --- |
| Popolazione | 5.939.724 | 2025 | ISTAT, popolazione residente |
| Crescita | −0,32% | 2019–2025 | Idem |
| Cibo | 98.999 occupati residenti in agricoltura | 2021 | Censimento permanente |
| Produzione | 821.982 addetti | 2024 | Registro delle unità locali |
| Scienza | 220.817 addetti | 2024 | Idem |
| Cultura | 21.378 addetti | 2024 | Idem |
| Oro | 139,56 miliardi di euro | 2023 | Risultati economici delle imprese |

### Scelte fatte in questa fase, da conoscere

| Tema | Scelta | Perché |
| --- | --- | --- |
| Esagoni d'acqua abitati | Un esagono dentro le regioni con almeno 3.000 residenti è terra anche se l'acqua prevale | Chioggia, il Lido, Giudecca e Castello erano acqua. Con 2.000 diventava terra anche Murano, ma la prova «Venezia circondata da acqua» falliva: ho alzato la soglia, non toccato la prova |
| Tessere urbane | Urbano se almeno 1.500 residenti per km² (soglia Eurostat dei centri urbani), **oppure** se l'edificato è l'uso del suolo più esteso | La sola regola dei residenti di SPEC §5 disegnava Porto Marghera come prato e toglieva le città fuori regione. 141 esagoni urbani nelle due regioni: 80 per densità, 61 per edificato |
| Tessere abitate (solo disegno) | Un esagono con almeno 4.000 residenti ha una sua tessera di paese o città | Con soglie più basse mezza provincia di Padova diventava un paese solo |
| Posizione del banner | Nel centro del comune centrale: dal punto che Wikidata indica per il comune, l'esagono più popolato del comune entro un esagono di distanza | Deciso da Filippo il 29 novembre: con la regola di prima (esagono più popolato del comune) il banner di Venezia cadeva su Mestre. Vedi «Dopo la chiusura» |
| Scala della grafica | `pop_scale` 8,3: la terza città (Verona) raggiunge la soglia delle grandi città | SPEC §5, regola 4 |
| Commercio | Chiave nuova `trade` per la sezione G | Ingrosso e dettaglio non si separano come nell'originale |
| Oro delle province | Il totale pubblicato da ISTAT, non la somma dei comuni | È la cifra completa; la somma dei comuni resta nel file per il controllo |

### Cosa è `null` e perché

- **Valore aggiunto di Arsiero e Laghi**: oscurato dalla fonte. L'oro di Schio è la somma degli altri comuni.
- **Reddito, affitto, valore delle case, disoccupazione, incidenza dell'affitto**: nessuna fonte comunale in questa
  versione. Il reddito dichiarato (MEF) arriva come lente in Fase 4.
- **Valore aggiunto per settore**: la fonte lo dà per comune solo come industria e servizi.
- **Vista città**: professioni, spostamenti, titolo di studio e origine sono vuoti; c'è solo l'età, come deciso.
- **Addetti pubblici**: il registro delle imprese non copre scuola e sanità pubbliche né la pubblica amministrazione.

### Limiti e cose rimaste indietro

- **L'interfaccia è ancora in inglese** e in più punti parla degli Stati Uniti («UNITED STATES», «State», «FIPS»,
  «U.S. share»). I numeri sono già in euro e in formato italiano; i testi sono la Fase 5.
- **Vista città affollata**: ogni esagono dell'impronta mostra i suoi residenti, compresi molti «≈0» in montagna.
- **Classifiche dell'oro**: Schio vi compare senza il «≥» che ha nel pannello.
- **Telefono**: nella vista iniziale entrano solo tre banner, e quello di Verona tocca il nome della provincia.
- **Etichetta «Produzione»** nelle cinque caselle delle rese: è appena più larga della casella.
- **Pagine di sviluppo** (`web/dev/`): non applicano la scala della grafica. Servono in Fase 6 per il trailer.
- **Consiglieri**: restano Economia, Persone, Conoscenza, Territorio ed Explorer, funzionanti ma con testi americani;
  gli altri sono nascosti finché mancano i loro dati.
- **Cinque file opzionali mancanti** (risorse, infrastrutture, meraviglie, rotte, militare): il sito funziona; i
  primi tre tornano in Fase 3.
- Il front end è cambiato più del previsto: 36 file, circa 430 righe, quasi tutte per i formati dei numeri e per
  nascondere ciò che non ha dati.
- Durante la fase il container è stato riavviato una volta; non si è perso nulla.

### Dopo la chiusura: banner nel centro storico (29 novembre 2026)

Filippo ha scelto di mettere i banner nel centro storico. Fatto, da due sottoagenti Opus, e verificato:

- **Fonte nuova**: coordinate dei comuni da Wikidata (CC0), scaricate tramite la pipeline. Tutti gli 842 comuni le
  hanno. Ha risposto la copia pubblica QLever: il servizio ufficiale ha restituito un file troncato, che la pipeline
  ora riconosce e scarta. Con le coordinate arrivano anche i nomi in tedesco e in ladino (806 comuni li hanno tutti e
  tre), che serviranno alla ricerca in Fase 5.
- **Regola**: si parte dal punto di Wikidata del comune centrale e, tra il suo esagono e i sei vicini, si sceglie
  quello del comune con più residenti. Il raggio di un esagono serve perché alcune coordinate sono arrotondate al
  centesimo di grado o cadono fuori dall'abitato.
- **Risultato**: 34 banner stanno sull'esagono del punto, 18 su un vicino più popolato, nessuno ha avuto bisogno
  di ripieghi. **Venezia sta sull'isola in laguna** (31.150 residenti nell'esagono, 4 esagoni vicini su 6 sono acqua),
  e un controllo automatico lo verifica. Rispetto alla regola di prima cambiano 8 banner: Venezia, Castelrotto, Tione,
  Cavalese, Malles, Vipiteno, Malé, Pieve di Soligo.
- **Targhette sovrapposte**: spostandosi, il banner di Venezia finiva dietro quello di Padova nella vista iniziale e
  il motore lo scartava. Ora una targhetta che si sovrappone prova altre cinque posizioni (sotto la città, di lato)
  prima di sparire, con la punta sempre sull'esagono della città. Nella vista iniziale compaiono Padova, Venezia,
  Verona, Treviso e Vicenza.
- `pipeline check`: 43 PASS, 0 FAIL. Test: 169, tutti verdi.

Difetti che restano:

- **Tione di Trento**: il punto di Wikidata cade circa 3 km a sud del paese, oltre il raggio della correzione. Il
  banner sta a un esagono dall'abitato, su un esagono assegnato al comune vicino (Borgo Lares). Correggerlo vorrebbe
  dire scegliere la posizione a mano.
- **Telefono**: nella vista iniziale restano tre banner (Padova, Treviso, Vicenza). Venezia e Verona non entrano:
  ogni posizione si sovrappone a un'altra targhetta o esce dallo schermo. Servirebbe una targhetta più corta.
- **Nomi delle province**: le targhette evitano le altre targhette ma non i nomi delle province, come nell'originale.

Le decisioni ancora aperte sono elencate nel resoconto della Fase 3, in cima a questo documento.

### Decisioni già prese

Il 29 novembre 2026, dopo la Fase 2:

- **Centrali**: fonte OpenStreetMap, con la dicitura «impianti con potenza indicata in OpenStreetMap»; la banca
  dati europea JRC (2019) serve da riscontro.
- **Siti UNESCO seriali**: una meraviglia per sito.
- **Tolleranza sull'oro**: approvata. Uno scarto entro l'arrotondamento della fonte (500 € per comune) vale come
  coincidenza. Il criterio dell'oro della Fase 2 è quindi soddisfatto in tutte e nove le province.
- **Banner nel centro storico**: il banner di una città sta nel punto che Wikidata indica per il comune centrale,
  non sull'esagono più popolato. Vedi «Dopo la chiusura» qui sotto.
- **Murano resta acqua**: la soglia degli esagoni d'acqua abitati resta a 3.000 residenti.
- **Tessere urbane**: approvata la regola «almeno 1.500 residenti per km², oppure edificato più esteso».

Il 28 novembre 2026:

- Rese: Produzione, Scienza e Cultura dagli addetti nel luogo di lavoro (2024); Cibo dagli occupati residenti in
  agricoltura (2021). Deroga a SPEC §6, approvata.
- Vista città: solo la riga dell'età nella versione 1. Approvato.
- Aspetto del mondo della Fase 1: approvato.
- Griglia di popolazione: file ISTAT al posto di Eurostat. Approvato.
- OpenStreetMap: prima l'istanza principale, poi VK Maps; il manifest registra quale ha risposto.
- Territorio (Veneto + Trentino-Alto Adige) ed esagoni (1,5 km): confermati.
- Divisione del lavoro: il codice lo scrivono sottoagenti su Opus; la sessione principale pianifica e verifica.

---

## Fase 1, mondo — chiusa il 28 novembre 2026

![La mappa delle due regioni](images/fase1-mappa.jpg)

Altre due viste: [laguna di Venezia e pianura](images/fase1-laguna.jpg), [lago di Garda e Lessinia](images/fase1-garda.jpg).

### Cosa è fatto

- **Mondo nuovo** (`web/data/world.json`): griglia di 95 × 128 esagoni di raggio 1,5 km, 5.318 esagoni di terra nelle
  due regioni, 9 province, 842 comuni, 28 fiumi. Terra fuori regione sotto la nebbia, con rilievo e uso del suolo veri.
- **Cinque fonti scaricate tramite la pipeline**: confini ISTAT 2026, nomi e superfici ufficiali (Situas), rilievo
  Copernicus (16 tessere), uso del suolo ESA WorldCover (4 tessere, lette ai 10 m pieni), fiumi OpenStreetMap.
- **Nessuna dipendenza nuova**: proiezione UTM 32N, lettore di shapefile e lettore GeoTIFF scritti a mano in
  `pipeline/core/`. La proiezione coincide al millimetro con la libreria di riferimento PROJ.
- **Moduli americani rimossi**: i 25 moduli di fonti e 10 builder, con i loro 10 file di test e i dati americani
  in `web/data`. Restano nella storia di git (primo commit) come modello per le fasi successive.
- **Quattro builder riscritti in forma ridotta** perché il sito si apra e il controllo giri: province (nomi, regione, superficie, quote di uso
  del suolo), tre lenti del suolo (bosco, coltivi e prati, edificato), elenco delle città vuoto, riepilogo generale
  con tutte le cifre `null`.
- **Front end**: circa 25 righe cambiate in 5 file, per rendere proporzionali alla dimensione dell'esagono i limiti
  di zoom, la nebbia ai bordi, i nomi delle province, la larghezza dei fiumi e il mosaico dei campi.
- **Test**: 80, tutti verdi. 17 sono nuovi: conversione di coordinate, lettori di file, assegnazione dei pixel agli
  esagoni, regole di rilievo e uso del suolo, prove di plausibilità.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| Passano le prove di plausibilità di SPEC §4 | **Soddisfatto, con una prova riformulata** (la seconda riga sotto) |
| La mappa si apre e mostra Alpi, pianura, laguna e Garda riconoscibili | **Soddisfatto.** Vedi le tre immagini; funziona anche a larghezza di telefono |

| Prova di SPEC §4 | Risultato |
| --- | --- |
| Esagoni di terra tra 5.000 e 6.000 | **Passa**: 5.318 |
| Superficie per provincia entro il 2% da quella ISTAT | **Passa**: scarto massimo +1,15% (Padova). Si contano gli esagoni dentro il confine provinciale, acqua compresa, perché la superficie ISTAT comprende laguna e lago |
| Esagoni più alti in Ortles-Cevedale e Marmolada | **Passa in parte, come scritta.** L'esagono più alto (3.867 m) è l'Ortles. Ma dopo l'Ortles-Cevedale gli esagoni più alti sono nelle Alpi Venoste (Palla Bianca), non sulla Marmolada, che è più bassa. La prova automatica verifica quindi due cose vere: l'esagono più alto è nel comune di Stelvio; l'esagono della Marmolada supera i 3.200 m (3.296) ed è il più alto nel raggio di 30 km |
| Esagoni sotto i 5 m nel Polesine e lungo la laguna | **Passa**: Venezia 269, Rovigo 200, Padova 87, Treviso 23; nessuno altrove |
| Ghiaccio solo sopra i 2.500 m circa | **Passa**: 71 esagoni di ghiaccio, tutti con la cima sopra i 2.900 m. Due hanno quota *media* sotto i 2.500 m (2.324 e 2.429) |
| Centro di Venezia terra circondata da acqua | **Passa**: 6 esagoni vicini su 6 sono acqua |
| Sirmione e sponda bresciana senza dati | **Passa** |

`pipeline check`: 21 PASS, 0 WARN, **1 FAIL atteso** («cities.json: expected a non-empty list»). Le città arrivano
con la Fase 2; non ho allentato il controllo per farlo passare.

### Scelte fatte in questa fase, da conoscere

| Tema | Scelta | Perché |
| --- | --- | --- |
| Terra e acqua | Dall'uso del suolo (acqua se almeno metà dei pixel dell'esagono lo sono), non dai confini | I confini ISTAT comprendono la laguna e la sponda veneta del Garda |
| Lago o mare | Lago se la quota minima dell'esagono è almeno 3 m | Mare e laguna stanno a quota 0 nel modello del rilievo |
| Costa o mare aperto | Costa entro 4 esagoni dalla terra | Non usiamo dati di profondità |
| Rilievo | Collina da 30 m di deviazione standard delle quote, montagna da 150 m o da 1.900 m di quota media, alta montagna da 2.300 m | Soglie tarate sulla distribuzione reale; quelle dell'originale valevano per esagoni di 25 km. Risultato: 36% pianura, 15% collina, 42% montagna, 6% alta montagna |
| Tipo di bosco | Latifoglie sotto gli 800 m, misto fino a 1.200 m, conifere sopra | WorldCover ha una sola classe di bosco. **È una scelta di disegno, non un dato**: lo dice la nota in `world.json` |
| Prati | La classe «grassland» è disegnata come prati e pascoli, non come prateria | In questo territorio sono prati da sfalcio e alpeggi |
| Fiumi | Aste principali di OpenStreetMap con almeno 40 km nelle due regioni o lungo il confine | Ne escono 28, compresi i sei di SPEC §4. Si toglie il prefisso «Fiume» dai nomi |
| Natural Earth | Non più usata | Non serve più a nulla: vedi `FONTI.md` |

### Limiti e cose rimaste indietro

- **16 comuni non hanno un esagono proprio**, perché sono più piccoli di un esagono: Caines, Cermes, Cortina sulla
  strada del vino, Plaus, Bieno, Carzano, Cavareno, Drena, Nogaredo, Nomi, Samone, Concamarise, Pianezze, Zermeghedo,
  Zoppè di Cadore, Portobuffolè. Tutti e 842 sono comunque toccati da almeno un punto di campionamento, quindi
  nelle lenti (Fase 4) i loro dati non andranno persi.
- **Chioggia e il Lido di Venezia cadono su esagoni d'acqua**: sono strisce di terra più strette di mezzo esagono.
  Il banner di Chioggia, in Fase 2, andrà sull'esagono di terra più vicino.
- **Le tessere urbane** seguono ancora l'edificato di WorldCover (almeno il 30% dell'esagono). La regola sui
  residenti per esagono di SPEC §5 arriva con la Fase 2.
- **I nomi dei territori confinanti** (SPEC §4: «solo etichetta e terreno») non sono disegnati: il terreno c'è,
  l'etichetta no. L'originale non ha etichette per i vicini; è una piccola aggiunta al front end, da fare in Fase 5.
- **L'interfaccia è ancora in inglese e parla degli Stati Uniti** (titolo, barra in alto, Almanacco): è la Fase 5.
- **Il browser segnala cinque file mancanti** (risorse, infrastrutture, militare, meraviglie, rotte): sono file
  opzionali, il sito funziona, e tornano nelle Fasi 3 e 4 (il militare no).
- **Una prova dell'originale è stata tolta** dal controllo dei dati: distingueva gli zeri pubblicati dai buchi usando
  una tabella del censimento americano. La riscrivo sulle fonti italiane in Fase 2.
- **La costruzione del mondo richiede circa 4 minuti**, quasi tutti per leggere 1,2 miliardi di pixel di uso del
  suolo in Python puro. Si fa una volta: le costruzioni successive la saltano se nulla è cambiato.
- OpenStreetMap è stato scaricato da VK Maps: l'istanza principale non ha risposto nemmeno questa volta.
- Il nome del pacchetto (`usaciv` in `pyproject.toml` e nel comando `package`) cambia con il nome pubblico.

---

## Fase 0, ricognizione — chiusa e approvata il 28 novembre 2026

### Cosa è fatto

- Sorgente originale `usaciv-source.zip` scaricato e importato intatto come primo commit.
- `SPEC.md`, `CLAUDE.md` (con le regole di SPEC §9) e `NOTICE` aggiunti.
- `docs/PIANO.md`: destino di ognuna delle 31 fonti e dei 14 builder dell'originale; differenze tra il sorgente
  reale e SPEC §3.
- `docs/FONTI.md`: una scheda per ognuna delle 23 fonti di SPEC §7, con indirizzo esatto, formato, anno, licenza
  ed esito del download di prova.
- Nessun codice della pipeline scritto, `web/` non toccato.

### Criteri di chiusura

| Criterio (SPEC §8) | Esito |
| --- | --- |
| L'originale gira in locale | **Soddisfatto.** La mappa si apre nel browser senza errori |
| I suoi test passano | **Soddisfatto.** 176 test verdi; `pipeline check` 51 PASS, 1 WARN (dell'originale), 0 FAIL |
| Ogni fonte ha un esito | **Soddisfatto.** 12 OK, 10 OK con riserve, 1 fallita |
| Le fonti fallite hanno una riserva proposta | **Soddisfatto.** F15 (iscritti per ateneo): riserva verificata. Anche il riscontro GSE di F16 è fallito: sostituito dalla banca dati europea JRC |

### Cosa non è stato verificato

- Tre siti non rispondono da questo ambiente cloud: `overpass-api.de` (OpenStreetMap), `dati-ustat.mur.gov.it`
  (MUR), `sdi.eea.europa.eu` (aree protette europee). Non si sa se è un blocco loro o un limite della rete di qui.
- Il file CSV del MUR con gli iscritti per ateneo: indirizzo letto in un catalogo, mai scaricato.
- Delle quattro tessere di uso del suolo, una è stata scaricata per intero; delle sedici di rilievo, due. Delle
  altre sono state lette solo le intestazioni, identiche.
- Il limite di 5 richieste al minuto dell'API ISTAT è letto sulla pagina ufficiale, non messo alla prova.
- Se i dati 2024 sugli addetti (F06) siano definitivi o provvisori.
- Una fonte per i nomi in ladino dei comuni: né ISTAT né l'Open Data Hub hanno un campo dedicato.

### Scostamenti da SPEC emersi

| Punto di SPEC | Cosa dice | Cosa si è trovato |
| --- | --- | --- |
| §6, rese | Occupati residenti per settore, per comune (F07) | F07 ha solo 6 macro-settori e solo il 2021: Scienza e Cultura non si ricavano |
| §7, F05 | Anno 2023, stima anticipata 2024 | Solo 2023 |
| §7, F09 | Presenze per comune | 126 comuni su 842 senza dato nel 2024, 147 nel 2025; il 2025 non è confrontabile con gli anni prima |
| §7, F16 | GSE Atlaimpianti come riscontro | Non scaricabile e vietato dai termini d'uso |
| §7, F21 | Griglia Eurostat | ISTAT pubblica la stessa griglia per l'Italia in un file 150 volte più piccolo |
| §4, fiumi | Natural Earth se basta | Non basta: mancano Brenta, Isarco e Tagliamento |
| §4, laguna | — | Natural Earth disegna la laguna di Venezia come mare aperto: serve un'altra fonte per l'acqua |
| §3, `geo.py` | Cambia solo la proiezione | Servono anche i lettori di shapefile e GeoTIFF, scritti a mano |
| §3, comandi | `pipeline catalog` | Non esiste: è `pipeline build catalog` |
| §5, stringhe | Un unico file di stringhe | Nell'originale i testi sono sparsi in circa settanta moduli |
| §5, comuni | Confini al 1° gennaio 2026 | Confermato: 842 comuni. Dal 21/02/2026 sono 841 (fusione Castegnero Nanto): la mappa resta a 842 |

### Cosa sarà `null`, per quanto si sa ora

- Valore aggiunto (oro) di Arsiero e Laghi: oscurato dalla fonte.
- Presenze turistiche di 147 comuni (anno 2025): sotto la soglia di riservatezza, la fonte non li riporta.
- Passeggeri dell'aeroporto di Bolzano: Eurostat non li pubblica dal 2012.
- Affitto mediano, valore delle case, incidenza dell'affitto nei pannelli: nessuna fonte comunale aperta.
- Scienza e Cultura, se si sceglie di restare sugli occupati residenti (decisione 1).
