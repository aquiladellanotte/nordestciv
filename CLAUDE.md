# nordestciv — istruzioni per Claude Code

Fork di [usaciv](https://karpathy.ai/usaciv/) di Andrej Karpathy (MIT), adattato a Veneto e Trentino-Alto Adige.

**`SPEC.md` è la fonte di verità.** Leggilo per intero prima di lavorare. Se trovi un conflitto tra `SPEC.md` e il
sorgente originale, fermati e chiedi a Filippo.

## Dove guardare

| File | Cosa contiene |
| --- | --- |
| `SPEC.md` | Obiettivo, decisioni, unità di gioco, fonti, fasi, regole |
| `docs/STATO.md` | Resoconto dell'ultima fase: cosa è fatto, cosa è `null`, decisioni aperte |
| `docs/PIANO.md` | Per ogni fonte e builder dell'originale: cosa lo sostituisce o perché si elimina |
| `docs/FONTI.md` | Per ogni fonte: indirizzo esatto, formato, anno, licenza, esito del download di prova |
| `docs/DATA_CONTRACTS.md` | La forma di ogni file in `web/data/`: è la legge, insieme a `pipeline/check.py` |
| `docs/RESE.md`, `docs/DISTRETTI.md`, `docs/LENTI.md` | Le regole di rese, distretti e lenti, in parole semplici |
| `README.md` | Presentazione del progetto, avvio rapido, architettura |
| `docs/VERIFICA.md`, `lancio/` | La verifica a campione e i materiali di lancio (Fase 6) |

## Come si lavora

- Una fase per volta (SPEC §8). Ogni fase si chiude con un commit, `docs/STATO.md` aggiornato e i criteri soddisfatti.
- Dopo la Fase 0 e prima del rilascio ci si ferma e si aspetta l'approvazione di Filippo.
- Documenti in `docs/` in italiano. Codice, commenti e messaggi di commit in inglese.
- Divisione del lavoro chiesta da Filippo: il codice lo scrivono sottoagenti su Opus (`model: "opus"`); la sessione
  principale pianifica, scrive gli incarichi, verifica i risultati (test, numeri, diff) e fa i commit.

## Comandi

Python 3.11+ gestito da `uv`, **sola libreria standard**. Front end: moduli ES e Canvas 2D, senza npm né build.

```bash
uv run --frozen python -m pipeline serve          # http://127.0.0.1:8765
uv run --frozen python -m pipeline list           # fonti e builder in ordine di costruzione
uv run --frozen python -m pipeline fetch|process|build [nomi]
uv run --frozen python -m pipeline all --offline  # tutto, usando solo la cache
uv run --frozen python -m pipeline check          # esce con 1 se c'è un FAIL
uv run --frozen python -m pipeline build catalog  # scrive web/data/sources.json
uv run --frozen python -m pipeline package        # pacchetto per la pubblicazione (senza web/dev/)
uv run --frozen python -m unittest discover -s tests
```

`--frozen` evita che `uv` riscriva `uv.lock` (le versioni recenti ne cambiano il formato).

## Regole (SPEC §9)

Valgono in ogni fase e prevalgono sulla fretta di finire: il valore del prodotto è che ogni numero sia tracciabile.

### Dati

1. Ogni numero mostrato risale a un file in `data/raw/` scaricato tramite `pipeline/core/fetch.py`, con indirizzo,
   data e impronta nel manifest di provenienza. Niente download fuori da quel meccanismo.
2. Nessun valore inventato, stimato a occhio o preso dalla memoria del modello. Se un dato manca, il campo è `null`
   e l'interfaccia lo dice.
3. Una stima è ammessa solo se è una regola scritta, applicata a tutti e spiegata nell'Almanacco (esempio: ripartire
   un totale provinciale in proporzione agli addetti).
4. I valori oscurati dalla fonte per riservatezza statistica restano `null`; non si ricostruiscono per differenza.
5. Se una fonte non risponde o ha cambiato formato, non la si sostituisce in silenzio: si annota in `docs/FONTI.md`,
   si usa la riserva prevista e lo si segnala nel resoconto di fase.
6. `web/data/` si genera solo dalla pipeline. Mai modifiche a mano ai file prodotti.
7. Solo statistiche aggregate. Nessun dato su singole persone o singole imprese, nessuna raccolta da pagine che
   richiedono login.

### Codice

