# Verifica a campione: venti numeri confrontati con la fonte

Criterio della Fase 6: «Venti numeri scelti a caso confrontati a mano con la fonte». Verifica fatta il 29 novembre
2026.

## Risultato

**Venti numeri su venti coincidono con la fonte**: 11 sono identici, 9 coincidono entro l'arrotondamento (all'unità,
al decimale o ai due decimali con cui la mappa li mostra). Nessun numero è in disaccordo e nessuno è rimasto senza
verifica.

**Come sono stati scelti.** L'elenco di partenza è fatto di quello che il sito mostra, cioè dei file in `web/data/`,
diviso in nove gruppi perché ogni tipo di numero abbia la sua parte: popolazione delle città (2 numeri), rese delle
città (3), cifre delle province (2), valori delle lenti per comune (5), distretti (2), meraviglie (2), aeroporti e
porti (2), centrali (1), residenti di un esagono (1). Dentro ogni gruppo l'estrazione è a caso, con il generatore
`random.Random(20261129)` di Python e un ordine fisso: chi rilancia lo script ottiene gli stessi venti numeri. Per le
lenti si sono estratti prima cinque tipi tra otto (densità o crescita o indice di vecchiaia; reddito; valore aggiunto
per addetto; quota della manifattura; presenze turistiche; altitudine; frane; alluvioni), poi un comune per tipo. Se
fosse uscito un valore vuoto si sarebbe tenuto, verificando che la fonte non lo abbia, e se ne sarebbe estratto un
altro: non è successo. Nel gruppo delle province le due estrazioni sono cadute entrambe sulla popolazione.

**Che cosa vuol dire «a mano».** Per ogni numero si è partiti dal file grezzo in `data/raw/`, così come è stato
scaricato (zip, CSV, xlsx, JSON), e lo si è letto con piccoli script scritti apposta, con la sola libreria standard
di Python, senza usare il codice della pipeline né i suoi file intermedi (`data/interim/`). Le regole per passare dal
dato della fonte al numero mostrato (somme sui comuni, rapporti, raccordo dei comuni fusi) sono quelle scritte in
`docs/RESE.md`, `docs/LENTI.md`, `docs/DISTRETTI.md` e `docs/DATA_CONTRACTS.md`. Nessun numero ha richiesto di leggere
il codice della pipeline per capire la regola. Prima di tutto si è controllato che ognuno dei 78 file grezzi abbia
ancora l'impronta sha256 scritta nel suo `manifest.json`: tutti la hanno.

## I venti numeri

