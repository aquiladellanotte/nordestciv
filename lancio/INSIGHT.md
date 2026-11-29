# Dieci fatti dalla mappa

Fatti estratti dai dati pubblicati in `web/data/`, per scrivere i post di lancio. Ogni numero è copiato o calcolato
da quei file con uno script di verifica (Python, sola libreria standard, legge solo `web/data/`; non fa parte del
repository); nessun numero viene da altre parti. Per ricontrollarli basta il campo indicato in «Dove». I link aprono la vista della mappa su `https://nordest.virtualux.it/`.

Come leggere i termini:

- **città** è un sistema locale del lavoro (SLL) di Istat: un'area di più comuni, più grande del comune che le dà il
  nome. Nei link è `#city=<codice SLL>`.
- **addetti** sono le persone che lavorano nelle unità locali delle imprese, contate dove lavorano (registro ASIA). Non
  ci sono i dipendenti pubblici.
- **quoziente di localizzazione** (QL): la quota di addetti di un'attività nella città divisa per la stessa quota in
  Italia. 1 vuol dire «come in Italia», 10 vuol dire dieci volte.

---

## 1. Agordo, l'occhiale

**Fatto.** Nel 2024, nel sistema locale di Agordo (16.846 residenti), la fabbricazione del gruppo ATECO 325, che
comprende gli occhiali, conta 4.349 addetti: il 46,5% di tutti gli addetti delle imprese della zona e 130,5 volte la
quota italiana, il quoziente più alto di tutte le 52 città della mappa.

- **Fonte**: «Addetti delle unità locali delle imprese per comune e gruppo Ateco 2007, anno 2024» (Istat, ASIA).
  Regola: 4.349 addetti del gruppo 325 ÷ 9.345 addetti di tutte le attività del SLL = 46,5%; il QL è quello calcolato
  dalla pipeline sugli addetti italiani.
- **Vista**: https://nordest.virtualux.it/#city=0511
- **Avvertenza**: il nome ufficiale del gruppo 325 è «strumenti e forniture mediche e dentistiche»; che qui siano
  occhiali lo dicono la tabella dei soprannomi della mappa e la classe Istat del SLL («sistemi locali dei gioielli,
  degli occhiali e degli strumenti musicali»), non il codice da solo.
- **Dove**: `districts.json` → `cities["0511"].top[0]` (`naics` 325, `emp` 4349, `lq` 130.47), `cities["0511"].emp`
  (9345), `cities["0511"].istat_class`; residenti in `cities.json`, voce `id` 0511, `population`.

Per confronto, lo stesso gruppo ha QL 54,4 nel SLL di Pieve di Cadore e 48,3 in quello di Belluno (stesso file,
`cities["0515"]` e `cities["0512"]`).

## 2. Il «porto» di Venezia è il trasporto passeggeri in laguna

**Fatto.** Nel 2024, dei 5.775 addetti del distretto «porto» del sistema locale di Venezia, 4.824 lavorano nel
trasporto di passeggeri per vie d'acqua interne: 69,6 volte la quota italiana, il secondo quoziente più alto della
mappa dopo l'occhiale di Agordo.