8. Prima di scrivere un modulo nuovo, leggere il modulo dell'originale che fa la stessa cosa e seguirne forma, nomi
   e stile.
9. La forma dei file in `web/data/` resta quella del contratto. Se una deroga è inevitabile, si aggiornano insieme
   `docs/DATA_CONTRACTS.md`, `check.py` e il codice che legge quel file.
10. Dipendenze: si usano quelle dell'originale (nessuna: sola libreria standard). Una libreria nuova entra solo se
    serve davvero, con una riga di motivazione in `docs/PIANO.md`. Il front end resta senza npm e senza build.
11. Test con la sola libreria standard, come l'originale. Si aggiungono test per la conversione di coordinate,
    l'assegnazione comune → esagono, il quoziente di localizzazione e le prove di plausibilità di SPEC §4 e §6.
12. Commit piccoli e frequenti, uno o più per fase, con messaggi che dicono cosa è cambiato nei dati.
13. Dopo il primo download si lavora con `--offline`, per non riscaricare e per non pesare sui server delle fonti.

### Licenze e nomi

14. `LICENSE` MIT e nome di Karpathy restano. Il file `NOTICE` dichiara: fork di usaciv, cosa è stato cambiato, da chi.
15. Ogni fonte compare nell'Almanacco con la formula di attribuzione che la sua licenza richiede. I file derivati da
    OpenStreetMap si marcano come ODbL in `sources.json`.
16. Non si usano nome, logo o grafica del videogioco Civilization. La grafica è quella del sorgente di usaciv; nei
    testi si parla di "mappa strategica".

### Come riferire

17. A fine fase, un resoconto breve in `docs/STATO.md`: cosa è fatto, quali criteri passano, cosa è `null` e perché,
    quali decisioni servono da Filippo.
18. Un criterio non soddisfatto si dichiara come tale. Non si abbassa la soglia e non si riscrive il test per farlo
    passare.

## Accordi presi con Filippo (28 novembre 2026)

- Territorio: Veneto + Trentino-Alto Adige, senza Friuli Venezia Giulia. Esagoni di raggio 1,5 km (`HEX_KM`).
- Criterio "oro per provincia" della Fase 2: soddisfatto se lo scarto dal totale provinciale è spiegato per intero
  dai comuni oscurati, elencati in `docs/STATO.md`. I valori oscurati non si ricostruiscono.
- Lente frane e alluvioni: una lente o due, si decide dopo aver visto i dati.
- Download di prova della Fase 0: fatti fuori dal repository, mai in `data/raw/`; i download veri passano da `fetch.py`.
- Rese: Produzione, Scienza e Cultura dagli addetti nel luogo di lavoro (ISTAT ASIA unità locali, 2024); Cibo dagli
  occupati residenti in agricoltura (censimento permanente, 2021). È una deroga a SPEC §6, approvata.
- Griglia di popolazione a 1 km: file ISTAT al posto di quello Eurostat, che resta come riserva.
- OpenStreetMap: si prova prima `overpass-api.de`, poi l'istanza di VK Maps; il manifest registra quale ha risposto.

Decisi il 29 novembre 2026, dopo la Fase 2:

- Oro per provincia: vale come coincidente uno scarto entro l'arrotondamento della fonte (500 € per comune) dove non
  ci sono comuni oscurati; dove ci sono, lo scarto è spiegato da quei comuni.
- Banner delle città: nel centro storico del comune centrale (coordinate del comune in Wikidata), non sull'esagono
  più popolato. Il caso che l'ha deciso è Venezia, che cadeva su Mestre.
- Esagoni d'acqua abitati: terra da 3.000 residenti. Murano resta acqua; la prova su Venezia non si tocca.
- Tessere urbane: almeno 1.500 residenti per km², oppure edificato come uso del suolo più esteso.
- Centrali (Fase 3): fonte OpenStreetMap, con la dicitura «impianti con potenza indicata in OpenStreetMap»; la banca
  dati europea JRC (2019) serve solo da riscontro, al posto del GSE.
- Siti UNESCO seriali (Fase 3): una meraviglia per sito (le Dolomiti una volta, non nove).

Decisi il 29 novembre 2026, dopo la Fase 3:

- Meraviglie: il tetto di 2 per esagono conta tutte le meraviglie, non solo i beni culturali (UNESCO e università
  hanno la precedenza); sulla mappa le icone spostate da un esagono di città restano sulla stessa isola.