| N. | Che cosa | Dove si vede | Sulla mappa | Nella fonte | File della fonte | Esito |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Residenti della città di Venezia, 2025 | Scheda della città, `#city=0525` | 611.627 | 611.627 | `istat_population/POSAS_2025_it_Comuni.zip` | coincide |
| 2 | Residenti della città di Bressanone, 2025 | `#city=0403` | 56.458 | 56.458 | `istat_population/POSAS_2025_it_Comuni.zip` | coincide |
| 3 | Resa Produzione di Feltre | `#city=0514`, resa Produzione | 4.281 | 4.281,00 | `istat_asia/asia_ul_addetti_ateco3_2024.csv` | coincide |
| 4 | Resa Cibo di Legnago | `#city=0502`, resa Cibo | 2.988 | 2.988 | `istat_census_jobs/occupati_settore_comuni_2021.csv` | coincide |
| 5 | Resa Scienza di Vicenza | `#city=0510`, resa Scienza | 13.649 | 13.649,49 | `istat_asia/asia_ul_addetti_ateco3_2024.csv` | coincide entro l'arrotondamento (unità) |
| 6 | Residenti della provincia di Belluno, 2025 | `#state=BL` | 197.708 | 197.708 | `istat_population/POSAS_2025_it_Province.zip` | coincide |
| 7 | Residenti della provincia di Vicenza, 2025 | `#state=VI` | 854.163 | 854.163 | `istat_population/POSAS_2025_it_Province.zip` | coincide |
| 8 | Valore aggiunto per addetto, Alleghe | Lente `#lens=productivity`; tabella dei comuni | 47.214 € | 47.214,44 € | `istat_sbs/Tavole.zip` | coincide entro l'arrotondamento (euro) |
| 9 | Reddito medio dichiarato, Cavalese | Lente `#lens=income`; tabella dei comuni | 27.679 € | 27.679,20 € | `mef_irpef/Redditi_…_CSV_2024.zip` | coincide entro l'arrotondamento (euro) |
| 10 | Altitudine media, Nalles/Nals | Lente `#lens=altitude`; tabella dei comuni | 620 m | 620,39 m | `istat_altimetry/Altimetria_Comuni-al-31_12_2021.xlsx` | coincide entro l'arrotondamento (metro) |
| 11 | Densità, Arzignano | Tabella dei comuni | 752,7 ab./km² | 752,67 ab./km² | `istat_population/POSAS_2025_it_Comuni.zip`, `situas/comuni_size_20260101.json` | coincide entro l'arrotondamento (decimale) |
| 12 | Presenze turistiche per residente, Vallada Agordina | Lente `#lens=tourism`; tabella dei comuni | 5,5 | 5,49 | `istat_tourism/DCSC_Occupancy_in_collective_accommodation.zip`, `istat_population/POSAS_2025_it_Comuni.zip` | coincide entro l'arrotondamento (decimale) |
| 13 | Distretto turistico di Badia: addetti e quoziente | `#city=0401`, distretti | 4.138 addetti; 5,69 | 4.137,55; 5,6907 | `istat_asia/asia_ul_addetti_ateco3_2024.csv` | coincide entro l'arrotondamento |
| 14 | Centro finanziario di Trento: addetti e quoziente | `#city=0420`, distretti | 3.037 addetti; 1,36 | 3.036,86; 1,3593 | `istat_asia/asia_ul_addetti_ateco3_2024.csv` | coincide entro l'arrotondamento |
| 15 | Versioni di Wikipedia, basilica della Salute | Meraviglia sulla mappa (Venezia) | 46 | 46 | `wikidata_sites/landmarks.json` | coincide |
| 16 | Versioni di Wikipedia, basilica di San Zeno | Meraviglia sulla mappa (Verona) | 21 | 21 | `wikidata_sites/landmarks.json` | coincide |
| 17 | Passeggeri dell'aeroporto di Venezia, 2025 | Aeroporto sulla mappa | 11.836.223 | 11.836.223 | `eurostat_transport/avia_paoa.csv` | coincide |
| 18 | Merci del porto di Venezia, 2025 | Porto sulla mappa | 28.488.000 t | 28.488 migliaia di t | `eurostat_transport/mar_go_aa.csv` | coincide |
| 19 | Potenza della centrale Marghera Azotati | Centrale sulla mappa | 236,0 MW | «236 MW» | `osm_infrastructure/power_plants.json` | coincide |
| 20 | Residenti dell'esagono 2724 (Sesto/Sexten), 2021 | Vista città di San Candido, `#city=0409&view=city` | 11 | 11,25 | `istat_pop_grid/GrigliaPop2021_Ind_ITA_CSV.zip` | coincide entro l'arrotondamento (unità) |

Tutti i percorsi sono sotto `data/raw/`. «Tabella dei comuni» è la tabella dell'Explorer (`#advisor=explorer`), che
legge `web/data/counties.json`; sulla mappa la lente mostra lo stesso valore negli esagoni che stanno tutti dentro il
comune, e una media pesata negli esagoni a cavallo di più comuni (`docs/LENTI.md`).

## Il percorso di ogni numero