- **Fonte**: «Addetti delle unità locali delle imprese per comune e gruppo Ateco 2007, anno 2024» (Istat, ASIA). Il
  distretto «porto» somma la divisione ATECO 50 (trasporto marittimo e per vie d'acqua); il gruppo 503 è la sua
  specialità.
- **Vista**: https://nordest.virtualux.it/#city=0525
- **Avvertenza**: sorprende per come è costruita la misura: il distretto conta chi lavora sulle barche, e in laguna
  sono soprattutto passeggeri, secondo il resoconto della Fase 3. I servizi portuali (movimentazione merci, agenzie) stanno in un altro gruppo ATECO e
  non si contano; le merci del porto sono nello strato dei porti (28.488.000 t nel 2025, `infrastructure.json` →
  `ports`).
- **Dove**: `districts.json` → `cities["0525"].districts`, voce `id` «harbor» (`emp` 5775, `sub` 503, `sub_emp` 4824,
  `sub_lq` 69.59).

## 3. Lazise: il Garda, ma anche la pietra

**Fatto.** Il sistema locale di Lazise è una «Città turistica» sulla mappa, ma la sua specialità più forte è il taglio,
la modellatura e la finitura di pietre: 1.778 addetti nel 2024, 37,8 volte la quota italiana; Istat infatti lo
classifica tra i «sistemi locali dei materiali da costruzione e della ceramica».

- **Fonte**: «Addetti delle unità locali delle imprese per comune e gruppo Ateco 2007, anno 2024» (Istat, ASIA); per
  la classe, «Situas: codici, denominazioni, superfici, sistemi locali del lavoro e variazioni dei comuni» (Istat).
- **Vista**: https://nordest.virtualux.it/#city=0501
- **Avvertenza**: il SLL di Lazise comprende 15 comuni, tra cui Sant'Ambrogio di Valpolicella, Dolcè e Rivoli
  Veronese, non solo la riva del lago; il dato del gruppo è per l'intero SLL e non dice in quale comune lavorano quegli
  addetti.
- **Dove**: `districts.json` → `cities["0501"].top[0]` (`naics` 237, `emp` 1778, `lq` 37.84),
  `cities["0501"].istat_class.group_name`; i comuni in `cities.json`, voce `id` 0501, `counties`.

## 4. Cavallino-Treporti, più notti di Verona

**Fatto.** Nel 2025 Cavallino-Treporti, 13.186 residenti, ha registrato 6.788.821 presenze negli esercizi ricettivi:
più del doppio del comune di Verona (3.300.780) e seconda in tutto il Nord-Est solo a Venezia (12.925.741).

- **Fonte**: «Movimento dei clienti negli esercizi ricettivi, dati comunali, anno 2025» (Istat). Rapporto: 6.788.821 ÷
  3.300.780 = 2,06. Per abitante sono 514,9 notti (presenze 2025 ÷ residenti al 1° gennaio 2025).
- **Vista**: https://nordest.virtualux.it/#lens=tourism&at=181,196,3
- **Avvertenza**: Istat avverte (nota f) che dal 2025 i dati comprendono gli alloggi privati in affitto non
  imprenditoriale e non sono confrontabili con gli anni precedenti; 147 comuni su 842, sotto la soglia di riservatezza,
  non sono pubblicati.
- **Dove**: `counties.json` → `rows`, riga con `geoid` 027044 (colonne `nights`, `population`, `tourism`); righe
  023091 (Verona) e 027042 (Venezia), colonna `nights`.

## 5. L'Università di Padova vale le altre cinque insieme

**Fatto.** Nell'anno accademico 2024/2025 l'Università di Padova ha 72.543 iscritti: più delle altre cinque
università con sede in Veneto e Trentino-Alto Adige messe insieme (70.429) e il 50,7% di tutti i 142.972 iscritti.

- **Fonte**: «MUR, Ufficio Statistica e Studi: iscritti per ateneo». Regola: 26.322 (Verona) + 18.941 (Ca' Foscari)
  + 16.923 (Trento) + 4.821 (Iuav) + 3.422 (Bolzano) = 70.429; 72.543 ÷ 142.972 = 50,7%.
- **Vista**: https://nordest.virtualux.it/#at=135,202,3 (l'icona dell'università è sull'esagono di Padova)
- **Avvertenza**: il dato è per ateneo e comprende gli iscritti delle sedi distaccate, ovunque siano; le università
  sono le sei con sede nelle due regioni nell'elenco del Ministero.
- **Dove**: `wonders.json` → `wonders`, voci con `rule` «university», campo `metrics.enrolled`;
  `wonders.json` → `national.enrolled` (142972).

## 6. Alluvioni: in quota la provincia di Trento supera Venezia

**Fatto.** Tra le nove province, la quota più alta di residenti in aree a pericolosità media da alluvione è quella di
Trento, 25,9% (136.121 persone), più di Venezia (23,0%) e di Padova (19,7%); nel Nord-Est sono 753.741 residenti, il
12,8%.

- **Fonte**: «IdroGEO, pericolosità e indicatori di rischio frane e alluvioni per comune» (ISPRA, mosaicatura 2020).
  Regola: residenti in aree a pericolosità idraulica media (scenario P2) ÷ residenti del censimento 2011 su cui ISPRA
  calcola l'indicatore, sommati per provincia.
- **Vista**: https://nordest.virtualux.it/#lens=flood&state=TN
- **Avvertenza**: la base è il censimento **2011** (chi abita lì da dopo non è contato) e la mappa è del 2020; è lo
  scenario di pericolosità media, non un elenco delle alluvioni avvenute. In numero di persone Venezia (194.976) e
  Padova (181.851) restano davanti a Trento.
- **Dove**: `counties.json` → `aggregates.states` (colonne `flood` e `flood_pop`, nell'ordine di
  `aggregates.columns`) e `aggregates.nation`; lente `flood` in `lenses.json`.

## 7. Stessa montagna, età opposte

**Fatto.** Al 1° gennaio 2025 il sistema locale di Pieve di Cadore ha 346,6 residenti di 65 anni e più ogni 100 sotto
i 15 anni, il valore più alto delle 52 città; quello di Bressanone, con quasi la stessa altitudine media (1.560 m
contro 1.577 m), ha il più basso: 115,5. La media del Nord-Est è 201,5.

- **Fonte**: «Popolazione residente al 1° gennaio per età, sesso e stato civile (POSAS), comuni e province» (Istat);
  per le quote «Altimetria dei comuni, confini al 31/12/2021» (Istat). Regola: residenti di 65+ anni ÷ residenti di
  0–14 anni × 100, sommando i comuni della città.
- **Vista**: https://nordest.virtualux.it/#lens=old_age&city=0515 (e `#lens=old_age&city=0403` per Bressanone)
- **Avvertenza**: l'indice confronta solo due fasce d'età; il SLL di Pieve di Cadore ha un comune in Friuli Venezia
  Giulia che non è contato. L'altitudine è la media di tutto il territorio, non la quota dei paesi.
- **Dove**: `counties.json` → `aggregates.cities["0515"]` e `aggregates.cities["0403"]` (colonne `old_age` e
  `altitude`); `aggregates.nation`.

## 8. Le sei città che crescono di più sono in Alto Adige

**Fatto.** Tra il 1° gennaio 2019 e il 1° gennaio 2025 le sei città cresciute di più sono tutte in provincia di
Bolzano, guidate da Bressanone (da 54.534 a 56.458 residenti, +3,5%), mentre il Nord-Est nel complesso ha perso lo
0,3%.

- **Fonte**: «Popolazione residente al 1° gennaio per età, sesso e stato civile (POSAS), comuni e province» (Istat).
  Regola: (residenti 2025 − residenti 2019) ÷ residenti 2019, con il 2019 riportato ai confini comunali del 2026.
- **Vista**: https://nordest.virtualux.it/#lens=growth&state=BZ
- **Avvertenza**: la variazione mette insieme nascite, morti e trasferimenti e non dice perché un'area cresce. Le sei
  sono Bressanone, Malles Venosta, Silandro, Vipiteno, Brunico e Merano (da +3,5% a +2,4%); la settima è Legnago
  (+1,7%).
- **Dove**: `cities.json` → voce `id` 0403, `pop_series` e `growth`; `counties.json` → `aggregates.cities` (colonna
  `growth`) e `aggregates.nation` (−0.0032).

## 9. Treviso, il reddito dichiarato più alto tra i grandi comuni veneti

**Fatto.** Nell'anno d'imposta 2024 Treviso ha il reddito medio dichiarato più alto tra i comuni veneti con almeno
20.000 residenti: 32.195 € per contribuente, contro 31.737 € a Padova, 29.410 € a Verona, 28.823 € a Vicenza e
27.800 € a Venezia.

- **Fonte**: «Dichiarazioni IRPEF su base comunale, anno d'imposta 2024» (MEF - Dipartimento delle Finanze). Regola:
  reddito complessivo dichiarato ÷ numero dei contribuenti del comune.
- **Vista**: https://nordest.virtualux.it/#lens=income&at=162,173,3
- **Avvertenza**: è il reddito dichiarato al fisco per contribuente, non quello delle famiglie, ed è una media che
  pochi redditi alti alzano. La soglia di 20.000 residenti è una scelta di questo elenco: tra tutti i comuni veneti il
  primo è San Vito di Cadore (41.554 €, 1.916 residenti); con l'Alto Adige, Bressanone (33.035 €) supera Treviso.
- **Dove**: `counties.json` → `rows`, colonna `income`, righe `geoid` 026086, 028060, 023091, 024116, 027042.

## 10. Dodici comuni sotto il livello del mare

**Fatto.** Dodici comuni hanno un'altitudine media sotto il livello del mare, sette in provincia di Rovigo, quattro in
quella di Venezia e uno in quella di Padova: il più basso è Loreo (−4 m) e tra loro c'è Chioggia (−1 m, 47.265
residenti); all'altro capo Martello/Martell arriva a 2.496 m.

- **Fonte**: «Altimetria dei comuni, confini al 31/12/2021» (Istat, sul modello altimetrico NASADEM).
- **Vista**: https://nordest.virtualux.it/#lens=altitude&state=RO
- **Avvertenza**: è la media delle quote di tutto il territorio del comune calcolata da Istat, in metri interi; non è
  la quota del centro abitato. Per i tre comuni nati da fusioni nel 2024 la media è ricostruita dalla pipeline (nessuno
  dei tre è tra questi dodici).
- **Dove**: `counties.json` → `rows`, colonna `altitude` (valori sotto 0: Loreo, Cavarzere, Cona, Porto Tolle, Porto
  Viro, Taglio di Po, Adria, Ariano nel Polesine, Chioggia, Corbola, Correzzola, Eraclea); `geoid` 021049 per Martello.

---

## Fatti esaminati e scartati

| Fatto | Perché no |
| --- | --- |
| Campitello di Fassa, 901,9 presenze per residente (2025), il valore più alto | Comune di 674 residenti: un record dovuto al denominatore piccolo |
| Dambel, reddito medio più basso (13.391 €) | 396 residenti: un primato di un comune minuscolo, facile da leggere male |
| Carzano, valore aggiunto per addetto più alto (183.525 € nel 2023) | 511 residenti: la lente stessa avverte che un grande stabilimento pesa molto in un comune piccolo |
| Ponte Gardena, crescita +28,7% (2019–2025) | 251 residenti: poche persone fanno molti punti |
| Ferrara di Monte Baldo, indice di vecchiaia 1.417 | 280 residenti; l'indice si muove molto con pochi bambini |
| Salgareda, 97,9% dei residenti in aree a pericolosità da alluvione | Un solo comune, su base 2011: rischia di essere letto come allarme locale; il fatto 6 dà il quadro per provincia |
| Alluvioni contro frane: 753.741 residenti esposti contro 32.595 (23 volte) | Confronta due livelli di pericolosità diversi (P2 contro P3–P4) e due censimenti (2011 contro 2021): l'avvertenza sarebbe più lunga del fatto |
| Bolzano, valore aggiunto per addetto più alto tra i comuni da 20.000 residenti (95.977 € nel 2023; il SLL 86.278 €) | Il valore aggiunto è assegnato alle unità locali delle imprese e non è il PIL: senza dati per impresa (che la mappa non ha) il lettore cerca una causa che i dati non danno |
| Agordo, valore aggiunto per addetto più alto delle 52 città (100.362 €) | Stessa ragione, in un SLL di 16.846 residenti; il fatto 1 dice già quanto conta l'occhiale |
| Bolzano, seconda densità dopo Padova (2.038 contro 2.230 abitanti per km²) | Dipende dalla superficie ufficiale, che per Venezia comprende la laguna (596 per km²), mentre la lente della mappa usa la terra degli esagoni: due numeri diversi per la stessa parola |
| Il SLL di Arzignano (207.901 residenti) più popoloso di quello di Bolzano (190.339) | Effetto della composizione Istat (32 comuni contro 16): dice come sono disegnati gli SLL più che com'è il territorio |
| Centrali: 33 idroelettriche su 43, 2.557 MW su 5.526 | Solo 76 delle 534 centrali di OpenStreetMap nelle due regioni hanno la potenza indicata: il totale non è la potenza installata |
| Aeroporto di Venezia, 11.836.223 passeggeri nel 2025; porto di Venezia quinto in Italia per merci | Veri ma noti; per Bolzano non c'è il dato dal 2012 |
| Verona «Città della carne» (lavorazione delle carni, QL 5,6) | Il soprannome esce dalla regola ma suona come una battuta su Verona: fuori contesto si legge male |
| Venezia comune, −4,0% di residenti dal 2019 al 2025 | Noto; e la tabella dà il tasso, non il numero di persone perse: andrebbe ricalcolato a ritroso, non è un numero pubblicato |
| Bolzano, il comune con più residenti in aree a pericolosità da frana (2.220) | È il 2,1% dei residenti: «la città più a rischio frana» sarebbe un titolo fuorviante |
| Treviso, solo il 7,95% di addetti nella manifattura contro il 35,3% della provincia | Effetto comune capoluogo, atteso; poco sorprendente |