- Soprannomi dei distretti: vanno bene come escono dalla regola e dalla tabella di `docs/DISTRETTI.md`.
- Soglia minima dei distretti: Filippo l'ha lasciata al giudizio di chi lavora («se ha senso»). Applicata: un
  distretto ha almeno 250 addetti. È una deroga a SPEC §6, che chiede di copiare le soglie dell'originale.
- Coordinate dei porti: da Wikidata (CC0); UN/LOCODE si toglie.
- Anno di iscrizione dei siti UNESCO: Filippo ha consegnato l'elenco ufficiale in XML di `whc.unesco.org`. **Non
  applicata come decisa**: le condizioni d'uso del sito chiedono un'autorizzazione scritta per ripubblicarne i dati.
  In attesa della scelta di Filippo, l'anno mostrato è quello di Wikidata solo dove coincide con l'elenco ufficiale,
  che serve da riscontro e non entra in `web/data/` (interruttore `PUBLISH_UNESCO_YEAR` in `wonders.py`, spento).
  La pipeline poi è riuscita a scaricare lo stesso file, identico; il meccanismo dei file consegnati a mano
  (`data/manual/`, `Source.download_or_manual`) resta per le fonti che respingono i client automatici.
- Anno del turismo: 2025, con l'avvertenza di ISTAT sugli affitti privati.
- Frane e alluvioni: due lenti distinte (undici lenti in tutto).

Decisi il 29 novembre 2026, dopo la Fase 4:

- La storia del ramo con gli anni presi dall'elenco UNESCO non si riscrive.
- Reddito medio dichiarato: diviso per tutti i contribuenti, come nella scheda della fonte.
- Densità: la mappa usa la terra dell'esagono, la tabella la superficie ufficiale del comune; entrambe dichiarate.
- Anno delle Dolomiti: Filippo ha corretto la data su Wikidata; riscaricata la fonte, ora l'anno (2009) arriva da
  Wikidata e coincide con l'elenco ufficiale. L'interruttore `PUBLISH_UNESCO_YEAR` resta spento.

Decisi il 29 novembre 2026, per la Fase 5:

- Indirizzo del sito: `nordest.virtualux.it` (sottodominio ancora da creare).
- Invito al contatto: il modulo di contatto di Virtualux, `https://www.virtualux.it/it-it#contatti`, con link
  tracciato.
- Tedesco: non nella versione 1.
- File unico di stringhe: sì.
- Consiglieri: restano Economia, Persone, Territorio, Energia e l'Explorer; gli altri si tolgono.
- Etichette dei vicini sulla nebbia: sì. Residenti nella vista città: nascosti dove sono zero.
- «GDP» diventa «valore aggiunto» (per esteso: «valore aggiunto delle imprese di industria e servizi»).
- Crediti: linee guida del marchio Virtualux e il testo «Realizzato da Virtualux. Basato su usaciv di Andrej
  Karpathy (licenza MIT)».
- Hosting e statistiche: Filippo pensa a Vercel e PostHog; si decide in Fase 6.
- Lente sui gruppi linguistici dell'Alto Adige: non prima della versione 1.1.

Decisi il 29 novembre 2026, per la Fase 6:

- Nome «Nord-Est» e titolo «Nord-Est · Mappa strategica di Veneto e Trentino-Alto Adige»: confermati.
- Testo dell'invito al contatto: confermato.
- Ruoli dei consiglieri (Tesoriere, Custode dell'anagrafe…): restano, per ora.
- Codice sorgente: nell'aiuto un link al repository GitHub, non uno zip.
- Statistiche: PostHog senza cookie. Hosting: Vercel.
- README: in italiano, sul nostro progetto, senza le parti dell'originale che qui non esistono; dell'originale si
  dice solo di chi è e dove si trova.
- Sottodominio `nordest.virtualux.it`: creato da Filippo su Vercel, insieme al progetto `nordestciv`.

Decisi il 30 novembre 2026, alla chiusura della Fase 6:

- **Pubblicazione approvata**: si pubblica con un push su `main`, che è il ramo di produzione su Vercel.
- Statistiche: quelle di Vercel (Web Analytics) al posto di PostHog.
- Valore aggiunto per addetto: resta la nostra divisione, non il rapporto pubblicato da ISTAT.
- Colonna sonora del trailer: va bene quella sintetizzata dal codice.
- Ore di lavoro nella scheda del progetto: le scrive Filippo.
- EarthCiv: il testo della proposta è in `lancio/EARTHCIV.md`; la invia Filippo.

## Note pratiche

- Il mondo (`pipeline build world`) impiega circa 4 minuti: legge l'uso del suolo ai 10 m pieni in Python puro.
- Le costanti del territorio (raggio dell'esagono, margine, regioni, anno dei confini) stanno in
  `pipeline/core/region.py`; le soglie di rilievo, uso del suolo e fiumi in testa a `pipeline/build/world.py`.
- I moduli americani rimossi si leggono dal primo commit: `git show 1a9fbdd:pipeline/build/<nome>.py`.
- `pipeline check` non deve avere FAIL: dalla Fase 5 passa pulito (96 PASS). I test sono 338.
- **Il sito si pubblica con un push su `main`** (progetto Vercel `nordestciv`, dominio `nordest.virtualux.it`,
  Root Directory `web`). Il connettore Vercel della sessione può leggere ma non creare progetti (403).
- Pacchetto: `pipeline package` scrive `dist/nordest/` (radice del sito) e `dist/nordest.zip`. Su Vercel il progetto
  ha Root Directory `web`; `web/.vercelignore` esclude `dev/`.
- Statistiche: `web/js/app/analytics.js`, Web Analytics di Vercel, senza cookie; si carica solo sul sito pubblicato.
  `ANALYTICS_ON` è `false` finché Filippo non attiva Web Analytics nel progetto Vercel (prima lo script dà 404).
  `tests/test_privacy.py` fa fallire i test se il sito imposta un cookie o contatta altri server.
- Materiali di lancio: `lancio/` (si rigenerano con `node web/dev/lancio.cjs`, vedi `lancio/LEGGIMI.md`).
  Verifica a campione: `docs/VERIFICA.md` e gli script in `docs/verifica/`.
- Testi dell'interfaccia: tutti in `web/js/strings.js` (le regole sono nel commento in testa: chiavi, parametri,
  plurali, anni passati come stringhe). I testi che vengono dai dati si correggono nella pipeline, non lì.
  `tests/test_interface_language.py` fa fallire i test se ricompaiono termini americani, il nome del videogioco, una
  chiave mancante o un testo vuoto.
- Consiglieri: restano Economia, Persone, Territorio, Energia ed Explorer. `military.json` e `trade.json` non
  esistono e non vengono più richiesti: una pagina normale non deve avere richieste fallite.
- Lenti: regole e avvertenze in `docs/LENTI.md`; il calcolo per comune sta in `pipeline/build/lenses.py`
  (`comune_metrics`), che `counties.py` riusa. Città e province si ottengono sommando numeratori e denominatori
  dei comuni (`aggregates` in `counties.json`), mai mediando i rapporti.
- Distretti: regole, soglie e tabella settore → soprannome in `docs/DISTRETTI.md`; costanti in testa a
  `pipeline/build/districts.py`. Le prove di plausibilità di SPEC §6 sono righe di `pipeline check`.
- Meraviglie: quote e tetto per esagono in testa a `pipeline/build/wonders.py`. L'anno di iscrizione UNESCO è `null`
  di proposito solo dove Wikidata e l'elenco ufficiale non coincidono (oggi nessun sito).
- Wikidata: il servizio ufficiale limita le richieste (429); la pipeline passa alla copia QLever e lo registra.
- `whc.unesco.org`: i suoi dati non si ripubblicano (condizioni d'uso). Niente che venga da `unesco_whc` entra in `web/data/`.
- Prove nel browser: Playwright è già installato; le viste si aprono con l'indirizzo (`#at=x,y,zoom`, `#city=0525`,
  `#city=0525&view=city`, `#state=TN`). Gli indirizzi accettano anche `#lens=income` e `#advisor=explorer`. Nessun 404 è atteso.
- L'API ISTAT (`esploradati.istat.it`) blocca per 1–2 giorni chi supera 5 richieste al minuto: la pipeline impone
  20 secondi tra le richieste. Non chiamare gli indirizzi dei metadati; quello che serve è in `docs/FONTI.md`.
- Mai `pipeline build` senza nomi o con `--deps` se non si vuole ricostruire il mondo: nominare i builder.
- Vista città: nella versione 1 solo la riga dell'età (deciso da Filippo); le altre righe restano `null` e nascoste.