**1. Venezia, 611.627 residenti** (`cities.json`, `population`). Fonte: Istat, popolazione residente al 1° gennaio
2025, `https://demo.istat.it/data/posas/POSAS_2025_it_Comuni.zip`, scaricato il 28/11/2026. Regola: somma dei
comuni del sistema locale che stanno nelle due regioni. I comuni del sistema locale di Venezia (codice 0525) vengono
dal file Situas della composizione dei sistemi locali (`situas/sll_comuni_20260101.json`, report 408, scaricato il
28/11/2026): sono 21, tutti in Veneto. Per ognuno si è presa la riga «Età» 999 (il totale del comune), colonna
«Totale». La somma è 611.627.

**2. Bressanone, 56.458 residenti.** Stesso file e stessa regola: i 14 comuni del sistema locale 0403, tutti in
provincia di Bolzano, sommano 56.458.

**3. Feltre, Produzione 4.281** (`cities.json`, `yields.production`). Fonte: Istat, registro ASIA delle unità locali,
addetti 2024, `https://esploradati.istat.it/SDMXWS/rest/data/IT1,183_285_DF_DICA_ASIAULP_3,1.0/A..LUEMPDAA..TOTAL?startPeriod=2024&endPeriod=2024`,
scaricato il 28/11/2026. Regola (`docs/RESE.md`): addetti delle sezioni B, C e F, sommati sugli 8 comuni del sistema
locale 0514. Righe con `REF_AREA` uguale al codice del comune e `ECON_ACTIVITY_NACE_2007` uguale a `B`, `C`, `F`,
colonna `OBS_VALUE`: manifattura 3.380,74, costruzioni 900,26, estrazione nessuna riga (cioè zero). Totale 4.281,00.

**4. Legnago, Cibo 2.988** (`cities.json`, `yields.food`). Fonte: Istat, censimento permanente 2021, occupati di 15
anni e più per settore e comune, `https://esploradati.istat.it/SDMXWS/rest/data/IT1,DF_DCSS_EMPLP_2_COM,1.0/A...T...`,
scaricato il 28/11/2026. Righe con `BRANCH_ECON_ACT` = `A`, `GENDER` = `T`, `AGE_CLASS` = `Y_GE15`, sui 20 comuni del
sistema locale 0502. Il file è ai confini del 2021: si è usato il raccordo dei codici Situas (report 99, dal
31/12/2018 al 01/01/2026), ma nessuno dei 20 comuni è cambiato. Somma: 2.988.

**5. Vicenza, Scienza 13.649.** Stesso file ASIA. Regola: sezioni M e J sui 27 comuni del sistema locale 0510:
9.676,51 + 3.972,98 = 13.649,49. La mappa arrotonda all'unità, come scritto in `docs/RESE.md` (gli addetti sono
medie annue con decimali).

**6. Provincia di Belluno, 197.708 residenti** (`states.json`, `population`). Fonte: Istat, popolazione residente
al 1° gennaio 2025 per provincia, `https://demo.istat.it/data/posas/POSAS_2025_it_Province.zip`, scaricato il
28/11/2026, riga del codice 025 con età 999. Il totale pubblicato è 197.708, e la somma dei 60 comuni con prefisso
025 nel file comunale dà lo stesso numero.

**7. Provincia di Vicenza, 854.163 residenti.** Come il numero 6: codice 024, totale pubblicato 854.163, uguale alla
somma dei 113 comuni.

**8. Alleghe, 47.214 € di valore aggiunto per addetto** (`counties.json`, colonna `productivity`). Fonte: Istat,
risultati economici delle imprese a livello territoriale, anno 2023, `https://www.istat.it/wp-content/uploads/2026/01/Tavole.zip`,
scaricato il 28/11/2026; file interno `1. Appendice Statistica Frame territoriale.xlsx`, foglio
`Tav.39_Comuni_Totale`, riga 3143 (codice 025003). Regola (`docs/LENTI.md`): valore aggiunto diviso addetti della
stessa tavola: 22.238 migliaia di euro ÷ 471 addetti = 47.214,44 €. Una cosa da sapere: la stessa riga ha una colonna
«Valore aggiunto per addetto» che vale 47,198 migliaia di euro, cioè 16 € in meno. Istat calcola il suo rapporto su
addetti non arrotondati; la tavola mostra gli addetti arrotondati all'unità. La mappa segue la regola scritta, quindi
il numero coincide; vedi «Cose notate» in fondo.

