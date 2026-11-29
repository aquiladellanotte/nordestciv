# Distretti e soprannomi delle città

Questa pagina spiega, per chi non scrive codice, come la mappa decide i **distretti** di ogni città e il suo
**soprannome** ("Città della concia", "Città dell'occhiale"…). La regola scritta qui è la stessa che usa il
programma (`pipeline/build/districts.py`) e che il file `web/data/districts.json` riporta nel campo `rule`. Nessun
distretto e nessun soprannome è assegnato a mano a una città: decidono i numeri.

## Che cos'è un distretto

Una città della mappa è un sistema locale del lavoro (SLL) di Istat. Un distretto compare quando un gruppo di
attività economiche pesa in quella città molto più che in Italia. La misura è il **quoziente di localizzazione**:

> quoziente = (addetti della città in quelle attività ÷ addetti della città in tutte le attività)
> ÷ (la stessa quota per l'Italia intera)

Un quoziente di 2 vuol dire che quelle attività, nella città, pesano il doppio che in Italia. Gli addetti sono quelli
del registro Istat **ASIA delle unità locali, anno 2024**: le persone che lavorano nelle sedi delle imprese, contate
nel comune **dove lavorano** (medie annue). La città somma i suoi comuni che stanno nelle due regioni; l'Italia è il
totale nazionale dello stesso file (18.845.824 addetti). ASIA non oscura nessun valore: non ci sono minimi (≥) negli
addetti.

## La regola, in parole semplici

Le soglie sono **copiate dall'originale americano** (usaciv), come chiede SPEC §6, con **un'aggiunta di questa
mappa**: il minimo assoluto di 250 addetti del punto 3 (vedi sotto). L'originale ha soglie esplicite per tutto,
quindi la soglia di riserva di SPEC (quoziente 1,5) non è servita.

1. Un distretto **compare** se il quoziente delle sue attività è **almeno 1,25** e i suoi addetti sono **almeno
   1.000 oppure almeno l'1% degli addetti della città** (via "ampia").
2. Oppure compare se una delle sue **specialità** (un gruppo ATECO a tre cifre) ha un quoziente di **almeno 3**, con
   **almeno 5.000 addetti oppure lo 0,5% degli addetti della città**, e comunque **mai meno di 1.000** (via
   "specialità": per esempio Verona, dove la manifattura nel complesso pesa come in Italia ma la lavorazione della
   carne pesa 5,6 volte).
3. **In ogni caso il distretto di una città deve avere almeno 250 addetti**, sia che passi per la via ampia sia
   che passi per una specialità. Il minimo vale solo per le città, non per i singoli comuni. È l'unica soglia che l'originale non ha: vedi la sezione "Il minimo di 250 addetti".
4. Per essere presa in considerazione una specialità deve avere almeno 1.000 addetti e un quoziente sopra 1. La
   specialità mostrata è quella con il **quoziente più alto** tra quelle che superano la prova del punto 2 (se
   nessuna la supera, tra tutte quelle valide); a parità di quoziente vince quella con più addetti. Così vuole SPEC
   §6 ("il settore con il quoziente più alto"); l'originale sceglieva invece quella con più addetti in più della
   norma italiana, e la regola di SPEC prevale.
5. I distretti di una città si **ordinano** per addetti in più della norma italiana (addetti − addetti ÷
   quoziente; per un distretto che passa per una specialità conta la specialità con più addetti in più), come
   nell'originale; se ne tengono al massimo **5**.
6. Il **porto** richiede anche che la città abbia un esagono sull'acqua, accanto all'acqua o su un fiume della mappa.
7. Il **tipo di città** (il soprannome sul banner) viene dal distretto più forte, salvo che un altro distretto della
   città sia estremo (quoziente di almeno **6** e almeno il **3%** degli addetti): allora vince quello. Il soprannome
   è quello della **specialità** se questa ha un quoziente di almeno **3**, altrimenti quello generico del
   distretto. Una città senza distretti non ha tipo ("diversificata").

Gli stessi criteri, senza la prova dell'acqua e senza il minimo di 250 addetti del punto 3, danno i distretti di
ogni comune (blocco `counties` del file).

## Il catalogo dei distretti

L'originale usava la classificazione americana NAICS. Qui ogni distretto è tradotto nelle sezioni, divisioni e
gruppi della classificazione **ATECO 2007** che corrispondono ai codici NAICS dell'originale. I titoli ufficiali dei
codici vengono dal file della struttura ATECO 2007 (aggiornamento 2022) pubblicato da Istat.

| Distretto | Attività contate (ATECO 2007) | Specialità (gruppi a 3 cifre) | Nell'originale (NAICS) |
| --- | --- | --- | --- |
| Campus | 72 ricerca e sviluppo; 85.4 istruzione universitaria; 62 software e consulenza informatica; 58.2 edizione di software; 63.1 elaborazione dati e hosting | 72.1, 72.2, 85.4, 62.0, 58.2, 63.1 | 5417, 6113, 5415, 5132, 5182 |
| Centro finanziario | sezione K, finanza e assicurazioni | 64.1 banche, 65.1 assicurazioni, 66.1 attività ausiliarie dei servizi finanziari | 52 (specialità 5231, 524) |
| Zona industriale | sezione C, manifattura; 05 carbone; 06 petrolio e gas | tutti i 99 gruppi di C, 05 e 06 | 31-33, 211, 2121 |
| Porto | 50 trasporto marittimo e per vie d'acqua | 50.1, 50.2, 50.3, 50.4 | 483, 4883 |
| Piazza dei teatri | 90 attività creative e artistiche; 59 cinema, video e musica; 60 radio e televisione | 90.0, 59.1, 59.2, 60.1, 60.2 | 711, 512, 516 |
| Complesso per lo svago | 92 lotterie, scommesse, case da gioco; 93 attività sportive e ricreative | 92.0, 93.1, 93.2 | 713, 721 |
| Aeroporto | 51 trasporto aereo; 30.3 aeromobili e veicoli spaziali | 51.1, 51.2, 30.3 | 481, 4881, 3364 |
| Acquedotto e diga | 35 energia elettrica e gas; 36 acqua; 37 reti fognarie | 35.1, 35.2, 36.0, 37.0 | 22 |
| **Distretto turistico** (nuovo) | 55 alloggio; 56 ristorazione | 55.1, 55.2, 55.3, 55.9, 56.1, 56.2, 56.3 | — |

Cose da sapere sul catalogo:

- **Due distretti dell'originale non ci sono**: la Piazza del governo (pubblica amministrazione) e l'Accampamento
  (difesa). ASIA conta solo le imprese: non ha la pubblica amministrazione né le forze armate.
- **Il Campus conta solo le imprese**: le università statali e gli enti pubblici di ricerca non sono in ASIA. Per
  questo Padova, sede di un grande ateneo statale, ha un Campus fatto per due terzi di informatica privata (software e consulenza informatica: 7.768 addetti su
  11.843).
- **Alberghi solo nel distretto turistico.** Nell'originale gli alberghi (NAICS 721) stavano nel Complesso per lo
  svago; qui stanno nel nuovo distretto turistico, e lo svago conta solo gioco, sport e divertimento. Così nessun
  addetto è contato due volte.
- **Un solo codice contato due volte, di proposito**: la costruzione di aeromobili (30.3) sta sia nella zona
  industriale (dentro la manifattura) sia nell'aeroporto, come nell'originale (NAICS 3364).
- **Servizi portuali e aeroportuali assenti.** In ATECO i servizi dei porti (movimentazione merci, piloti) e degli
  aeroporti stanno nel gruppo 52.2 insieme ai servizi dei trasporti di terra: ASIA arriva al gruppo a tre cifre,
  quindi non si possono separare. Il Porto conta solo il trasporto per acqua (a Venezia soprattutto il trasporto di
  passeggeri per vie d'acqua interne, cioè in laguna, gruppo 50.3), l'Aeroporto solo le compagnie aeree.
- **Il distretto turistico** usa la stessa regola degli altri, sugli addetti di alloggio e ristorazione. Accanto
  mostra le **presenze turistiche per abitante** (vedi sotto). Le presenze non assegnano il distretto da sole: nei
  dati del 2025 ogni città con più di 30 notti per abitante ha già il distretto turistico per la regola degli
  addetti, e le due città senza distretto turistico con più presenze sono Borgo Valsugana (25,1 notti per abitante,
  quoziente 1,17) ed Egna (24,9; 1,07). Ristoranti e bar servono anche i residenti, per questo nelle città grandi il
  quoziente resta vicino a 1.

## Le presenze turistiche

Fonte: Istat, *Movimento dei clienti negli esercizi ricettivi*, dati comunali, **anno 2025** (l'ultimo pubblicato).
Per ogni città: notti passate dai clienti negli esercizi ricettivi dei suoi comuni, divise per i residenti di tutti i
suoi comuni nel 2025.

- **Comuni senza dato.** Istat non pubblica i comuni sotto la soglia di riservatezza statistica: nelle due regioni ne
  mancano 147 su 842 (138 tra i comuni delle 52 città). Dove manca qualche comune, la città mostra un **minimo** (≥):
  succede in 27 città su 52, quasi tutte poco turistiche (Padova 38 comuni su 47, Rovigo 12 su 34). Le città
  turistiche di montagna e del lago hanno tutti i comuni, tranne Tione di Trento (18 su 21) e Malé (12 su 13). Un
  comune mancante non vale zero: il suo dato non è noto.
- **Rottura di serie.** Dal 2025 i dati comprendono gli alloggi privati affittati in forma non imprenditoriale:
  Istat avverte che i totali non sono confrontabili con quelli degli anni precedenti. Il file lo riporta nel campo
  `tourism.flags`, e l'interfaccia lo deve dire.

## I soprannomi

I soprannomi sono parole, non dati: la tabella dice quale parola usare **se** i numeri indicano quella specialità.
Questa è l'unica tabella dei soprannomi; il programma ne ha una copia identica (`NICKNAMES` e il catalogo in
`pipeline/build/districts.py`) e il controllo della pipeline avverte se una città esce con una specialità che la
tabella non copre.

### Soprannomi generici (quando nessuna specialità ha quoziente 3 o più)

| Distretto | Soprannome |
| --- | --- |
| Campus | Città della conoscenza |
| Centro finanziario | Città della finanza |
| Zona industriale | Città delle fabbriche |
| Porto | Città portuale |
| Piazza dei teatri | Città delle arti |
| Complesso per lo svago | Città dello svago |
| Aeroporto | Città aeroportuale |
| Acquedotto e diga | Città dell'energia |
| Distretto turistico | Città turistica |

### Soprannomi delle specialità degli altri distretti

| Gruppo ATECO | Soprannome |
| --- | --- |
| 72.1, 72.2 ricerca e sviluppo | Città della ricerca |
| 85.4 istruzione universitaria | Città universitaria |
| 62.0, 58.2, 63.1 software e servizi informatici | Città del digitale |
| 64.1 banche | Città delle banche |
| 65.1 assicurazioni | Città delle assicurazioni |
| 66.1 attività ausiliarie dei servizi finanziari | Città della finanza |
| 50.1–50.4 trasporto per acqua | Città portuale |
| 90.0 attività artistiche | Città delle arti |
| 59.1 cinema e video | Città del cinema |
| 59.2 registrazioni musicali | Città della musica |
| 60.1, 60.2 radio e televisione | Città dei media |
| 92.0 lotterie, scommesse, case da gioco | Città del gioco |
| 93.1 attività sportive | Città dello sport |
| 93.2 attività ricreative | Città dello svago |
| 51.1, 51.2 trasporto aereo | Città aeroportuale |
| 30.3 aeromobili e veicoli spaziali | Città dell'aerospazio |
| 35.1 energia elettrica | Città dell'energia |
| 35.2 gas | Città del gas |
| 36.0 acqua, 37.0 reti fognarie | Città dell'acqua |
| 55.1 alberghi | Città turistica |
| 55.2 alloggi per vacanze | Città delle vacanze |
| 55.3 campeggi | Città dei campeggi |

### Soprannomi delle specialità della zona industriale

La tabella copre ogni gruppo che oggi esce come specialità del tipo di una città, più alcuni gruppi vicini. I
titoli sono quelli di Istat (struttura ATECO 2007, aggiornamento 2022), scritti con la sola iniziale maiuscola.

| Gruppo ATECO | Titolo Istat | Soprannome |
| --- | --- | --- |
| 10.1 | Lavorazione e conservazione di carne e produzione di prodotti a base di carne | Città della carne |
| 10.2 | Lavorazione e conservazione di pesce, crostacei e molluschi | Città del pesce |
| 10.3 | Lavorazione e conservazione di frutta e ortaggi | Città della frutta |
| 10.5 | Industria lattiero-casearia | Città del latte |
| 11.0 | Industria delle bevande | Città delle bevande |
| 14.1 | Confezione di articoli di abbigliamento (escluso abbigliamento in pelliccia) | Città dell'abbigliamento |
| 14.3 | Fabbricazione di articoli di maglieria | Città della maglieria |
| 15.1 | Preparazione e concia del cuoio; fabbricazione di articoli da viaggio, borse, pelletteria e selleria; preparazione e tintura di pellicce | Città della concia |
| 15.2 | Fabbricazione di calzature | Città della calzatura |
| 16.1 | Taglio e piallatura del legno | Città del legno |
| 16.2 | Fabbricazione di prodotti in legno, sughero, paglia e materiali da intreccio | Città del legno |
| 17.1 | Fabbricazione di pasta-carta, carta e cartone | Città della carta |
| 17.2 | Fabbricazione di articoli di carta e cartone | Città della carta |
| 20.6 | Fabbricazione di fibre sintetiche e artificiali | Città delle fibre sintetiche |
| 21.1 | Fabbricazione di prodotti farmaceutici di base | Città della farmaceutica |
| 23.1 | Fabbricazione di vetro e di prodotti in vetro | Città del vetro |
| 23.7 | Taglio, modellatura e finitura di pietre | Città della pietra |
| 24.1 | Siderurgia | Città dell'acciaio |
| 24.4 | Produzione di metalli di base preziosi e altri metalli non ferrosi, trattamento dei combustibili nucleari | Città dei metalli |
| 24.5 | Fonderie | Città delle fonderie |
| 25.5 | Fucinatura, imbutitura, stampaggio e profilatura dei metalli; metallurgia delle polveri | Città della forgiatura |
| 25.6 | Trattamento e rivestimento dei metalli; lavori di meccanica generale | Città della meccanica |
| 25.7 | Fabbricazione di articoli di coltelleria, utensili e oggetti di ferramenta | Città degli utensili |
| 25.9 | Fabbricazione di altri prodotti in metallo | Città dei prodotti in metallo |
| 26.5 | Fabbricazione di strumenti e apparecchi di misurazione, prova e navigazione; orologi | Città degli strumenti |
| 26.7 | Fabbricazione di strumenti ottici e attrezzature fotografiche | Città dell'ottica |
| 27.1 | Fabbricazione di motori, generatori e trasformatori elettrici e di apparecchiature per la distribuzione e il controllo dell'elettricità | Città dei motori elettrici |
| 27.2 | Fabbricazione di batterie di pile ed accumulatori elettrici | Città delle batterie |
| 27.3 | Fabbricazione di cablaggi e apparecchiature di cablaggio | Città dei cavi |
| 27.4 | Fabbricazione di apparecchiature per illuminazione | Città delle lampade |
| 27.5 | Fabbricazione di apparecchi per uso domestico | Città degli elettrodomestici |
| 27.9 | Fabbricazione di altre apparecchiature elettriche | Città degli apparecchi elettrici |
| 28.1 | Fabbricazione di macchine di impiego generale | Città delle macchine |
| 28.2 | Fabbricazione di altre macchine di impiego generale | Città delle macchine |
| 28.3 | Fabbricazione di macchine per l'agricoltura e la silvicoltura | Città delle macchine agricole |
| 28.4 | Fabbricazione di macchine per la formatura dei metalli e di altre macchine utensili | Città delle macchine utensili |
| 28.9 | Fabbricazione di altre macchine per impieghi speciali | Città delle macchine |
| 29.3 | Fabbricazione di parti ed accessori per autoveicoli e loro motori | Città della componentistica auto |
| 30.4 | Fabbricazione di veicoli militari da combattimento | Città dei veicoli militari |
| 30.9 | Fabbricazione di mezzi di trasporto n.c.a. | Città dei mezzi di trasporto |
| 31.0 | Fabbricazione di mobili | Città del mobile |
| 32.1 | Fabbricazione di gioielleria, bigiotteria e articoli connessi; lavorazione delle pietre preziose | Città dell'oro |
| 32.3 | Fabbricazione di articoli sportivi | Città degli articoli sportivi |
| 32.5 | Fabbricazione di strumenti e forniture mediche e dentistiche | Città dell'occhiale |

**Il gruppo 32.5 e gli occhiali.** ATECO non ha un gruppo a tre cifre per l'occhialeria: le montature (32.50.5) e le
lenti oftalmiche (32.50.4) stanno nel gruppo 32.5 insieme agli strumenti medico-chirurgici, agli apparecchi per
odontoiatria, alle protesi dentarie e ortopediche (32.50.1–32.50.3). ASIA si ferma alle tre cifre. Il soprannome
"Città dell'occhiale" si usa dove il gruppo 32.5 esce come specialità (Belluno, Pieve di Cadore, Agordo): sono i
luoghi dell'occhialeria bellunese, ma il numero comprende anche le altre forniture mediche.

## Le prove di plausibilità (SPEC §6)

Il controllo della pipeline (`pipeline check`, righe "plausibility") rifà queste prove sui dati pubblicati. Se una
prova non riesce lo dice con i numeri (WARN); non si forza il risultato. Con i dati attuali passano tutte.

| Attesa | Esito | Numeri |
| --- | --- | --- |
| Arzignano: concia | Passa | specialità 15.1, quoziente 29,8, 9.493 addetti; "Città della concia" |
| Montebelluna: calzatura sportiva | Passa, come calzatura | 15.2 calzature: quoziente 22,1, 4.047 addetti; "Città della calzatura". Gli articoli sportivi (32.3) hanno quoziente 20,9 ma solo 265 addetti, sotto il minimo di 1.000 per una specialità. ATECO non distingue la calzatura sportiva dalle altre |
| Belluno: occhialeria | Passa | 32.5, quoziente 48,3, 6.758 addetti; "Città dell'occhiale" |
| Pieve di Cadore: occhialeria | Passa | 32.5, quoziente 54,4, 1.368 addetti; "Città dell'occhiale" |
| Vicenza: oreficeria e meccanica | Passa | 32.1 gioielleria, quoziente 12,8, 2.857 addetti, "Città dell'oro"; meccanica (25 prodotti in metallo + 28 macchinari) quoziente 1,57, 11.174 addetti |
| Venezia: turismo e porto | Passa | distretto turistico quoziente 1,49, 32.509 addetti, 25,5 notti per abitante; porto quoziente 10,2, 5.775 addetti (specialità 50.3, passeggeri per vie d'acqua interne); "Città turistica" |
| Valli dolomitiche: turismo | Passa, 14 su 14 | i SLL che Istat classifica "turistici" nelle province di Bolzano, Trento e Belluno: Badia, Bressanone, Brunico, Castelrotto, Cortina d'Ampezzo, Malles Venosta, Malé, Merano, Primiero San Martino di Castrozza, San Candido, San Giovanni di Fassa, Silandro, Tione di Trento, Vipiteno. Tutti hanno il distretto turistico e sono "Città turistica" |
| Sponda del Garda: turismo | Passa, 3 su 3 | Lazise (quoziente 2,74, 136 notti per abitante), Malcesine (5,82; 276), Arco (2,36; 81; comprende Riva del Garda): tutti "Città turistica" |

Le valli dolomitiche sono prese con la classe ufficiale di Istat e non a mano: la lista comprende tutti i SLL
turistici delle tre province, anche quelli fuori dalle Dolomiti in senso stretto. Per il Garda si prendono i tre SLL
il cui comune centrale sta sulla sponda; i loro comuni comprendono Riva del Garda e Nago-Torbole (Arco), Bardolino,
Garda e Torri del Benaco (Lazise), Brenzone sul Garda (Malcesine).
Altre città di montagna fuori da questa lista hanno comunque il distretto turistico: Cavalese, Agordo, Pieve di
Cadore, e Asiago (turistico per Istat, ma in provincia di Vicenza).

## Il riscontro con la classe ufficiale Istat

Per ogni città il file riporta anche la classe di specializzazione che Istat assegna al SLL (`istat_class`), da
mostrare nel pannello come riscontro. Le due cose sono misurate in modo diverso (Istat usa più fonti e un suo
metodo), ma di solito vanno d'accordo: Arzignano e Montebelluna sono per Istat "Sistemi locali delle pelli, cuoio e
calzature", Belluno, Pieve di Cadore, Agordo e Vicenza "dei gioielli, degli occhiali e degli strumenti musicali",
Venezia "portuali e dei cantieri navali".

## Che cosa manca e perché

- **Pubblica amministrazione, scuola e sanità pubbliche, forze armate, agricoltura**: ASIA non le copre. Mancano due
  distretti dell'originale e il Campus non vede le università statali.
- **Stipendi** (`avg_pay`): ASIA non li ha. Sono `null`.
- **Variazione annua** (`oty_pct`): si usa un solo anno di ASIA. È `null`.
- **Servizi portuali e aeroportuali**: non separabili al livello di dettaglio di ASIA (vedi sopra).
- **Presenze di 147 comuni**: non pubblicate da Istat per riservatezza; restano sconosciute.
- **Piazza dei teatri**: con queste soglie nessuna città la ottiene.

## Soglie da rivedere (segnalazione, non modificate)

Le soglie dell'originale sono pensate per aree metropolitane americane da centinaia di migliaia di addetti. Qui ci
sono SLL con meno di 4.000 addetti (Malcesine 2.879, Primiero San Martino di Castrozza 3.167, Storo 3.627):

- Il minimo di 1.000 addetti per una specialità esclude le specialità delle città piccole: a Malcesine o Cortina
  nessun gruppo arriva a 1.000, e gli articoli sportivi di Montebelluna (265 addetti) non contano.

Sono decisioni per Filippo.

## Il minimo di 250 addetti (deciso con Filippo il 29 novembre 2026)

Con le sole soglie dell'originale, la regola dell'1% degli addetti della città faceva comparire, nei piccoli sistemi
locali alpini, distretti di poche decine di persone: il Complesso per lo svago di Malcesine con 30 addetti,
l'Acquedotto di Asiago con 63. Per questo il distretto di una città deve ora avere **almeno 250 addetti**, in qualunque
modo si qualifichi. È una deroga dichiarata a SPEC §6 ("le soglie si copiano dall'originale"), approvata da Filippo; nel file
è il campo `rule.min_district_jobs`.

Effetto sulle 52 città: i distretti passano da **88 a 71**. Ne escono 17, tutti Acquedotto e diga (10) o Complesso
per lo svago (7):

| Città | Distretto | Addetti | Quoziente |
| --- | --- | --- | --- |
| Bressanone | Acquedotto e diga | 241 | 1,48 |
| Pieve di Soligo | Acquedotto e diga | 240 | 2,35 |
| Malles Venosta | Acquedotto e diga | 156 | 3,43 |
| Pieve di Cadore | Acquedotto e diga | 86 | 1,70 |
| Silandro | Acquedotto e diga | 84 | 1,58 |
| Vipiteno | Acquedotto e diga | 85 | 1,42 |
| Primiero San Martino di Castrozza | Acquedotto e diga | 85 | 3,76 |
| Badia | Acquedotto e diga | 79 | 1,42 |
| Storo | Acquedotto e diga | 79 | 3,04 |
| Asiago | Acquedotto e diga | 63 | 1,98 |
| Tione di Trento | Complesso per lo svago | 153 | 1,50 |
| Badia | Complesso per lo svago | 104 | 1,66 |
| Cortina d'Ampezzo | Complesso per lo svago | 91 | 2,19 |
| Cavalese | Complesso per lo svago | 87 | 1,36 |
| San Giovanni di Fassa | Complesso per lo svago | 71 | 1,36 |
| Malé | Complesso per lo svago | 68 | 1,42 |
| Malcesine | Complesso per lo svago | 30 | 1,30 |

Restano 5 Acquedotti e 4 Complessi per lo svago. Nessuna città cambia tipo né distretto più forte, e nessuna resta
senza distretti per questo (l'unica città senza distretti è Egna, già prima). Le prove di plausibilità passano come
prima. Il minimo **non vale per i distretti dei singoli comuni** (blocco `counties`): in un comune di poche centinaia di
addetti un distretto di 150 persone può essere un quarto di tutto il lavoro del comune, e applicarlo toglierebbe 637
distretti comunali su 1.163, un effetto molto più grande di quello deciso. I comuni restano con 1.163 distretti in 782
comuni, come prima.

**Scelta della specialità (deciso il 29 novembre 2026).** La specialità si sceglie per quoziente più alto, come dice
SPEC §6, e non per addetti in più della norma come nell'originale. Le due regole danno la stessa specialità in tutte
le città delle prove di plausibilità; cambiano sei città: Treviso diventa "Città degli elettrodomestici" (27.5,
quoziente 9,2, 1.381 addetti; prima "Città del mobile"), Bassano del Grappa "Città dell'oro" (32.1, quoziente 10,2,
1.572 addetti; prima "Città dei prodotti in metallo"), Schio "Città delle macchine utensili" (28.4, quoziente 12,0,
1.536 addetti; prima "Città della meccanica"), Cittadella "Città della carta" (17.2, quoziente 5,8, 1.155 addetti;
prima "Città delle macchine"). A Padova e Venezia cambia la specialità ma non il soprannome, che viene da un altro
distretto.
