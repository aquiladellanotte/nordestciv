# Stato del progetto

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

### Decisioni che servono da Filippo

**Prima della Fase 3**

1. **Centrali.** Proposta: OpenStreetMap come fonte, con la dicitura «impianti con potenza indicata in
   OpenStreetMap», e la banca dati JRC (2019) come riscontro al posto del GSE.
2. **Siti UNESCO seriali.** Proposta: una meraviglia per sito (Dolomiti una volta, non nove).

**Prima della Fase 4**

3. **Lente frane e alluvioni.** Raccomandazione: due lenti (undici in tutto).
4. **Anno del turismo.** Proposta: 2025, con l'avvertenza che include gli affitti privati. Alternativa: 2024.

**Prima della Fase 5**

5. **File unico di stringhe.** SPEC §5 lo chiede; nell'originale non esiste. Confermi l'intervento?
6. **Consiglieri.** Quali tenere oltre all'Explorer?
7. **Etichette dei vicini** (Lombardia, Emilia-Romagna, Friuli Venezia Giulia, Austria, Svizzera): le aggiungo?
8. **Residenti nella vista città:** nascondere gli esagoni senza residenti?
9. Le decisioni aperte di SPEC §11: nome pubblico e dominio, hosting e statistiche, invito al contatto, tedesco,
   lente sui gruppi linguistici.

### Decisioni già prese

Il 29 novembre 2026, dopo la Fase 2:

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