**9. Cavalese, 27.679 € di reddito medio dichiarato** (`counties.json`, colonna `income`). Fonte: MEF - Dipartimento
delle Finanze, redditi IRPEF per comune, anno d'imposta 2024,
`https://www1.finanze.gov.it/finanze/analisi_stat/public/v_4_0_0/contenuti/Redditi_e_principali_variabili_IRPEF_su_base_comunale_CSV_2024.zip`,
scaricato il 29/11/2026; riga 1823 del CSV (codice 022050). Regola: «Reddito complessivo - Ammontare in euro»
(92.974.444) diviso «Numero contribuenti» (3.359) = 27.679,20 €.

**10. Nalles/Nals, 620 m di altitudine media** (`counties.json`, colonna `altitude`). Fonte: Istat, altimetria dei
comuni al 31/12/2021, `https://www.istat.it/wp-content/uploads/2026/02/Altimetria_Comuni-al-31_12_2021.xlsx`,
scaricato il 29/11/2026; foglio «Comuni 31_12_2021», riga 2705 (`PRO_COM` 21055), colonna `MEDIA`: 620,39 m. Copia del
valore, arrotondato al metro. Nalles non è stato toccato da fusioni.

**11. Arzignano, 752,7 abitanti per km²** (`counties.json`, colonna `density`). Fonti: residenti al 1° gennaio 2025
(file del numero 1): 25.734; superficie ufficiale Situas (`https://situas-servizi.istat.it/publish/reportspooljson?pfun=74&pdata=01/01/2026`,
scaricato il 28/11/2026), campo `AREA_KMQ` del codice 024008: 34,1902 km². 25.734 ÷ 34,1902 = 752,67. È la densità
della tabella; sulla mappa la lente divide per la terra degli esagoni, quindi può mostrare un numero diverso, come
dice `docs/LENTI.md`.

**12. Vallada Agordina, 5,5 presenze per residente** (`counties.json`, colonna `tourism`). Fonte: Istat, movimento
dei clienti negli esercizi ricettivi,
`https://esploradati.istat.it/databrowser/DWL/Servizi/DCSC_Occupancy_in_collective_accommodation.zip`, scaricato il
29/11/2026; file interno `2_dati_comunali.xlsx`, foglio «Comunali annuali | Annual data», riga 1714 (anno 2025, codice
025062, nota «(f)»), colonna «Presenze, Totale esercizi, Totale»: 2.531 notti. Diviso i 461 residenti del 2025 (file
del numero 1) fa 5,49.

**13. Badia, distretto turistico: 4.138 addetti, quoziente 5,69** (`districts.json`, `cities.0401.districts`).
Fonte: il file ASIA del numero 3. Regola (`docs/DISTRETTI.md`): addetti delle divisioni 55 (alloggio) e 56
(ristorazione) sui 6 comuni del sistema locale (cinque altoatesini e Livinallongo del Col di Lana, veneto):
4.137,55 su 7.817,89 addetti totali (codice `0010`). Per l'Italia, righe con `REF_AREA` = `IT`: 1.752.689,47 su
18.845.823,94. Quoziente = (4.137,55 ÷ 7.817,89) ÷ (1.752.689,47 ÷ 18.845.823,94) = 5,6907.

**14. Trento, centro finanziario: 3.037 addetti, quoziente 1,36.** Stesso file e regola: sezione K sui 34 comuni del
sistema locale 0420: 3.036,86 su 78.514,29 addetti; Italia 536.275,16 su 18.845.823,94. Quoziente 1,3593.

