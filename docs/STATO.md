# Stato del progetto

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

### Decisioni che servono da Filippo

**Prima della Fase 2**

1. **Vista città, file `citizens`.** L'originale mostra file di figurine per occupazione, età, spostamenti,
   istruzione e origine. SPEC non ne parla. Proposta: nella versione 1 solo l'età; il resto nascosto.
2. **Aspetto del mondo.** Se rilievo, bosco o numero di fiumi non ti convincono guardando la mappa, le soglie sono
   costanti in testa a `pipeline/build/world.py` e si cambiano in un minuto (più 4 di ricostruzione).

**Prima della Fase 3**

3. **Centrali.** Proposta: OpenStreetMap come fonte, con la dicitura «impianti con potenza indicata in
   OpenStreetMap», e la banca dati JRC (2019) come riscontro al posto del GSE.
4. **Siti UNESCO seriali.** Proposta: una meraviglia per sito (Dolomiti una volta, non nove).

**Prima della Fase 4**

5. **Lente frane e alluvioni.** Raccomandazione: due lenti (undici in tutto). I due indicatori hanno anni diversi
   (2024 e 2020), popolazioni di riferimento diverse (censimento 2021 e 2011) e ordini di grandezza diversi
   (33 mila e 754 mila residenti esposti).
6. **Anno del turismo.** Proposta: 2025, ultimo disponibile, con l'avvertenza che include gli affitti privati.
   Alternativa: 2024.

**Prima della Fase 5**

7. **File unico di stringhe.** SPEC §5 lo chiede; nell'originale non esiste. Confermi l'intervento, sapendo che
   tocca quasi tutti i moduli del front end?
8. **Consiglieri.** L'Explorer resta. Gli altri nove cruscotti si disattivano nella versione 1, come prevede
   SPEC §6, oppure se ne adatta qualcuno?
9. **Etichette dei vicini** (Lombardia, Emilia-Romagna, Friuli Venezia Giulia, Austria, Svizzera): le aggiungo?
10. Le decisioni aperte di SPEC §11 non ancora prese: nome pubblico e dominio, hosting e statistiche, invito al
    contatto, tedesco, lente sui gruppi linguistici.

### Decisioni già prese (28 novembre 2026)

- Rese: Produzione, Scienza e Cultura dagli addetti nel luogo di lavoro (F06, 2024); Cibo dagli occupati residenti
  in agricoltura (F07, 2021). Deroga a SPEC §6, approvata.
- Griglia di popolazione: file ISTAT al posto di Eurostat, che resta come riserva. Approvato.
- OpenStreetMap: si prova prima l'istanza principale, poi VK Maps; il manifest registra quale ha risposto.
- Territorio (Veneto + Trentino-Alto Adige) ed esagoni (1,5 km): confermati.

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
