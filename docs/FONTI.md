# Registro delle fonti: esito dei download di prova

Fase 0 di `SPEC.md`. Tutte le prove sono del **28 novembre 2026**. Le sigle F01–F23 sono quelle di SPEC §7.

I download di prova sono stati fatti fuori dal repository e non entrano in `data/raw/`: dalla Fase 1 ogni file si
riscarica con `pipeline/core/fetch.py`, che ne registra indirizzo, data e impronta. Le impronte sha256 scritte qui
servono a riconoscere se un file è cambiato nel frattempo.

Esiti possibili: **OK**, **OK con riserve** (utilizzabile, ma con un limite scritto nella scheda), **FALLITO** (non
utilizzabile in pipeline: si passa alla riserva).

## Quadro d'insieme

Su 23 fonti: 12 OK, 10 OK con riserve, 1 fallita con riserva verificata (F15). Nessuna richiede login.

| ID | Fonte | Esito | Anno | Formato | Nota principale |
| --- | --- | --- | --- | --- | --- |
| F01 | ISTAT, confini 2026 | OK | 2026 | Shapefile | 842 comuni, già in UTM 32N |
| F02 | ESA WorldCover | OK | 2021 | GeoTIFF | 4 tessere, 329 MB; leggibile senza librerie |
| F03 | ISTAT, SLL 2021 | OK | 2021 | JSON, xlsx | 515 SLL; 57 toccano la mappa, 52 con centro dentro |
| F04 | ISTAT, popolazione per età | OK con riserve | 2019–2026 | CSV | Ogni anno ha la sua geografia; il 2026 è una stima |
| F05 | ISTAT, valore aggiunto delle imprese | OK | 2023 | xlsx | Niente stima 2024; 2 comuni oscurati |
| F06 | ISTAT, addetti per settore | OK | 2024 | CSV da API | ATECO a 3 cifre per comune, tutta Italia, nessun oscuramento |
| F07 | ISTAT, occupati residenti per settore | OK con riserve | 2021 | CSV da API | **Solo 6 macro-settori**: non bastano per Scienza e Cultura |
| F08 | ISTAT, pendolarismo | OK con riserve | 2021 | Testo | Indirizzo non linkato dalla pagina; versione 1.1 |
| F09 | ISTAT, presenze turistiche | OK con riserve | 2025 | xlsx | 147 comuni senza riga; rottura di serie nel 2025 |
| F10 | MEF, redditi IRPEF | OK | 2024 | CSV | Licenza CC BY 3.0 IT, non 4.0 |
| F11 | ISTAT, altimetria | OK con riserve | 2021 | xlsx | Geografia 2021; ha già l'altitudine media |
| F12 | ISPRA IdroGEO | OK | 2024 e 2020 | CSV da API | Frane e alluvioni hanno anni e basi diverse |
| F13 | Wikidata | OK con riserve | vivo | JSON | Servizio ufficiale lento: riserva su copia QLever |
| F14 | Aree protette (EUAP) | OK con riserve | 2010 | GML | Server instabile; dati fermi al 2010 |
| F15 | MUR, iscritti per ateneo | **FALLITO** | 2024/25 | — | Portale non raggiungibile da qui; riserva: pagine per ateneo |
| F16 | Centrali (OpenStreetMap; GSE) | OK con riserve | vivo | JSON | GSE escluso; potenza indicata solo sul 19% delle centrali |
| F17 | OpenStreetMap | OK con riserve | vivo | JSON | Da qui risponde una sola istanza Overpass |
| F18 | Eurostat, aeroporti e porti | OK | 2025 | CSV da API | Bolzano senza dati dal 2012 |
| F19 | ISTAT, censimento agricoltura | OK | 2020 | CSV da API | Versione 1.1 |
| F20 | Open Data Hub Alto Adige | OK | vivo | JSON | Versione 1.1; filtrare sempre la licenza |
| F21 | Griglia di popolazione 1 km | OK | 2021 | CSV | Proposta: file ISTAT (3,6 MB) al posto di Eurostat (566 MB) |
| F22 | Copernicus DEM GLO-90 | OK | rilascio 2021 | GeoTIFF | 16 tessere, 73 MB; leggibile senza librerie |
| F23 | Natural Earth | OK con riserve | v5.1.2 | GeoJSON | Mancano Brenta, Isarco, Tagliamento; laguna disegnata come mare |

Tre siti non rispondono da questo ambiente cloud, con lo stesso errore (connessione chiusa): `overpass-api.de`,
`dati-ustat.mur.gov.it`, `sdi.eea.europa.eu`. Non si distingue un blocco del sito da un limite della rete di questo
ambiente: da un altro computer potrebbero rispondere.

## Cose che valgono per più fonti

### Licenza ISTAT