**15. Basilica di Santa Maria della Salute, 46 versioni di Wikipedia** (`wonders.json`, `metrics.sitelinks`). Fonte:
Wikidata (CC0), interrogazione dei beni culturali servita dalla copia QLever, `wikidata_sites/landmarks.json`,
scaricata il 29/11/2026; righe dell'elemento Q52531, campo `sl`: 46 (le 5 righe dell'elemento, una per classe,
hanno tutte 46). Copia del valore, che vale alla data del download.

**16. Basilica di San Zeno, 21 versioni di Wikipedia.** Stesso file: elemento Q1763642, `sl` = 21 in tutte le sue 4
righe.

**17. Aeroporto di Venezia, 11.836.223 passeggeri nel 2025** (`infrastructure.json`, `airports[].passengers`). Fonte:
Eurostat, `avia_paoa`,
`https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/avia_paoa/A.PAS.PAS_CRD+PAS_CRD_DEP..TOTAL.TOTAL?format=SDMX-CSV`,
scaricato il 29/11/2026; riga 8221: `tra_meas` = `PAS_CRD` (passeggeri trasportati, arrivi più partenze),
`rep_airp` = `IT_LIPZ`, anno 2025, `OBS_VALUE` 11.836.223.

**18. Porto di Venezia, 28.488.000 tonnellate nel 2025** (`infrastructure.json`, `ports[].tons`). Fonte: Eurostat,
`mar_go_aa`, `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/mar_go_aa/A.TOTAL.THS_T.?format=SDMX-CSV&startPeriod=2018`,
scaricato il 29/11/2026; riga 5912: `rep_mar` = `IT_0ITVCE`, anno 2025, 28.488 migliaia di tonnellate. Regola: la
mappa le scrive in tonnellate (× 1.000), come dice il contratto.

**19. Centrale Termoelettrica di Marghera Azotati, 236,0 MW** (`resources.json`, `items[].value`). Fonte:
OpenStreetMap (ODbL) tramite Overpass, istanza VK Maps, `osm_infrastructure/power_plants.json`, scaricato il
29/11/2026, dati OpenStreetMap al 29/11/2026 13:04 UTC; elemento `way` 938457830, etichetta
`plant:output:electricity` = «236 MW». Copia del valore. Riscontro in più: la banca dati europea JRC (dati 2019,
`jrc_ppdb/JRC-PPDB-OPEN.ver1.0.zip`, `JRC_OPEN_UNITS.csv`) dà a questo impianto (unità `UP_AZOTATI_5`) la stessa
potenza, 236 MW.

**20. Esagono 2724, 11 residenti** (`world.json`, `pop`). L'esagono è nel comune di Sesto/Sexten, vicino al confine
austriaco, e fa parte della città di San Candido (vista città). Fonte: Istat, griglia di popolazione a 1 km del
censimento 2021, `https://www.istat.it/wp-content/uploads/2023/07/GrigliaPop2021_Ind_ITA_CSV.zip`, scaricato il
28/11/2026. Regola (`docs/DATA_CONTRACTS.md`, world.json): ogni cella di 1 km si divide in quattro quarti con un
quarto dei residenti ciascuno, e ogni quarto va all'esagono che contiene il suo centro. Per rifarla si sono scritte a
parte tre conversioni: dalle coordinate della griglia (ETRS89-LAEA) alle geografiche, da queste a UTM 32N, e da UTM
alla griglia di esagoni della mappa. Prima di usarle le si è provate: la prima sull'esempio ufficiale EPSG (50° N,
5° E, ritrovati a meno di un millesimo di secondo); le altre sulle città il cui banner sta esattamente sul punto di
Wikidata, ritrovate entro 50 m, cioè entro l'arrotondamento a 0,1 km di `cities.json`. Nell'esagono cadono tre quarti
della cella `CRS3035RES1000mN2619000E4501000` (15 residenti) e quarti di celle vuote: 3 × 3,75 = 11,25, che la mappa
arrotonda a 11. Il quarto rimasto fuori cade nell'esagono vicino, a 88 m dal bordo; gli altri tre stanno ad almeno
151 m dal bordo, molto più dell'incertezza delle conversioni, quindi il risultato non dipende da piccole differenze
di calcolo.

