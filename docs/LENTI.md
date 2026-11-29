# Lenti: che cosa misurano e da dove vengono

Una lente colora la mappa esagono per esagono secondo un numero. Questa pagina dice, per ogni lente, che cosa
misura, di che anno è, da quale fonte viene, con quale regola è calcolata e che cosa non dice. Le stesse frasi, più
brevi, sono nel file `web/data/lenses.json` (campi `description`, `year`, `source` e `note`) e la mappa le mostra in
legenda. Il programma che le calcola è `pipeline/build/lenses.py`.

## Come un numero del comune diventa il colore di un esagono

Dieci lenti su tredici hanno il comune come unità. Il valore si calcola una volta per comune, sugli 842 comuni del
1° gennaio 2026, e poi si porta sugli esagoni come fa l'originale americano con le contee. Ogni esagono ha 7 punti di
campionamento; i residenti del 2025 di un comune si distribuiscono sui suoi esagoni in proporzione a quanti dei suoi
punti cadono in ciascuno. Un esagono tutto dentro un comune mostra il valore di quel comune; un esagono a cavallo di
più comuni mostra la loro media, pesata su quei residenti (per l'altitudine, pesata sulla superficie). Un comune senza
dato resta fuori dalla media; un esagono tutto dentro un comune senza dato resta vuoto.

Le fonti hanno confini di anni diversi. Prima di fare un rapporto, ogni dato è riportato ai confini del 2026: per i
comuni nati da una fusione si sommano i numeratori e i denominatori dei comuni fusi, mai le percentuali. Un pezzo
mancante rende vuoto il comune nuovo.

I colori vanno dal 2° al 98° percentile degli esagoni: i valori più estremi hanno il colore dell'estremo.

## Persone

**Densità abitativa** (2025; Istat, popolazione residente; Istat Situas per la superficie). Residenti al
1° gennaio 2025 per km². Sulla mappa i residenti del comune sono divisi per la superficie di terra dei suoi esagoni;
nella tabella dei comuni per la superficie ufficiale, che comprende laguna e laghi: per Venezia e per i comuni del
Garda la mappa mostra quindi una densità più alta della tabella. Non dice dove abitano le persone dentro il comune:
l'abitato e i boschi dello stesso comune hanno lo stesso colore. Va da 5,6 abitanti per km² (Laghi) a 2.230
(Padova), con mediana 142 (densità ufficiale).

**Crescita della popolazione 2019–2025** (Istat, popolazione residente). Residenti del 2025 meno residenti del 2019,
diviso residenti del 2019; il 2019 è riportato ai confini del 2026. Mette insieme nascite, morti e trasferimenti e non
dice perché un comune cresce o cala. Nei comuni piccoli poche persone fanno molti punti: il valore più alto è +28,7%
a Ponte Gardena/Waidbruck, 251 residenti; il più basso −15,1% a Zoppè di Cadore. La mediana è −0,4%. È l'unica lente
con valori negativi: i colori sono centrati sullo zero.

**Indice di vecchiaia** (2025; Istat, popolazione per età). Residenti di 65 anni e più ogni 100 residenti da 0 a 14
anni. 100 vuol dire tanti anziani quanti bambini e ragazzi. Confronta solo due fasce d'età; nei comuni con pochi
bambini cambia molto per poche nascite (Ferrara di Monte Baldo arriva a 1.417 con 6 bambini e 85 anziani). La mediana
dei comuni è 194.

## Economia

**Reddito medio dichiarato** (anno d'imposta 2024; MEF - Dipartimento delle Finanze, licenza CC BY 3.0 IT). Reddito
complessivo dichiarato ai fini IRPEF diviso il numero dei contribuenti del comune. Il file del MEF ha già gli 842
comuni del 2026. Non è il reddito delle famiglie: mancano i redditi esenti o tassati a parte (come gli affitti a
cedolare secca) e chi non presenta la dichiarazione. È una media, che pochi redditi molto alti alzano. Il MEF conta
anche quanti dichiarano un reddito complessivo, un numero un po' più basso dei contribuenti: la regola usa i
contribuenti, come deciso. Mediana 25.101 €.

**Valore aggiunto per addetto** (2023; Istat, risultati economici delle imprese a livello territoriale). Valore
aggiunto delle imprese di industria e servizi diviso i loro addetti, entrambi dalla stessa tavola. Non è il PIL né il
reddito di chi abita nel comune: mancano agricoltura, finanza e pubblica amministrazione, e in un comune piccolo un
grande stabilimento pesa molto (il valore più alto è a Carzano, 511 residenti). Arsiero e Laghi sono vuoti: Istat
oscura il loro valore aggiunto per riservatezza statistica, e non lo si ricostruisce.

**Quota di addetti nella manifattura** (2024; Istat, registro ASIA delle unità locali). Addetti della manifattura
(sezione ATECO C) diviso gli addetti di tutte le sezioni, contati dove si lavora. Conta solo le imprese: mancano
agricoltura, pubblica amministrazione e i dipendenti pubblici di scuola e sanità. Mediana 30%.

**Presenze turistiche per abitante** (2025; Istat, movimento dei clienti negli esercizi ricettivi; Istat, popolazione
residente). Notti trascorse dai clienti negli esercizi ricettivi nel 2025 diviso i residenti del 2025. Istat avverte
(nota f) che dal 2025 i dati comprendono gli alloggi privati in affitto non imprenditoriale e non sono confrontabili
con gli anni precedenti. 147 comuni su 842 sono sotto la soglia di riservatezza statistica, non hanno la riga e
restano vuoti. Va da 0,1 a 902 notti per residente (Campitello di Fassa); la mediana dei comuni pubblicati è 4,8. La
scala dei colori è logaritmica.

## Territorio

**Altitudine media** (confini 2021; Istat, altimetria dei comuni, sul modello NASADEM). La media delle quote di tutto
il territorio del comune, calcolata da Istat. Per i tre comuni nati dalle fusioni del 2024 (Santa Caterina d'Este,
Setteville, Sovizzo) è la media dei comuni fusi pesata sulla loro superficie: è una regola di questo progetto, non un
dato Istat. Comprende cime e boschi: il paese di solito sta più in basso. Va da −4 m (Loreo) a 2.496 m
(Martello/Martell).

**Bosco, Coltivi prati e pascoli, Edificato** (2021; ESA WorldCover, 10 m). Sono le lenti dell'uso del suolo,
calcolate esagono per esagono, non per comune: la quota della terra dell'esagono in ciascuna classe. È la copertura
vista dal satellite, non la destinazione urbanistica: i frutteti possono risultare bosco, un parco in città non è
edificato.

## Rischi naturali

**Popolazione in aree a pericolosità da frana** (mappa 2024, residenti 2021; ISPRA IdroGEO, licenza CC BY 4.0;
citazione: «ISPRA (2024) Pericolosità e indicatori di rischio frane – Piattaforma IdroGEO
https://idrogeo.isprambiente.it»). Residenti in aree a pericolosità elevata e molto elevata (P3 e P4) diviso i
residenti del censimento 2021 dello stesso file. Per i comuni nati dalle fusioni del 2024 si sommano esposti e
residenti dei comuni fusi. Conta chi abita dove la mappa segna un'area a rischio, non le frane avvenute né il danno
atteso. Più di metà dei comuni ha zero residenti esposti; il valore più alto è a Moso in Passiria/Moos in Passeier
(32%). In tutto 32.595 residenti esposti.

**Popolazione in aree a pericolosità da alluvione** (mappa 2020, residenti 2011; ISPRA IdroGEO; citazione: «ISPRA
(2020) Pericolosità e indicatori di rischio alluvioni – Piattaforma IdroGEO https://idrogeo.isprambiente.it»).
Residenti in aree a pericolosità idraulica media (scenario P2) diviso i residenti del **censimento 2011**, la base su
cui ISPRA calcola questo indicatore: chi abita lì da dopo il 2011 non è contato. Stesso trattamento delle fusioni. Non
è un elenco delle alluvioni avvenute. In tutto 753.741 residenti esposti; a Salgareda il 98%.

Le due lenti dei rischi mostrano la **quota** dei residenti e non il numero di persone: su una mappa di comuni che
vanno da 125 a 255.000 abitanti il numero ridisegnerebbe soprattutto la popolazione. Il numero di persone esposte è
nella tabella dei comuni (colonne `landslide_pop` e `flood_pop`). Sono due lenti distinte, come deciso, perché hanno
mappe, anni e basi di popolazione diversi e le due popolazioni esposte si sovrappongono.

## Tabelle per comuni, SLL e province

`web/data/counties.json` ha una riga per comune con tutti i valori delle lenti e i numeri da cui vengono (residenti,
contribuenti, presenze, residenti esposti). Per le città (SLL), le province e il Nord-Est lo stesso file ha un blocco
`aggregates` calcolato sommando numeratori e denominatori dei comuni, mai facendo la media delle percentuali. Un comune
senza dato rende vuoto il totale, con due eccezioni: per le province e il Nord-Est il valore aggiunto per addetto usa i
totali provinciali pubblicati da Istat, che comprendono i comuni oscurati; le presenze per abitante seguono la regola
dei distretti (notti dei comuni pubblicati diviso tutti i residenti) e sono segnate come valore minimo
(`tourism_lower_bound`) quando manca qualche comune.