Pagina [note legali](https://www.istat.it/note-legali/): «Salvo diversa indicazione, tutti i contenuti pubblicati su
questo sito sono soggetti alla licenza Creative Commons – Attribuzione – versione 4.0». Chiede menzione di paternità,
link alla licenza e indicazione delle modifiche; non prescrive una formula. Formula che useremo nell'Almanacco:
«Fonte: Istat, *titolo del dato*, *anno* — CC BY 4.0, elaborazione propria». Vale anche per `demo.istat.it` e Situas,
che rimandano alla stessa pagina.

### Geografia comunale: 842 comuni al 1° gennaio 2026

| Data dei confini | Comuni nelle due regioni | Fonti a questa geografia |
| --- | --- | --- |
| 31/12/2018 | 863 | F04 (anno 2019) |
| 31/12/2019 | 854 | F04 (2020) |
| 2020–2023 | 845 | F04 (2021–2024), F05, F07, F08, F11, F19 |
| 2025 e 1° gennaio 2026 | **842** (282 + 560) | F01, F04 (2025–2026), F06, F10 |
| dal 21/02/2026 | 841 | Elenco comuni xlsx di F01b |

- Tra il 2019 e il 2026 ci sono state solo fusioni, nessuna scissione: ogni codice vecchio confluisce in un solo
  codice nuovo e i valori si sommano. Il raccordo completo è nel report Situas 99 (vedi F01b).
- Le tre fusioni che separano 845 da 842 sono venete, del 22/01/2024: Gambugliano + Sovizzo → Sovizzo (024128),
  Alano di Piave + Quero Vas → Setteville (025075), Carceri + Vighizzolo d'Este → Santa Caterina d'Este (028108).
- Il 21/02/2026 Castegnero e Nanto si sono fusi in Castegnero Nanto (024129). È **dopo** la data dei confini: la
  mappa resta a 842 comuni, come dice SPEC §5.
- Due scambi di territorio senza cambio di codice (Arsiero ↔ Laghi nel 2024, Bressanone → Varna nel 2025) non si
  possono correggere nei dati per comune. Si dichiarano nell'Almanacco.
- Valori oscurati e rapporti (per esempio il valore aggiunto per addetto) non si sommano nelle fusioni: si
  ricalcolano dai totali, oppure restano `null`.

### API SDMX di IstatData

- Indirizzo: `https://esploradati.istat.it/SDMXWS/rest/`. Con l'intestazione
  `Accept: application/vnd.sdmx.data+csv;version=1.0.0` risponde in CSV (virgola, UTF-8).
- **Limite dichiarato da ISTAT: 5 richieste al minuto per indirizzo IP, poi blocco di 1–2 giorni**
  ([pagina dei web service](https://www.istat.it/classificazioni-e-strumenti/web-services-sdmx/)). In pipeline:
  pausa fissa di almeno 15 secondi tra le chiamate e cache di ogni risposta. Durante le prove nessun blocco.
- «Nessun dato» arriva come HTTP 404 con corpo `NoRecordsFound`: non è un errore di rete.
- Nei flussi provati non c'è oscuramento: le combinazioni assenti sono zeri.
- `core/fetch.py` dell'originale non ha una pausa tra le richieste: va aggiunta per questa fonte.

### Servizio JSON di Situas

Il portale [Situas](https://situas.istat.it/web/) è solo JavaScript, ma i suoi report sono serviti senza
autenticazione da `https://situas-servizi.istat.it/publish/reportspooljson?pfun=<id>&pdata=GG/MM/AAAA`. Risponde in
JSON (`{"resultset": [...]}`), in 1–10 secondi, alla geografia della data chiesta. Le chiavi con valore nullo sono
omesse. I file sono generati al momento: l'impronta cambia a ogni scarico anche a dati uguali. L'esportazione CSV del
portale risponde invece «401 Unauthorized»: non serve.

Gli identificativi dei report non sono elencati da nessuna parte in modo ufficiale: 408 e 444 vengono dal progetto
pubblico [ondata/opensituas](https://github.com/ondata/opensituas) e sono stati verificati con chiamate dirette.

---

## F01 — ISTAT, confini amministrativi al 1° gennaio 2026

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://www.istat.it/storage/cartografia/confini_amministrativi/generalizzati/2026/Limiti01012026_g.zip` |
| Dimensione, impronta | 10.450.609 byte, sha256 `b011a590656c3a3ebc297fba80726a376aa843b6f164641cf6a4a990021a81d6` |
| Formato | Zip con quattro shapefile (comuni, province, regioni, ripartizioni), versione generalizzata |
| Proiezione | WGS84 UTM fuso 32N (EPSG:32632), metri: la stessa scelta da SPEC §4 |
| Anno | Confini al 1° gennaio 2026 (pagina aggiornata il 2 marzo 2026) |
| Licenza | CC BY 4.0 |

- **842 comuni** nelle due regioni: Bolzano 116, Trento 166, Verona 98, Vicenza 113, Belluno 60, Treviso 94,
  Venezia 44, Padova 101, Rovigo 50. Nove province e due regioni presenti.
- Campi dei comuni: `PRO_COM_T` (codice a 6 cifre, da usare come chiave), `COMUNE` (forma bilingue, per esempio
  «Aldino/Aldein»), `COMUNE_A` (solo l'altra lingua), `COD_REG`, `COD_PROV`, `COD_UTS`, `Shape_Area`.
- Testo dei `.dbf` in UTF-8, senza file `.cpg`: «Südtirol» e «Sèn Jan» si leggono corretti.
- Le due regioni pesano 87.531 vertici: leggeri da trattare in Python puro.
- Ingombro: 214 × 255 km (x 605.979–819.685, y 4.965.550–5.220.268 in metri UTM).
- Venezia è città metropolitana: ha `COD_PROV` 27 ma `COD_UTS` 227, e il nome sta in `DEN_UTS`.
- **`Shape_Area` non è la superficie ufficiale**: si scosta fino al 7,4% (mediana 0,5%). Per la prova di SPEC §4
  sulle superfici provinciali si usano le superfici di F01b.
- Esiste la versione non generalizzata (98,5 MB, nove volte più vertici): non serve a esagoni di 1,5 km.

## F01b — ISTAT, codici, nomi bilingui, variazioni e superfici (Situas)

**Esito: OK con riserve.** SPEC §7 non la elenca come fonte a sé, ma serve per la regola 5 di SPEC §5.

| Report Situas (`pfun`) | Contenuto | Righe per le due regioni |
| --- | --- | --- |
| 61 | Codici e denominazioni: `PRO_COM_T`, `COMUNE`, `COMUNE_IT`, `COMUNE_A`, sigla, codice catastale | 842 |
| 74, 63, 66 | Superficie ufficiale (`AREA_KMQ`) di comuni, province, regioni | 842, 9, 2 |
| 99 | Raccordo dei codici tra due date (`pdatada`, `pdataa`) | 863 → 842 dal 31/12/2018 al 01/01/2026 |
| 129 | Elenco delle variazioni dal 1991, con data e provvedimento | 79 dal 2019 |
| 73 | Zona altimetrica, comune litoraneo, grado di urbanizzazione | 842 |

- Superfici ufficiali, in km²: Trentino-Alto Adige 13.604,7; Veneto 18.355,2. Bolzano 7.397,8; Trento 6.206,9;
  Verona 3.096,3; Vicenza 2.722,5; Belluno 3.610,0; Treviso 2.479,8; Venezia 2.478,4; Padova 2.144,2; Rovigo 1.824,1.
- Nomi bilingui: tutti i 116 comuni altoatesini hanno il nome nell'altra lingua; in Trentino solo San Giovanni di
  Fassa-Sèn Jan; in Veneto nessuno. **Il nome ladino non è un campo separato**: ISTAT dà una sola «altra lingua».
  Per la ricerca in ladino serve un'altra fonte (vedi F20).
- Riserve sui file statici della stessa pagina: l'xlsx «Elenco comuni italiani» è al 21/02/2026 (841 comuni); il
  CSV omonimo è fermo a gennaio 2024 e non è più linkato; le «tabelle delle variazioni» sono solo conteggi.
- **Riserva se Situas non risponde**: xlsx
  `https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.xlsx` più le due righe di
  Castegnero e Nanto prese dallo shapefile; superfici dall'xlsx di F11.

## F03 — ISTAT, sistemi locali del lavoro 2021

**Esito: OK.**

| | |
| --- | --- |
| Composizione | `https://situas-servizi.istat.it/publish/reportspooljson?pfun=408&pdata=01/01/2026` (JSON, 2,1 MB) |
| Classi di specializzazione | `https://www.istat.it/wp-content/uploads/2026/02/20260202_Specializzazione_produttiva_SLL.xlsx` (46.623 byte, sha256 `38d4b3ed4c365558b1386ce2a552ec22d02e0a258bbf9f1bb126f1683f562644`) |
| Anno | SLL 2021; classificazione pubblicata il 12 febbraio 2026, riferita al 2021 |
| Licenza | CC BY 4.0 |

- **515 SLL in Italia**, confermati da tre file diversi.
- La composizione è già alla geografia 2026 e dà il comune centrale di ogni SLL (`CC_SLL` = 1).
- Gli 842 comuni cadono in **57 SLL**: 52 con centro nelle due regioni (30 in Veneto, 22 in Trentino-Alto Adige) e
  5 con centro fuori.
- **Nove SLL attraversano il confine regionale.** Diciassette comuni veneti appartengono a SLL con centro fuori
  mappa: Mantova (1), Poggio Rusco (6), Ferrara (7), Pordenone (2), Lignano Sabbiadoro (1). Cinque comuni fuori
  mappa appartengono a SLL nostri: Verona (2 lombardi), Storo (2 lombardi), Pieve di Cadore (1 friulano). Il SLL di
  Badia/Abtei ha 5 comuni altoatesini e 1 veneto, entrambi sulla mappa. Sono i casi delle regole 1 e 2 di SPEC §5.
- Classificazione ufficiale: 4 classi e 17 gruppi. Tra i 57 SLL della mappa: turistici 18, legno e mobili 7,
  macchine 6, gioielli-occhiali-strumenti musicali 5, urbani pluri-specializzati 4, pelli-cuoio-calzature 3.
- La stessa classificazione è nel report Situas 444: confronto con l'xlsx, zero differenze su 515.
- Il nome del SLL è solo in maiuscolo: il nome da mostrare si prende dal comune centrale.
- **Riserva**: classificazione dall'xlsx; composizione ricostruita dai poligoni di
  `https://www.istat.it/wp-content/uploads/2025/09/SLL_2021.zip` (non provata).

## F04 — ISTAT, popolazione residente per comune ed età

**Esito: OK con riserve** (ogni anno ha la sua geografia; il 2026 è una stima).

| | |
| --- | --- |
| Indirizzo | `https://demo.istat.it/data/posas/POSAS_<ANNO>_it_Comuni.zip`, anni 2019–2026 |
| Dimensione | Circa 8,5 MB l'uno (4,6 MB il 2026) |
| Formato | Un CSV per zip: `;`, UTF-8, riga 1 = titolo, riga 2 = intestazione |
| Contenuto | Residenti al 1° gennaio per età singola (0–100) e sesso; età 999 = totale del comune |
| Licenza | CC BY 4.0 |

| Anno | sha256 | Comuni nelle due regioni |
| --- | --- | --- |
| 2019 | `26596594e189c5f9ac77d18f8fb0eba44f86adff667ad87e18ec030ed4e8b5d8` | 863 |
| 2020 | `12fbcbff9caadc8435f7554421639a79bb853da0bfa77f7ad3c8c847c90330e5` | 854 |
| 2021 | `c0f9fe4c8cf25bb0b3bfee6e31947f0238f2256642a3dab262250c4a9f9111cf` | 845 |
| 2022 | `f170818902a1e653b920f4b8874e81f6ff72b0eebd80dae6e6ec9dd9c8805207` | 845 |
| 2023 | `b688e6e3147b1d0912e08aae6be10ad9a25efc05cd49377c7885096b117a4f69` | 845 |
| 2024 | `67ee1f4c9b8ad8db57f671e75d0e78c5fccd7e447c97e22835c4f03ada28a6b0` | 845 |
| 2025 | `5f549156a3057ca7d4be6dc49cf0e861807ec66e15fda1f9a41fc5aa7271b700` | 842 |
| 2026 | `910639e5f7b1bb8256637eee824655ba76fb8459670c9559fea1ac0922667eac` | 842 |

- Totale delle due regioni: 5.958.624 nel 2019, 5.939.724 nel 2025, 5.948.278 nel 2026 (stima).
- **Il 2026 è una stima** dichiarata nel titolo del file, ha solo 6 colonne e chiude con una riga di nota. La lente
  di SPEC §6 è «crescita 2019–2025»: si usa il 2025, ultimo anno definitivo, e il 2026 non serve.
- Nessun valore oscurato.
- Insidie di lettura: il BOM c'è solo in alcuni anni (aprire con `utf-8-sig`); la riga dell'età 999 non va sommata.
- Indice di vecchiaia = residenti di 65 anni e più diviso residenti di 0–14 anni. Prova su Bolzano 2019: 25.588
  diviso 15.172.
- **Riserva**: API SDMX, flusso nazionale `22_289_DF_DCIS_POPRES1_24`, a blocchi di 30 comuni per chiamata. Il flusso
  regionale del Veneto non contiene i comuni nati nel 2024: non usarlo.

## F05 — ISTAT, risultati economici delle imprese a livello territoriale

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://www.istat.it/wp-content/uploads/2026/01/Tavole.zip` |
| Dimensione, impronta | 5.974.495 byte, sha256 `47bf0ac9a85e2050d2d92a4fdf777e68a49c576519661bc68664666a22c769ab` |
| Formato | Zip di xlsx; serve `1. Appendice Statistica Frame territoriale.xlsx`, 44 fogli |
| Anno | **2023**. La stima anticipata 2024 citata in SPEC §7 non c'è, né nella pagina né nello zip |
| Licenza | CC BY 4.0 |

- Fogli comunali: `Tav.39_Comuni_Totale`, `Tav.40_Comuni_Industria`, `Tav.41_Comuni_Servizi`. Colonne utili:
  codice comune a 6 cifre, unità locali, **addetti**, **valore aggiunto (migliaia di euro)**, valore aggiunto per
  addetto.
- Fogli provinciali: `Tav.5_Province_Tot` e `Tav.6_Province_Ind Serv`. Sono il totale di confronto per il criterio
  della Fase 2. Hanno solo il nome della provincia, senza codice: l'abbinamento è per nome.
- Fogli per SLL 2021: `Tav.42_Sistemi_Locali`, `Tav.43_Sistemi_Locali_Ind_Ser`. La fonte pubblica quindi già il
  valore aggiunto per SLL, utile come riscontro della somma dei comuni.
- **845 comuni** nelle due regioni, ai confini 2023.
- **Dettaglio settoriale per comune: solo totale, industria, servizi.** Le sezioni ATECO ci sono solo per provincia
  e per i comuni capoluogo.
- Settori esclusi: agricoltura (A), finanza e assicurazioni (K), pubblica amministrazione (O), T, U. Per questo in
  interfaccia si scrive «valore aggiunto delle imprese di industria e servizi» e non «PIL», come vuole SPEC §6.
- **Valori oscurati**: asterisco `*` nella cella. Nel totale sono oscurati valore aggiunto e addetti di **2 comuni
  su 845**: Arsiero (024007) e Laghi (024049). Nell'industria 8 comuni, nei servizi 6. A Bolzano nessuno.
  Restano `null` (regola 4).
- Insidie di lettura: il «codice regione» vale `21` per Bolzano e `22` per Trento, non `04`: si filtra per prefisso
  del codice comunale. La riga d'intestazione non è sempre alla stessa posizione: si cerca quella che comincia con
  «Ripartizione».

## F06 — ISTAT, addetti delle unità locali per settore ATECO

**Esito: OK.** È il risultato migliore della ricognizione: SPEC §7 dava il dettaglio settoriale «da confermare».

| | |
| --- | --- |
| Flusso SDMX | `IT1,183_285_DF_DICA_ASIAULP_3,1.0` «Settori economici (Ateco 3 cifre) - com.» |
| Chiamata, tutta Italia, 2024 | `https://esploradati.istat.it/SDMXWS/rest/data/IT1,183_285_DF_DICA_ASIAULP_3,1.0/A..LUEMPDAA..TOTAL?startPeriod=2024&endPeriod=2024` |
| Risposta | CSV, 78.654.878 byte, 942.509 righe, **162 secondi**; sha256 di oggi `c09e9fd097d8ac1dd8168a7c2ab1efc960c1010f6e069f3808b3bfe39c3a1a05` |
| Anno | **2024** (serie 2012–2024) |
| Licenza | CC BY 4.0. «Fonte: Istat, Registro statistico delle unità locali (ASIA UL)» |

- Addetti (`LUEMPDAA`, media annua) per **comune × gruppo ATECO a 3 cifre**, per tutti i 7.896 comuni d'Italia in
  una sola chiamata. Nelle due regioni: 842 comuni, 239 gruppi, 77 divisioni, 17 sezioni.
- **I totali nazionali stanno nello stesso file** (codice area `IT`): il quoziente di localizzazione si calcola da
  un file solo. Controllo: la somma dei totali comunali coincide con il totale Italia (18.845.824 addetti).
- **Nessun valore oscurato.** Le combinazioni assenti sono zeri.
- Classificazione ATECO 2007 anche per il 2024.
- Settori assenti: agricoltura (A), pubblica amministrazione (O), divisione 94, T, U. Sono imprese: niente
  istituzioni pubbliche né non profit. La finanza (K) c'è.
- Misura gli addetti **dove lavorano**, non dove vivono.
- Non verificato se il 2024 sia definitivo o provvisorio.
- La chiamata serve un timeout di almeno 10 minuti. Non usare `availableconstraint` in pipeline: impiega 143 secondi.

## F07 — ISTAT, censimento permanente: occupati residenti per settore

**Esito: OK con riserve.** Il dato per comune esiste, ma **in sei macro-settori e solo per il 2021**.

| | |
| --- | --- |
| Flusso SDMX | `IT1,DF_DCSS_EMPLP_2_COM,1.0` «Occupati per sesso e settori di attività economica - comuni» |
| Chiamata, tutti i comuni | `https://esploradati.istat.it/SDMXWS/rest/data/IT1,DF_DCSS_EMPLP_2_COM,1.0/A...T...` |
| Risposta | CSV, 4.629.208 byte, 15 secondi; sha256 di oggi `7d7e8f92ab61254f343dfbdf74e026fa8318c40acad74b47332d78e983c1a606` |
| Anno | 2021, unico anno pubblicato con questa disaggregazione |
| Licenza | CC BY 4.0 |

Le sei classi di settore:

| Codice | Classe |
| --- | --- |
| `A` | Agricoltura, silvicoltura e pesca |
| `0011` | Industria (sezioni B–F): estrazione, manifattura, energia, costruzioni insieme |
| `0026` | Commercio, alberghi e ristoranti (G, I) |
| `0091` | Trasporti, informazione e comunicazione (H, J) |
| `0092` | Finanza, immobiliare, attività professionali e servizi alle imprese (K–N) |
| `0093` | Altre attività (O–U): pubblica amministrazione, istruzione, sanità, arte, altri servizi |

- 845 comuni nelle due regioni, ai confini 2021. Nessun valore oscurato.
- **Conseguenza per le rese di SPEC §6.** L'originale conta, tra gli occupati residenti: agricoltura (Cibo);
  manifattura + costruzioni + estrazione (Produzione); attività professionali + informazione (Scienza); arte e
  spettacolo (Cultura). Con le sei classi di F07 si ottengono bene solo **Cibo** (classe A) e **Produzione**
  (classe 0011, che in più contiene energia e acqua). **Scienza e Cultura non si possono isolare**: le attività
  professionali stanno insieme a finanza e immobiliare, l'informazione insieme ai trasporti, l'arte insieme a
  pubblica amministrazione, scuola e sanità.
- **Riserva proposta**: calcolare tutte e quattro le rese da F06 (addetti delle imprese nel luogo di lavoro, 2024,
  sezioni ATECO), come fa swissciv con i dati svizzeri; il Cibo, che F06 non copre, resta da F07 (occupati residenti
  in agricoltura, 2021). È una deroga a SPEC §6, che chiede occupati residenti: la decide Filippo (`STATO.md`).

## F08 — ISTAT, matrice del pendolarismo per lavoro 2021

**Esito: OK con riserve** (serve alla versione 1.1; l'indirizzo non è linkato dalla pagina indicata in SPEC).

| | |
| --- | --- |
| Indirizzo | `https://esploradati.istat.it/databrowser/DWL/PERMPOP/MATPEN/matrix_pendoLAVORO_2021.zip` |
| Dimensione, impronta | 1.573.552 byte, sha256 `78795a98d97f75d26f14c66495f798f1ff96a3555587771a52f97e7f96d7bc51` |
| Formato | Zip con un file di testo separato da tabulazioni, 523.949 righe |
| Colonne | `Prov_res`, `Procom_res`, `Prov_lav`, `Procom_lav`, `Pendolari` |
| Anno | 31/12/2021, 845 comuni nelle due regioni |
| Licenza | CC BY 4.0 |

- Totale 19.565.808 pendolari, uguale a quello dichiarato nel file di istruzioni.
- Nessun valore oscurato; molte celle valgono 1 o 2 e sono stime: i flussi piccoli non vanno mostrati da soli.
- Solo destinazioni italiane: i frontalieri verso Austria e Svizzera non ci sono.
- L'indirizzo viene dall'annotazione del flusso SDMX `DF_BULK_PEND_LAV_2021_1`. **Riserva**: rileggerlo da lì se
  cambia.

## F09 — Movimento dei clienti negli esercizi ricettivi, per comune

**Esito: OK con riserve.**

| | |
| --- | --- |
| Indirizzo | `https://esploradati.istat.it/databrowser/DWL/Servizi/DCSC_Occupancy_in_collective_accommodation.zip` |
| Dimensione, impronta | 17.096.640 byte, sha256 `34de435ceeba173ccc40b9fdf56c2cfcf07425feb522b10407b72df3b93466e4` |
| Formato | Zip di xlsx; serve `2_dati_comunali.xlsx`, foglio annuale |
| Anni | 2014–2025 |
| Licenza | CC BY 4.0 |

- Il dato comunale **non è nell'API SDMX** (lì per comune c'è solo la capacità ricettiva): è questo file allegato.
- Arrivi e presenze per comune, per tipo di esercizio e residenza dei clienti.
- **I comuni sotto la soglia di riservatezza non hanno proprio la riga.** Su 842:

  | Anno | Bolzano | Trento | Veneto | Assenti |
  | --- | --- | --- | --- | --- |
  | 2025 | 116 su 116 | 137 su 166 | 442 su 560 | 147 |
  | 2024 | 116 su 116 | 138 su 166 | 462 su 560 | 126 |

  Per i comuni presenti il totale non è mai oscurato. I comuni assenti restano `null` e la lente lo dice.
- **Rottura di serie nel 2025**: da quell'anno i dati includono gli affitti privati non imprenditoriali e ISTAT li
  dichiara non confrontabili con gli anni precedenti. Proposta: usare il **2025** per la lente (ultimo anno
  disponibile, come vuole SPEC §7) con l'avvertenza in legenda; la scelta alternativa è il 2024.
- I codici comunali sono misti: il 2024 usa ancora i vecchi codici di Sovizzo e Alano di Piave.
- Presenze totali 2024: Bolzano 37,0 milioni, Trento 19,6, Veneto 73,4.

Riscontri regionali:

| Fonte | Esito | Note |
| --- | --- | --- |
| ASTAT Bolzano | OK, ma fermo al 2023 | WFS in CSV, 116 comuni su 116, licenza CC0. Presenze 2023: 36,13 milioni contro 36,08 di ISTAT. Indirizzo: `https://geoservices1.civis.bz.it/geoserver/p_bz-Astat/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=p_bz-Astat:TouristOvernightStays&outputFormat=csv` |
| Regione Veneto | OK con riserve | Nessun file: una tabella HTML generata da un modulo (`https://statistica.regione.veneto.it/jsp/turismo_comune6.jsp?anno=2025&provenienza=0&x1=1`). 560 comuni, 133 con totale oscurato nel 2025: meno copertura del file ISTAT. Licenza CC BY 3.0 IT, citando «Regione Veneto - U.O. Sistema Statistico Regionale» |
| ISPAT Trento | **FALLITO** | Arrivi e presenze solo per ambito turistico e comunità di valle, non per comune |

I riscontri regionali non entrano in pipeline: servono per la verifica a campione della Fase 6.

## F10 — MEF, dichiarazioni IRPEF su base comunale

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://www1.finanze.gov.it/finanze/analisi_stat/public/v_4_0_0/contenuti/Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_2024.zip` |
| Dimensione, impronta | 1.028.668 byte, sha256 `75cecc95d72b76cda545666154e95ab414df1983f8a0eeef72915862ef4e8cb7` |
| Formato | Zip con un CSV: `;`, UTF-8, 52 colonne |
| Anno | Anno d'imposta **2024** (dichiarazioni 2025) |
| Licenza | **CC BY 3.0 IT**. Dicitura richiesta, testuale: «MEF - Dipartimento delle Finanze» |

- Esattamente **842 comuni**, ai confini 2025.
- Reddito medio dichiarato = reddito complessivo (ammontare) diviso numero di contribuenti. Entrambi non sono mai
  vuoti, in nessun comune d'Italia.
- Le voci con 3 contribuenti o meno hanno la cella vuota (oscurate); `0` è un vero zero.
- Insidie di lettura: l'intestazione ha un campo in più delle righe; c'è una riga spuria «Mancante/errata».

## F11 — ISTAT, altimetria dei comuni

**Esito: OK con riserve** (geografia 2021).

| | |
| --- | --- |
| Indirizzo | `https://www.istat.it/wp-content/uploads/2026/02/Altimetria_Comuni-al-31_12_2021.xlsx` |
| Dimensione, impronta | 996.170 byte, sha256 `8a8add23c594513b914e6f0f37b16a761db353f39b2f7af602e128a8636f9184` |
| Formato | xlsx, due righe d'intestazione |
| Colonne | `PRO_COM`, `AREA_KMQ`, `ALT MIN`, `ALT MAX`, `MEDIA`, `MEDIANA`, `ALT CENTR MUN`, `STD` |
| Anno | Geografia al 31/12/2021, 845 comuni; elaborazione ISTAT sul modello NASADEM |
| Licenza | CC BY 4.0 |

- C'è la colonna `MEDIA`: è l'**altitudine media del comune** che serve alla lente di SPEC §6, già calcolata da
  ISTAT.
- Per le tre fusioni del 2024 la media del nuovo comune si calcola come media pesata sulla superficie dei comuni
  fusi: è una regola scritta, da dichiarare nell'Almanacco (regola 3).
- `PRO_COM` è numerico senza zeri iniziali: va riportato a 6 cifre.
- La zona altimetrica (montagna, collina, pianura) non è qui: è nel report Situas 73, già alla geografia 2026.

## F19 — ISTAT, 7° censimento dell'agricoltura 2020 (versione 1.1)

**Esito: OK.**

| | |
| --- | --- |
| Flusso SDMX | `IT1,DF_DCAT_CENSAGRIC2020_UA_CROPS_2,1.0` |
| Chiamata, tutta Italia | `https://esploradati.istat.it/SDMXWS/rest/data/IT1,DF_DCAT_CENSAGRIC2020_UA_CROPS_2,1.0/A...APPLET+VINEY.` |
| Risposta | CSV, 3.292.500 byte, 12 secondi; sha256 di oggi `05e6a1de1634d7d56792c58f1686bead1d4fbe30acf7a0e60f386ca9081f0c58` |
| Anno | 2020, confini 2020–2021 |
| Licenza | CC BY 4.0 |

- Ettari di vite (`VINEY`) e di melo (`APPLET`) per comune, attribuiti al comune **dove sta il terreno**.
- Vite: Veneto 97.371 ettari, Trento 10.418, Bolzano 5.410. Melo: Bolzano 17.520, Trento 10.765, Veneto 5.969.
- Le somme comunali coincidono con i totali provinciali dello stesso flusso. Nessun valore oscurato.
- Da non confondere con il flusso `DF_DCAT_CENSAGRIC2020_CROPS_ALL`, che per comune non ha il melo e attribuisce
  la superficie al comune della sede aziendale.

## F02 — ESA WorldCover 2021 (uso del suolo, 10 m)

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_<TESSERA>_Map.tif` |
| Tessere necessarie | `N42E009` (72,4 MB), `N42E012` (64,9 MB), `N45E009` (106,9 MB), `N45E012` (85,0 MB): 329 MB in tutto |
| Impronta di `N45E012` | sha256 `80f665ce258f470e3d18facf5842f3451c5d66e7010d130bc2d3b1e387f8b7b4` (le altre tre: lette solo le intestazioni) |
| Formato | GeoTIFF: TIFF classico a tessere di 1024 pixel, compressione DEFLATE, un byte per pixel |
| Anno | 2021, versione v200; file immutati dal 26/10/2022 |
| Licenza | CC BY 4.0. Credito richiesto: «© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium» |

- **Si legge con la sola libreria standard**: `struct` per l'intestazione, `zlib` per le tessere. Un prototipo di 50
  righe dà gli stessi pixel di GDAL. Lettura completa a 10 m: circa 47 secondi per tessera.
- Nessun servizio restituisce i codici di classe ricampionati in testo, come faceva il server americano per
  l'originale. Esiste solo un servizio di immagini a colori, peggiore della lettura diretta.
- Classi: 10 bosco, 20 arbusteto, 30 prato, 40 coltivato, 50 edificato, 60 suolo nudo o vegetazione rada, 70 neve e
  ghiaccio, 80 acqua permanente, 90 zona umida erbacea, 100 muschi e licheni; 0 = nessun dato.
- **Il mare aperto vale 0**, non 80: lo 0 va letto come «mare o fuori copertura». Laguna di Venezia = 80; piazza
  San Marco = 50.
- Il file contiene anche versioni ridotte (da 20 m a 640 m), costruite prendendo la classe più frequente. Fino a
  40 m l'errore sulla quota di edificato è sotto 0,13 punti percentuali; oltre gli 80 m le classi minoritarie
  spariscono. Si legge la risoluzione piena: tre minuti in tutto, una volta sola.
- Non distingue latifoglie e conifere: le tre tessere di bosco dell'originale si riducono a una (si sceglie in
  Fase 1 quale, oppure si distingue per quota con una regola scritta).

## F12 — ISPRA IdroGEO (rischio frane e alluvioni)

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://idrogeo.isprambiente.it/api/pir/comuni/export?outputFormat=csv` |
| Dimensione, impronta | 3.704.852 byte, sha256 di oggi `2a009a2bf23cdf352904fdb084543667ecd82ec718849b0e5603a1dab55434f3` (file generato al momento) |
| Formato | CSV, 129 colonne, tutti i 7.899 comuni d'Italia. Il filtro per regione non funziona: si filtra dopo |
| Geografia | Confini 2024: 845 comuni nelle due regioni |
| Licenza | CC BY 4.0, con due citazioni obbligatorie (sotto) |

| | Frane | Alluvioni |
| --- | --- | --- |
| Colonna | `popfr_p3p4`: residenti in aree a pericolosità elevata e molto elevata | `pop_idr_p2`: residenti in aree a pericolosità media |
| Mappa di pericolosità | Mosaicatura ISPRA 2024 | Mosaicatura ISPRA 2020 |
| Popolazione di riferimento | Censimento 2021 (`pop_res021`) | **Censimento 2011** (`pop_res011`) |
| Totale nelle due regioni | 32.595 residenti; 480 comuni a zero | 753.741 residenti |
| Citazione richiesta | «ISPRA (2024) Pericolosità e indicatori di rischio frane – Piattaforma IdroGEO https://idrogeo.isprambiente.it» | «ISPRA (2020) Pericolosità e indicatori di rischio alluvioni – Piattaforma IdroGEO https://idrogeo.isprambiente.it» |

- I due indicatori hanno anni, basi demografiche e ordini di grandezza diversi (33 mila contro 754 mila persone), e
  le due popolazioni esposte si sovrappongono. **Raccomandazione: due lenti distinte**, non una somma.
- Per le alluvioni si propone lo scenario di pericolosità media (P2), che è completo. Lo scenario elevato
  (`pop_idr_p3`) vale `-1`, cioè «non disponibile», in tutti i 116 comuni altoatesini.
- Il valore `-1` significa dato non disponibile e diventa `null`.

## F13 — Wikidata (siti UNESCO, beni culturali, coordinate)

**Esito: OK con riserve.**

| | |
| --- | --- |
| Servizio ufficiale | `https://query.wikidata.org/sparql`, risposta JSON o CSV |
| Riserva verificata | Copia pubblica QLever: `https://qlever.dev/api/wikidata` (la usa anche swissciv) |
| Licenza | CC0. Nessun credito obbligatorio; si scrive «Wikidata (CC0), consultato il *data*» |

- **Siti UNESCO**: la ricerca per riquadro geografico risponde in 3,6 secondi con 72 elementi; poi si tengono
  quelli dentro i confini regionali. La ricerca per appartenenza amministrativa ne perde alcuni (tre componenti
  delle Dolomiti).
- **Beni culturali ordinati per versioni linguistiche di Wikipedia**: la ricerca per regione va in errore sul
  servizio ufficiale (HTTP 502 e 504); funziona per riquadro (2,9 secondi) e sulla copia QLever (4,7 secondi).
- Primi risultati nelle due regioni: basilica di San Marco (65 versioni), Palazzo Ducale (60), Santa Maria della
  Salute (46), Marmolada (45), Arena di Verona (44), Gallerie dell'Accademia (42), Orto botanico di Padova (40),
  La Rotonda (39), basilica del Santo (38), cappella degli Scrovegni (38).
- Riserve da risolvere in Fase 3, con regole scritte:
  - Il servizio ufficiale ha limitato le richieste a una al minuto durante le prove.
  - I siti seriali sono rappresentati in modi diversi: Dolomiti 9 componenti, Vicenza e ville del Palladio 25,
    Venezia e Verona due elementi ciascuna con lo stesso identificativo, Colline del Prosecco e Padova Urbs Picta
    un solo punto. Proposta: una meraviglia per sito UNESCO, senza doppioni sull'identificativo.
  - La selezione «bene culturale tutelato» lascia fuori ponte di Rialto, piazza San Marco e Canal Grande, e
    include città, montagne e parchi. Serve un elenco di tipi ammessi, come in swissciv.
  - 14 dei primi 20 sono a Venezia: serve un tetto per esagono (swissciv usa 2).

## F14 — Aree protette

**Esito: OK con riserve.**

| | |
| --- | --- |
| Fonte | Elenco ufficiale delle aree protette (EUAP), Geoportale Nazionale del Ministero dell'Ambiente |
| Indirizzo | `http://wms.pcn.minambiente.it/ogc?map=/ms_ogc/wfs/EUAP.map&service=WFS&version=1.1.0&request=GetFeature&typeName=SP.SITIPROTETTI.EUAP` |
| Dimensione, impronta | 17.350.584 byte, sha256 di oggi `8538a6e84b4281a34394b8313f909c2673da922d4999afd5b5a4aabcd6b60a16` |
| Formato | GML 3.1.1 (XML), leggibile con `xml.etree`; coordinate in ordine latitudine, longitudine |
| Anno | **VI aggiornamento EUAP, 2010**: nulla di successivo |
| Licenza | CC BY 4.0 (note legali del Geoportale; il metadato specifico dell'EUAP non è stato aperto) |

- 871 aree in Italia, 143 nel riquadro: 2 parchi nazionali (Stelvio, Dolomiti Bellunesi), 19 parchi regionali e
  provinciali, 75 riserve, 47 altre aree. Tutti i parchi attesi ci sono, con poligono e superficie.
- Riserve:
  - Solo `http://`, non `https://`.
  - **Server instabile**: 3 richieste su 8 hanno risposto HTTP 200 con un messaggio d'errore dentro. Va controllato
    il contenuto, non il codice.
  - Il filtro geografico non funziona: si scarica tutta l'Italia.
  - Due colonne di superficie in disaccordo (Dolomiti Bellunesi: 15.030 ettari da decreto, 31.011 calcolati).
    Si usa la superficie da decreto.
- Alternative scartate: la banca dati europea (CDDA) è solo GeoPackage e il suo server non risponde da qui; la
  banca dati mondiale (WDPA) vieta la ridistribuzione. **Riserva**: OpenStreetMap, selezionando i parchi per
  identificativo Wikidata (l'etichettatura è disomogenea).

## F15 — MUR, iscritti per ateneo

**Esito: FALLITO per il CSV da questo ambiente; riserva verificata.**

- Il portale dei dati aperti `https://dati-ustat.mur.gov.it/` non risponde da questo ambiente cloud (connessione
  chiusa, più tentativi). L'indirizzo del file, letto nel catalogo nazionale `dati.gov.it` e **non verificato**, è
  `https://dati-ustat.mur.gov.it/dataset/3dd9ca7f-9cc9-4a1a-915c-e569b181dbd5/resource/32d26e28-a0b5-45f3-9152-6072164f3e63/download/02_iscrittixateneo.csv`.
  Licenza dichiarata nel catalogo: pubblico dominio.
- **Riserva verificata**: le pagine «Esplora i dati» di `ustat.mur.gov.it`, una per ateneo (per esempio
  `https://ustat.mur.gov.it/dati/didattica/italia/atenei-statali/padova`). I numeri stanno dentro la pagina come
  matrice JSON. Licenza: IODL 2.0, citando «MIUR, Ufficio Statistica e Studi».
- Iscritti nell'anno accademico 2024/2025: Padova 72.543; Verona 26.322; Ca' Foscari 18.941; Trento 16.923;
  IUAV 4.821; Bolzano 3.422.
- Il dato è per ateneo, non per sede: le sedi distaccate non sono distinte.
- Coordinate degli atenei: Wikidata (F13), verificate per tutti e sei.

## F16 — Centrali elettriche

**Esito: OpenStreetMap OK con riserve; GSE Atlaimpianti FALLITO.**

- **GSE Atlaimpianti è escluso**: risponde 403 ai client automatici, è solo un'applicazione web (al momento
  dichiarata non disponibile) e i termini d'uso vietano lo scarico dei dati.
- **OpenStreetMap** (vedi F17 per il servizio): 1.183 centrali nel riquadro, ma **la potenza è scritta come
  numero solo in 221** (19%); per l'idroelettrico in 180 su 413. Con potenza indicata di almeno 10 MW: **106
  impianti** nel riquadro (83 idroelettrici, 11 a gas, 6 solari, 3 a rifiuti, 2 misti, 1 a biomassa), vicini
  compresi. La soglia esclude in silenzio le centrali senza potenza: nell'Almanacco si scrive «impianti con
  potenza indicata in OpenStreetMap».
- **Riscontro al posto del GSE**: banca dati JRC-PPDB-OPEN del Centro comune di ricerca europeo.
  `https://zenodo.org/api/records/3574566/files/JRC-PPDB-OPEN.ver1.0.zip/content` (1.296.714 byte, sha256
  `3eb7cec2c6960ae4aeff2614cd8cf732cf39ef94eb1b64f9e0af97573fd38e65`), CSV, CC BY 4.0, **dati del 2019**. Conta 113
  impianti italiani di almeno 10 MW nel riquadro, 85 idroelettrici: in linea con OpenStreetMap.
- Le banche dati aperte alternative sono ferme al 2019–2021 e riportano ancora centrali chiuse (Porto Tolle) o
  riconvertite (Fusina a carbone): non possono essere la fonte principale.

## F17 — OpenStreetMap (autostrade, ferrovie, impianti di risalita)

**Esito: OK con riserve.**

| | |
| --- | --- |
| Servizio | API Overpass, risposta JSON |
| Istanza che risponde da qui | `https://maps.mail.ru/osm/tools/overpass/api/interpreter` (VK Maps, elencata nel wiki di OpenStreetMap) |
| Istanza principale | `https://overpass-api.de/api/interpreter`: **non raggiungibile da questo ambiente cloud** (connessione chiusa, 5 tentativi su 5) |
| Licenza | ODbL 1.0. Credito: «© OpenStreetMap contributors», con link alla pagina del copyright. I file derivati restano ODbL (regola 15) |

| Tema | Filtro | Elementi | Risposta |
| --- | --- | --- | --- |
| Autostrade | `highway=motorway` | 4.906 tratti, 3.068 km di carreggiate | 5,6 MB, 14 secondi |
| Ferrovie principali | `railway=rail` + `usage=main` | 6.467 tratti, 3.315 km di binari | 9,0 MB, 17 secondi |
| Impianti di risalita | `aerialway=*` | 3.570, di cui circa 1.875 impianti veri | 3,0 MB, 28 secondi |
| Centrali | `power=plant` | 1.183 | 0,4 MB, 9 secondi |

- Il riquadro comprende Austria e regioni vicine: si filtra sui confini.
- Tra gli impianti di risalita vanno scartati stazioni, teleferiche per merci, tappeti, teleferiche antivalanga.
- È un dato vivo, senza versioni: nel manifest si conserva la data dei dati (`timestamp_osm_base`).
- Overpass accetta la richiesta in GET: `fetch.py` va bene così com'è.
- Gli estratti Geofabrik non servono: sono in formato PBF (599 MB), non leggibile con la libreria standard.
- **Da decidere** (`STATO.md`): usare l'istanza VK Maps, oppure lanciare questi download da un computer da cui
  l'istanza principale risponde.

## F18 — Eurostat, traffico di aeroporti e porti

**Esito: OK** (con un buco: Bolzano).

| | Aeroporti | Porti |
| --- | --- | --- |
| Dataset | `avia_paoa` | `mar_go_aa` |
| Chiamata | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/avia_paoa/A.PAS.PAS_CRD..TOTAL.TOTAL?format=SDMX-CSV&startPeriod=2019` | `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/mar_go_aa/A.TOTAL.THS_T.IT_0ITVCE+IT_0ITCHI?format=SDMX-CSV&startPeriod=2018` |
| Risposta | CSV, 240.582 byte | CSV, circa 3 kB |
| Anno | **2025** (aggiornato il 26/11/2026) | **2025** (aggiornato il 20/11/2026) |

- Passeggeri 2025: Venezia 11.836.223; Verona 4.008.002; Treviso 3.198.306.
- **Bolzano: la serie Eurostat si ferma al 2012.** Il dato 2025 esiste solo nel file di Assaeroporti (132.958
  passeggeri), che non dichiara una licenza: non entra in pipeline. Bolzano compare sulla mappa con passeggeri
  `null` e una nota. Trento e Padova non hanno traffico di linea.
- Merci 2025, in migliaia di tonnellate: Venezia 28.488; Chioggia 1.005.
- Condizioni di riuso: libero, anche commerciale, citando la fonte
  ([avviso sul copyright](https://ec.europa.eu/eurostat/help/copyright-notice)). Formula: «Fonte: Eurostat,
  *codice del dataset*, consultato il *data*».
- Coordinate degli aeroporti: Wikidata (codice ICAO, verificate) oppure OurAirports
  (`https://davidmegginson.github.io/ourairports-data/airports.csv`, licenza non verificata). Si usa Wikidata.
- Coordinate dei porti: l'elenco UN/LOCODE e Wikidata mettono il porto di Venezia nel centro storico, non a
  Marghera. In Fase 3 si è usato UN/LOCODE; **dal 29 novembre 2026 si usa Wikidata** (vedi l'aggiornamento della
  Fase 4). La posizione resta indicativa.

## F20 — Open Data Hub Alto Adige (versione 1.1)

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://tourism.opendatahub.com/v1/`, senza chiave, risposta JSON |
| Licenza | Scritta su ogni dato nel campo `LicenseInfo`. Si filtra con `rawfilter=eq(LicenseInfo.ClosedData,false)` |

| Dataset | Elementi | Aperti (CC0) |
| --- | --- | --- |
| Comprensori sciistici (`SkiArea`) | 37 | 35 |
| Impianti di risalita (`ODHActivityPoi`, etichetta `lifts`) | 869 | 869 |
| Comuni (`Municipality`) | 116 | 116 |

- Il filtro sulla licenza va applicato sempre: l'accesso anonimo restituisce anche 2 dati chiusi, contro quanto
  dice la documentazione.
- Copre l'Alto Adige e l'area Dolomiti Superski. I 7 comprensori Dolomiti Superski in Trentino e Veneto hanno solo
  nome e coordinate, senza chilometri di piste né numero di impianti. Il resto del Trentino e del Veneto non c'è.
- **Nomi ladini**: non esiste un campo dedicato, né qui né in ISTAT. Per la ricerca in ladino di SPEC §5 serve
  un'altra fonte, da verificare in Fase 5 (candidata: le etichette in ladino di Wikidata).

## F21 — Griglia di popolazione a 1 km, censimento 2021

**Esito: OK, con una sostituzione proposta.** Eurostat pubblica la griglia europea; ISTAT pubblica la stessa griglia
per la sola Italia in un file 150 volte più piccolo.

| | ISTAT (proposta come fonte principale) | Eurostat (riserva verificata) |
| --- | --- | --- |
| Indirizzo | `https://www.istat.it/wp-content/uploads/2023/07/GrigliaPop2021_Ind_ITA_CSV.zip` | `https://gisco-services.ec.europa.eu/census/2021/Eurostat_Census-GRID_2021_V3.zip` |
| Dimensione | 3.651.502 byte | 566.125.577 byte |
| Impronta | sha256 `a7f145cc74fef8c4cdc8c8f193dbe7dcca4de5d6856291c534cdc2ba6a5d4003` | Scaricato solo il CSV interno (49 MB) |
| Formato | Zip con un CSV: `;`, UTF-8 con BOM, 319.154 celle | Zip con CSV, GeoPackage, Parquet, GeoTIFF |
| Licenza | CC BY 4.0 | «Copyright European Union 2026»: riuso libero citando la fonte e dichiarando le modifiche |

- Stesso identificativo di cella (`CRS3035RES1000mN…E…`, metri in ETRS89-LAEA): serve la conversione LAEA →
  geografiche, da scrivere a mano con il suo test (regola 11).
- Confronto cella per cella: valori identici in 306.870 celle su 307.023. Differiscono solo 153 celle di confine,
  dove ISTAT conta la sola parte italiana ed Eurostat la somma dei paesi.
- Nessun valore riservato o negativo per l'Italia.
- La pagina indicata in SPEC §7 porta alla versione Eurostat V3 del 30 maggio 2026.

## F22 — Copernicus DEM GLO-90 (rilievo)

**Esito: OK.**

| | |
| --- | --- |
| Indirizzo | `https://copernicus-dem-90m.s3.eu-central-1.amazonaws.com/Copernicus_DSM_COG_30_N<LAT>_00_E<LON>_00_DEM/Copernicus_DSM_COG_30_N<LAT>_00_E<LON>_00_DEM.tif` |
| Tessere necessarie | 16: latitudini N44–N47, longitudini E010–E013. Esistono tutte; 73 MB in tutto |
| Impronte | `N46_00_E011_00`: sha256 `0bf8bc145ec8f14bbc35c8f04b4ddbcfa42d9a5827245c0a1f0494d5caea174c`; `N45_00_E012_00`: `9adf78772a8601d57f8562aa0d6dec84a400d941f467f2ebcc096bb6a2c8b073` |
| Formato | GeoTIFF: 1200 × 1200 valori in virgola mobile per tessera, DEFLATE con predittore |
| Versione | Rilascio 2021 (il bucket AWS non ha il rilascio più recente, 2024) |
| Licenza | Licenza gratuita Copernicus. Credito richiesto per dati rielaborati: «produced using Copernicus WorldDEM-90 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved» |

- **Si legge con la sola libreria standard**: verificato due volte, con il prototipo della ricognizione e con un
  secondo lettore scritto a parte. La tessera N46 E011 dà quote da 175,6 a 3.467,9 m, come GDAL. Meno di un secondo
  per tessera.
- Circa 990 quote per esagono di 1,5 km: abbastanza per media e dislivello.
- È un modello di **superficie**: comprende edifici e chiome degli alberi (piazza San Marco 5,9 m).
- Mare e laguna valgono 0. Ogni tessera ha una maschera delle acque (`AUXFILES/…_WBM.tif`: 0 terra, 1 mare e
  laguna, 2 lago, 3 fiume), utile per la laguna di Venezia e il Garda.
- Riserve verificate, in ordine: ETOPO 2022 dal server ERDDAP (CSV, come l'originale, ma sottostima il dislivello
  per esagono del 17%); TINITALY 1.1 dal suo servizio WCS in testo (solo Italia, CC BY 4.0).

## F23 — Natural Earth (fiumi, paesi vicini)

**Esito: OK con riserve.** Gli indirizzi dell'originale rispondono; il contenuto non basta per fiumi e laguna.

| | |
| --- | --- |
| Indirizzo | `https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/<nome>.geojson` |
| Formato | GeoJSON, versione 5.1.2 (la stessa fissata dall'originale) |
| Licenza | Pubblico dominio |

| Fiume | Scala 1:50m (originale) | Scala 1:10m | Scala 1:10m, file «Europe» |
| --- | --- | --- | --- |
| Po | sì | sì | no |
| Adige | no | sì | sì |
| Piave | no | no | sì |
| Brenta, Isarco, Tagliamento | no | no | no |

- **Tre dei sei fiumi di SPEC §4 non esistono in Natural Earth.** SPEC prevede già la riserva: OpenStreetMap,
  solo aste principali. Trovate per nome Adige, Piave, Tagliamento e Brenta; l'Isarco va cercato con il nome
  bilingue. Proposta: tutti i fiumi da OpenStreetMap, per coerenza del tracciato.
- **La laguna di Venezia è disegnata come mare aperto**, senza Lido né Chioggia. Terra e acqua si prendono dai
  confini ISTAT (F01), come dice SPEC §4; la laguna dalla classe «acqua» di WorldCover o dalla maschera delle
  acque del DEM.
- Lago di Garda: presente alla scala 1:10m.
- Paesi e regioni confinanti (solo sfondo ed etichette): Natural Earth 1:10m va bene.

---

## Aggiornamento della Fase 1 (28 novembre 2026)

Le fonti del mondo sono state scaricate davvero, tramite `pipeline/core/fetch.py`. Indirizzi, date e impronte di ogni
file sono in `web/data/sources.json` (l'Almanacco), che si rigenera da solo a ogni costruzione.

| Fonte | Modulo | File scaricati | Note |
| --- | --- | --- | --- |
| F01, confini ISTAT 2026 | `istat_boundaries` | 1 (10 MB) | Come nella prova |
| F01b, Situas | `situas` | 4 report JSON (6 MB) | Nomi e superfici ufficiali al 01/01/2026 |
| F02, ESA WorldCover | `worldcover` | 4 tessere (315 MB) | Lette a piena risoluzione, 10 m |
| F22, Copernicus DEM | `copernicus_dem` | 16 tessere (71 MB) | Tutte presenti |
| F17, OpenStreetMap, fiumi | `osm_rivers` | 1 risposta JSON (22 MB), 171 relazioni fluviali | L'istanza principale non ha risposto; ha risposto VK Maps |

Scostamenti rispetto alla ricognizione, tutti annunciati in `STATO.md`:

- **Natural Earth (F23) non è più usata.** Terra e acqua vengono dall'uso del suolo, i fiumi da OpenStreetMap, e
  l'originale non disegna i nomi dei territori confinanti: non resta nulla per cui servirebbe. Il modulo è stato
  tolto. Se in Fase 5 si vorranno le etichette dei vicini (SPEC §4), si rivaluta.
- **OpenStreetMap**: la pipeline prova prima `overpass-api.de`, poi `maps.mail.ru` (VK Maps). Il manifest registra
  quale ha risposto. La finestra richiesta è il rettangolo 10–14° E, 44–48° N.
- **Le maschere delle acque del DEM** (`AUXFILES/…_WBM.tif`) non servono: il lago si distingue dal mare con la quota
  minima dell'esagono.

---

## Aggiornamento della Fase 2 (28 novembre 2026)

Sei fonti in più scaricate tramite `pipeline/core/fetch.py`; impronte e date sono in `web/data/sources.json`.

| Fonte | Modulo | Cosa è stato scaricato | Rispetto alla ricognizione |
| --- | --- | --- | --- |
| F01b e F03, Situas | `situas` | In più: composizione e classificazione dei SLL 2021, raccordo dei codici comunali dal 31/12/2018 al 01/01/2026 | Come previsto: 57 SLL, 52 con centro in regione; 863 codici vecchi sugli 842 attuali, solo fusioni |
| F04, popolazione | `istat_population` | 7 file comunali (2019–2025) e 7 file provinciali | Le somme comunali coincidono con i totali provinciali pubblicati, in ogni anno. Il 2026 (stima) non è stato scaricato |
| F21, griglia a 1 km | `istat_pop_grid` | 1 file ISTAT (3,6 MB) | Stessa impronta della prova. 43.264 celle abitate nella finestra della mappa |
| F05, valore aggiunto | `istat_sbs` | 1 zip (6 MB) | Stessa impronta. Valore aggiunto totale oscurato in 2 comuni, come previsto |
| F06, addetti per settore | `istat_asia` | 1 risposta dell'API (79 MB), tutta Italia, 2024 | Stessa impronta della prova |
| F07, occupati residenti | `istat_census_jobs` | 1 risposta dell'API (4,6 MB), 2021 | Stessa impronta della prova |

Cose emerse:

- **L'API ISTAT è stata chiamata due volte in tutto**, a 35 secondi di distanza, senza blocchi. La pipeline ora
  impone una pausa minima di 20 secondi tra le richieste a `esploradati.istat.it`.
- **Il raccordo dei codici** copre i codici esistenti a fine 2018. I comuni nati dopo (Novella, Borgo d'Anaunia,
  Setteville…) sono codici attuali e si usano così come sono.
- **F05 arrotonda alle migliaia di euro**: la somma dei comuni di una provincia differisce dal totale provinciale
  pubblicato di qualche migliaio di euro (al massimo 5.000 €, a Padova). A Vicenza la differenza è 74.442.000 €: sono
  Arsiero e Laghi, oscurati.
- **F05 pubblica anche il valore aggiunto per SLL**: per i 49 SLL interamente dentro le due regioni la somma dei
  comuni coincide con il totale pubblicato, entro l'arrotondamento, tranne Schio (che comprende i due comuni
  oscurati). È un riscontro indipendente della composizione dei SLL e del raccordo dei codici.
- **F07 non ha la riga di un settore** in 5 comuni piccoli: in tutti i settori presenti sommano al totale, quindi il
  settore mancante vale zero.
- **Griglia di popolazione**: il 99,5% dei residenti delle celle dentro i confini finisce su esagoni di terra delle
  due regioni; il resto sta su esagoni rimasti acqua (per esempio Murano).

## Aggiornamento del 29 novembre 2026: coordinate dei comuni da Wikidata

Deciso con Filippo: il banner di ogni città sta nel centro storico del comune centrale, preso dalle coordinate del
comune in Wikidata, non più sull'esagono più popolato (Venezia cadeva su Mestre). Modulo `wikidata_comuni` (F13).
Regola rifinita lo stesso giorno: poiché alcune coordinate sono arrotondate o fuori dall'abitato, il banner va
sull'esagono più popolato del comune tra quello che contiene il punto e i sei vicini (dettagli in
`docs/DATA_CONTRACTS.md`, cities.json). Esito: 34 banner sull'esagono del punto, 18 spostati su un vicino più
popolato, nessuno senza coordinate; Venezia resta sull'isola del centro storico.

| | |
| --- | --- |
| Cosa | Una sola interrogazione SPARQL: per ogni elemento con codice Istat (P635) delle province 021–029, l'elemento, il codice, le coordinate (P625, solo i valori di rango migliore), se è istanza di «comune d'Italia» (Q747074) e le etichette in italiano, tedesco e ladino (`lld`) |
| Servizio che ha risposto | Copia QLever, `https://qlever.dev/api/wikidata`: 0,5 MB in circa 1 secondo, il 29/11/2026 alle 08:28 UTC |
| Servizio ufficiale | `https://query.wikidata.org/sparql`, chiamato una volta: dopo 60 secondi ha mandato una risposta 200 troncata da un errore Java (il suo limite di tempo per interrogazione). La prima versione dell'interrogazione chiedeva tutti i comuni d'Italia, senza filtro sul codice; il file troncato è stato scartato |
| Esito | **842 comuni su 842 con coordinate**; nessun comune senza elemento |
| Licenza | CC0. Nell'Almanacco: «Wikidata (CC0), consultato il 29 novembre 2026» |

- **Regola per i doppioni**: se più elementi hanno lo stesso codice vince l'istanza di «comune d'Italia», poi il numero
  di elemento più basso; se l'elemento ha più coordinate di rango migliore vince la coppia (longitudine, latitudine)
  più bassa. Nelle due regioni c'è **un solo caso**: il codice 027029 (Portogruaro) sta anche su un secondo elemento
  (Q21192478, non un comune); vince Q47143. Nessun elemento ha più coordinate.
- **Precisione**: 34 comuni su 842 hanno coordinate a due decimali o meno (fino a circa 500 m di arrotondamento); tra
  i comuni centrali delle città sono Vicenza, Adria e Borgo Valsugana.
- Ora l'interrogazione filtra i codici delle due regioni, per stare nel limite di tempo del servizio ufficiale; la
  pipeline controlla che ogni risposta sia un risultato SPARQL completo prima di tenerla, altrimenti la scarta e passa
  alla copia QLever. Il servizio ufficiale ha una pausa minima di 60 secondi tra le richieste.
- Le etichette in tedesco e ladino servono a una fase successiva (ricerca per nome); per ora non le usa niente. 806
  comuni hanno tutte e tre le etichette, 34 italiano e tedesco, 1 italiano e ladino, 1 solo italiano.

## Aggiornamento della Fase 3 (29 novembre 2026)

Dieci fonti in più scaricate tramite `pipeline/core/fetch.py`; impronte e date sono in `web/data/sources.json`.

| Fonte | Modulo | Cosa è stato scaricato | Rispetto alla ricognizione |
| --- | --- | --- | --- |
| F09, turismo | `istat_tourism` | 1 zip (17,1 MB); si legge `2_dati_comunali.xlsx`, foglio «Comunali annuali \| Annual data», anno 2025 | Stessa impronta della prova. 695 comuni su 842 hanno la riga; gli altri 147 sono sotto la soglia di riservatezza e restano `null` |
| Classificazione ATECO | `istat_ateco` | `https://www.istat.it/wp-content/uploads/2022/03/Struttura-ATECO-2007-aggiornamento-2022.xlsx` (116 kB) | **Fonte nuova**, non prevista nella ricognizione: dà i nomi ufficiali dei gruppi ATECO mostrati nei distretti. CC BY 4.0 |
| F17 e F16, OpenStreetMap | `osm_infrastructure` | 3 risposte Overpass: autostrade (12,1 MB), ferrovie principali (18,8 MB), centrali (0,7 MB) | Ha risposto l'istanza VK Maps; quella principale resta irraggiungibile da qui. Le risposte pesano il doppio della prova perché ora contengono la geometria di ogni tratto |
| F18, Eurostat | `eurostat_transport` | `avia_paoa` (2,3 MB), `mar_go_aa` (0,6 MB), elenco dei codici dei porti `REP_MAR` | **Chiamate cambiate**, vedi sotto |
| F13, Wikidata | `wikidata_airports` | 1 interrogazione: aeroporti italiani per codice ICAO (82 kB) | Ha risposto il servizio ufficiale |
| F13, Wikidata | `wikidata_sites` | 2 interrogazioni: siti UNESCO e componenti (10,7 MB), beni culturali per numero di pagine (0,3 MB) | La prima dal servizio ufficiale; alla seconda il servizio ufficiale ha risposto 429 (troppe richieste) e ha risposto la copia QLever |
| UN/LOCODE | `unlocode` | `https://raw.githubusercontent.com/datasets/un-locode/main/data/code-list.csv` (7,3 MB) e il suo `datapackage.json` | **Fonte nuova con due riserve**, vedi sotto |
| F16, riscontro | `jrc_ppdb` | 1 zip (1,3 MB) | Stessa impronta della prova |
| F14, aree protette | `euap` | 1 file GML (17,4 MB), tutta Italia | Stessa impronta della prova. Il primo tentativo ha ricevuto un 403 dalla rete di distribuzione del Geoportale; il secondo è andato a buon fine |
| F15, università | `mur_ustat` | 8 pagine HTML: i due elenchi regionali degli atenei e le sei pagine di ateneo | La riserva prevista (il CSV dei dati aperti non risponde da qui). Iscritti 2024/2025 identici alla prova |

Cose emerse:

- **Eurostat, aeroporti.** La chiamata non ha più `startPeriod` e chiede due misure: passeggeri trasportati
  (`PAS_CRD`, arrivi più partenze) e passeggeri in partenza (`PAS_CRD_DEP`). Serve tutta la serie per applicare una
  regola a Bolzano: un aeroporto la cui serie si è fermata resta sulla mappa senza passeggeri, con una nota, se ha dati
  negli ultimi 15 anni. Bolzano (ultimo anno 2012) resta; **Verona-Boscomantico esce**, perché la sua serie è più
  vecchia.
- **Eurostat, porti.** La chiamata chiede tutti i porti, non più i due codici scritti a mano: i porti delle due
  regioni li sceglie una regola (posizione UN/LOCODE dentro un esagono delle due regioni). Risultato: Venezia e
  Chioggia. **Porto Levante non è nella tabella** dei porti principali e quindi non compare.
- **UN/LOCODE: versione e licenza.** Il file viene dal progetto «datasets» su GitHub, che ripubblica l'elenco UNECE
  in CSV. Due riserve: l'indirizzo punta al ramo principale, quindi **non è una versione fissata** (l'impronta nel
  manifest dice quale file è stato usato); e **la licenza dei dati non è chiara**: il progetto dichiara il pubblico
  dominio solo per il proprio lavoro e rimanda a UNECE per i dati. Se ne usano solo le coordinate di due porti. Da
  decidere con Filippo (`STATO.md`).
- **UNESCO, anno di iscrizione.** In Wikidata l'anno delle Dolomiti (sito n. 1237) è 1998: stona con i numeri
  vicini, che la stessa Wikidata data tra il 2000 (n. 797) e il 2011 (n. 1363), e non è stato possibile verificarlo.
  L'elenco ufficiale (`whc.unesco.org`) risponde 403 con una pagina di verifica del browser a ogni indirizzo provato
  (`/en/list/`, `/en/list/xml/`, `/en/list/xls/`, `/en/syndication`): non è stato aggirato. Un anno di cui non ci si
  fida non si mostra: resta `null` per tutti e nove i siti e la regola lo dice.
- **Centrali.** Dentro le due regioni OpenStreetMap ha 534 centrali; 76 hanno la potenza scritta come numero, 43
  sono da 10 MW in su e finiscono sulla mappa. Il riscontro con JRC (dati 2019, stessa soglia): 76 impianti contro
  43, di cui 29 coincidono entro 3 km. La differenza sono quasi tutte centrali idroelettriche senza potenza in
  OpenStreetMap (57 in JRC, 33 sulla mappa).
- **Università.** Le pagine USTAT dei totali regionali contano gli iscritti per sede del corso, non per ateneo: per
  la meraviglia si usa il dato della pagina di ateneo, che comprende le sedi distaccate.
- **Classe ufficiale dei SLL.** La classificazione ISTAT dei sistemi locali per specializzazione era già nel file
  Situas della Fase 2: ora la mostra il pannello della città, come riscontro del distretto calcolato.

## Aggiornamento della Fase 4 (29 novembre 2026)

Cinque fonti in più e una tolta; impronte e date sono in `web/data/sources.json`.

| Fonte | Modulo | Cosa è stato scaricato | Rispetto alla ricognizione |
| --- | --- | --- | --- |
| F10, redditi | `mef_irpef` | 1 zip (1,0 MB), anno d'imposta 2024 | Stessa impronta della prova. Esattamente gli 842 comuni attuali: nessun raccordo |
| F11, altimetria | `istat_altimetry` | 1 file xlsx (1,0 MB), geografia 2021 | Stessa impronta. 845 comuni riportati a 842 |
| F12, frane e alluvioni | `ispra_idrogeo` | 1 CSV (3,7 MB), tutta Italia | Stessa impronta della prova, anche se il file è generato a richiesta. 845 comuni riportati a 842 |
| F13, Wikidata | `wikidata_ports` | 1 interrogazione (3,3 MB): gli elementi con un codice UN/LOCODE italiano | **Sostituisce `unlocode`**. Ha risposto il servizio ufficiale |
| Elenco del patrimonio mondiale | `unesco_whc` | L'elenco in XML (2,5 MB) e la pagina delle condizioni d'uso | **Solo riscontro, non ripubblicato**: vedi sotto |

Cose emerse:

- **I tre comuni nati da fusione nel 2024** (codici 024128, 025075, 028108) mancano nei file di altimetria e di
  IdroGEO, che hanno ancora i sei comuni di prima. Regole scritte, dichiarate nelle lenti: per l'altitudine la media
  pesata sulla superficie; per frane e alluvioni la somma dei residenti esposti divisa per la somma dei residenti.
- **Redditi.** Il file ha due conti delle persone: «Numero contribuenti» e la frequenza del reddito complessivo,
  più bassa del 2,2% circa. Si divide per i contribuenti, come previsto nella scheda F10.
- **Frane e alluvioni hanno basi diverse.** Le frane usano la mappa 2024 e i residenti del censimento 2021; le
  alluvioni la mappa 2020 e i residenti del **2011**. Per questo sono due lenti, ognuna con la sua avvertenza. Nelle
  due regioni nessun comune ha il valore «non disponibile» nelle due colonne usate.
- **Porti.** In Wikidata il codice UN/LOCODE (proprietà P1937) sta quasi sempre sul comune, non sul porto: è così
  per Venezia e per Chioggia. La regola: l'elemento che porta il codice contenuto nel codice Eurostat; se sono più
  d'uno vince un porto, poi un comune, poi il numero più basso. 106 porti italiani su 111 della tabella Eurostat
  trovano le coordinate; i cinque che mancano non sono vicini alle due regioni. Venezia e Chioggia restano sugli
  stessi esagoni di prima.
- **`unlocode` è stata tolta**: licenza dei dati non chiara e file non fissato a una versione.
- **Elenco UNESCO: non si può ripubblicare.** La pagina «Syndication» di `whc.unesco.org` dice: «Any republication,
  online or in any other form, of any UNESCO/WHC data requires prior written authorization». Quindi nessun dato
  dell'elenco entra in `web/data/`. Serve solo a due riscontri interni, che compaiono in `pipeline check`: i nove
  siti trovati in Wikidata sono gli stessi che l'elenco ufficiale colloca nelle due regioni; l'anno di iscrizione di
  Wikidata coincide con quello ufficiale per otto siti su nove. L'anno mostrato è quello di Wikidata, solo dove
  coincide; per le Dolomiti non è indicato.
- **Come è arrivato l'elenco UNESCO.** In Fase 3 il sito rispondeva 403 alle richieste fatte a mano da questo
  ambiente. Filippo ha scaricato l'elenco con il browser e lo ha consegnato; poi la richiesta ordinaria della
  pipeline a `https://whc.unesco.org/en/list/xml/` ha avuto risposta, con un file identico al suo (stessa impronta).
  Nel manifest c'è quindi un download normale.
- **File consegnati a mano.** Per le fonti che respingono i client automatici la pipeline ora ha un percorso
  dichiarato: il file messo in `data/manual/<fonte>/` viene copiato in `data/raw/` e registrato nel manifest con
  impronta, data di consegna, indirizzo dichiarato e la dicitura che è stato consegnato a mano. Oggi nessuna fonte
  lo usa.

---

## Aggiornamento della Fase 5 (29 novembre 2026)

Una fonte in più, per i nomi dei territori sotto la nebbia; impronta e data sono in `web/data/sources.json`.

| Fonte | Modulo | Cosa è stato scaricato | Rispetto alla ricognizione |
| --- | --- | --- | --- |
| F23, Natural Earth | `natural_earth` | `ne_10m_admin_0_countries.geojson` della versione v5.1.2 (13,3 MB) | **Torna in uso**, solo per i nomi dei Paesi confinanti. Indirizzo della scheda F23, versione fissata come nell'originale |
| F01, confini ISTAT 2026 | `istat_boundaries` | Nessun file nuovo | Il file è nazionale: dello stesso zip ora si tengono anche confine e nome delle altre regioni che entrano nel riquadro |

- **Natural Earth ha i nomi in italiano**: il campo `NAME_IT` c'è per tutti i Paesi del riquadro (Austria,
  Svizzera, Germania, Slovenia, Croazia). Pubblico dominio. Serve solo per decidere a quale Paese appartiene un
  esagono di nebbia e come si chiama: confini, terra e acqua restano quelli di ISTAT e WorldCover.
- **Regioni nel riquadro** (10–14° E, 44–48° N) secondo ISTAT: Lombardia, Friuli-Venezia Giulia, Liguria,
  Emilia-Romagna, Toscana, Marche. Sotto la nebbia della mappa, che si ferma a 15 km dai confini, ne restano tre
  con esagoni: Lombardia, Emilia-Romagna e Friuli-Venezia Giulia; e due Paesi, Austria e Svizzera (le etichette e i
  loro esagoni sono in `web/data/neighbours.json`).
- **Nomi per la ricerca**: i nomi tedeschi e ladini dei comuni vengono dall'interrogazione Wikidata già scaricata
  (`wikidata_comuni`, etichette `de` e `lld`) e dalle due forme dei nomi bilingui di Situas: nessun download nuovo.
  Molte etichette ladine di Wikidata sono copie del nome tedesco o italiano; dove coincidono si scartano.

## Aggiornamento della Fase 6 (29 novembre 2026)

- **Siti UNESCO da Wikidata, riscaricati.** Dopo la correzione della data delle Dolomiti su Wikidata, il file
  `unesco.json` di `wikidata_sites` è stato riscaricato il 29 novembre alle 18:32 UTC. Il servizio ufficiale ha
  risposto 429 (limite di richieste) e ha risposto la copia QLever, che aveva già la correzione. Quello che dice
  l'aggiornamento della Fase 3 sul servizio che aveva risposto vale per il primo download. È cambiato un solo dato
  pubblicato: l'anno delle Dolomiti, ora 2009.
- **Verifica a campione.** Venti numeri estratti a caso sono stati confrontati con i file di `data/raw/` senza usare
  la pipeline: coincidono tutti (`docs/VERIFICA.md`). Le impronte dei 78 file scaricati coincidono con i manifest.
- **Valore aggiunto per addetto.** La tavola ISTAT riporta anche un proprio rapporto, calcolato su addetti non
  arrotondati. La lente divide il valore aggiunto per gli addetti arrotondati all'unità che la tavola pubblica: nei
  comuni con pochi addetti i due valori possono scostarsi fino al 2% circa (mediana 0,02%).