## Cose notate durante la verifica

- **Valore aggiunto per addetto (numero 8).** La lente divide il valore aggiunto per gli addetti come la tavola Istat
  li mostra, arrotondati all'unità; Istat pubblica anche il proprio rapporto, calcolato su addetti non arrotondati.
  Sugli 843 comuni con dati delle due regioni (ai confini 2023) la differenza mediana è dello 0,02%, ma nei comuni con
  pochissimi addetti arriva al 2% (Ronchi Valsugana, 17 addetti: 62.941 € contro 61.730 € della colonna Istat). Il
  numero rispetta la regola scritta; resta da decidere se mostrare invece la colonna di Istat, almeno per i comuni.
- **Interrogazione dei siti UNESCO.** `docs/FONTI.md` (aggiornamento della Fase 3) dice che la prima interrogazione
  di `wikidata_sites` ha avuto risposta dal servizio ufficiale. Il file oggi in `data/raw/wikidata_sites/unesco.json`
  è stato riscaricato il 29/11/2026 alle 18:32 UTC, dopo la correzione delle Dolomiti, e il manifest dice che ha
  risposto la copia QLever. Non cambia nessun numero, ma la scheda andrebbe aggiornata.
- **Raccordo dei codici.** Il report Situas 99 ha una riga senza codice di partenza: Misiliscemi, in Sicilia, nato nel
  2021 da una scissione. Non riguarda le due regioni, dove resta vero che dal 2019 ci sono state solo fusioni.
- Tutti i 78 file grezzi hanno l'impronta del loro manifest. `pipeline check`, fatto girare in sola lettura, dà 96
  PASS, 0 WARN, 0 FAIL.

## Che cosa il campione non copre

Venti numeri sono un assaggio, non una prova completa. Restano fuori, perché il sorteggio non li ha toccati:

- per le province, il valore aggiunto (l'Oro, che usa il totale provinciale pubblicato) e gli addetti per settore:
  entrambe le estrazioni sono cadute sulla popolazione;
- tra le rese delle città, l'Oro e la Cultura; gli occupati, la crescita e la serie degli anni;
- tra le lenti, crescita, indice di vecchiaia, quota della manifattura, frane e alluvioni, le tre lenti dell'uso del
  suolo e i valori aggregati per città e provincia di `counties.json`; nessun valore vuoto è stato estratto, quindi
  non si è verificato un `null`;
- i comuni nati dalle fusioni del 2024, dove il raccordo dei codici lavora davvero (nessuno dei comuni estratti ne è
  toccato);
- tra le meraviglie, gli anni UNESCO, le superfici dei parchi e gli iscritti delle università; Chioggia e gli altri
  aeroporti; autostrade e ferrovie; quota, rilievo e uso del suolo degli esagoni; le età di `citizens.json`;
  le presenze turistiche delle città e i soprannomi dei distretti.

## Come rifarla

Gli script sono nella cartella `docs/verifica/` di questo repository: `sample.py` estrae i venti numeri (dalla radice del repository: `python3 -I docs/verifica/sample.py .`; il risultato atteso è in `draws.txt`),
`vlib.py` contiene i lettori dei file grezzi, `v_pop.py`, `v_asia.py`, `v_census.py`, `v_sbs.py`, `v_tour.py` e
`v_hex.py` rifanno i conti, `v_sha.py` controlla le impronte. Usano solo la libreria standard e non leggono né la
pipeline né `data/interim/`. Per i numeri 9, 10, 11, 15–19 la lettura è stata fatta con comandi brevi sugli stessi
file, riportati qui sopra con riga e colonna.
