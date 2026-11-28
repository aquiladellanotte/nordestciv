# Stato del progetto

## Fase 0, ricognizione — chiusa il 28 novembre 2026, in attesa dell'approvazione di Filippo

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

### Decisioni che servono da Filippo

**Prima della Fase 1**

1. **Rese.** Proposta: Produzione, Scienza e Cultura dagli addetti nel luogo di lavoro (F06, 2024); Cibo dagli
   occupati residenti in agricoltura (F07, 2021). È una deroga a SPEC §6. L'alternativa lascia Scienza e Cultura
   vuote. Dettagli in `PIANO.md`, punto 7.
2. **Griglia di popolazione.** Proposta: file ISTAT al posto di Eurostat, che resta come riserva.
3. **OpenStreetMap.** Da qui risponde solo l'istanza Overpass di VK Maps (`maps.mail.ru`), elencata nel wiki di
   OpenStreetMap: i dati sono gli stessi. Va bene usarla, oppure preferisci che i download di OpenStreetMap si
   lancino dal tuo computer?
4. **Approvazione della Fase 0** e via libera alla Fase 1.

**Prima della Fase 2**

5. **Vista città, file `citizens`.** L'originale mostra file di figurine per occupazione, età, spostamenti,
   istruzione e origine. SPEC non ne parla. Proposta: nella versione 1 solo l'età; il resto nascosto.

**Prima della Fase 3**

6. **Centrali.** Proposta: OpenStreetMap come fonte, con la dicitura «impianti con potenza indicata in
   OpenStreetMap», e la banca dati JRC (2019) come riscontro al posto del GSE.
7. **Siti UNESCO seriali.** Proposta: una meraviglia per sito (Dolomiti una volta, non nove).

**Prima della Fase 4**

8. **Lente frane e alluvioni.** Raccomandazione: due lenti (undici in tutto). I due indicatori hanno anni diversi
   (2024 e 2020), popolazioni di riferimento diverse (censimento 2021 e 2011) e ordini di grandezza diversi
   (33 mila e 754 mila residenti esposti).
9. **Anno del turismo.** Proposta: 2025, ultimo disponibile, con l'avvertenza che include gli affitti privati.
   Alternativa: 2024.

**Prima della Fase 5**

10. **File unico di stringhe.** SPEC §5 lo chiede; nell'originale non esiste. Confermi l'intervento, sapendo che
    tocca quasi tutti i moduli del front end?
11. **Consiglieri.** L'Explorer resta. Gli altri nove cruscotti si disattivano nella versione 1, come prevede
    SPEC §6, oppure se ne adatta qualcuno?
12. Le decisioni aperte di SPEC §11 non ancora prese: nome pubblico e dominio, hosting e statistiche, invito al
    contatto, tedesco, lente sui gruppi linguistici.
