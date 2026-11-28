# Rese: cosa contano e da dove vengono

Ogni città della mappa (un sistema locale del lavoro, SLL) e ogni provincia hanno cinque "rese": Cibo, Produzione,
Oro, Scienza e Cultura. Questa pagina dice, in parole semplici, che cosa conta ciascuna, da quale fonte viene e di
quale anno è. La definizione scritta qui è la stessa che il programma usa (`pipeline/build/yields.py`) e che la
mappa mostra nell'Almanacco.

La scelta è stata concordata con Filippo il 28 novembre 2026. È una deroga a SPEC §6, che chiedeva di contare tutti
gli occupati dove vivono: la fonte comunale sui residenti (il censimento) distingue solo sei grandi settori, troppo
pochi per Scienza e Cultura (vedi `docs/PIANO.md`, punto 7).

## Le cinque rese

| Resa | Che cosa si conta | Dove si conta | Fonte | Anno |
| --- | --- | --- | --- | --- |
| Cibo | Occupati di 15 anni e più in agricoltura, silvicoltura e pesca (sezione ATECO A) | Nel comune dove la persona **abita** | Istat, censimento permanente della popolazione | 2021 |
| Produzione | Addetti delle imprese di manifattura (C), costruzioni (F) ed estrazione di minerali (B) | Nel comune dove la persona **lavora** | Istat, registro ASIA delle unità locali | 2024 |
| Scienza | Addetti delle imprese di attività professionali, scientifiche e tecniche (M) e di informazione e comunicazione (J) | Dove lavora | Istat, ASIA unità locali | 2024 |
| Cultura | Addetti delle imprese di attività artistiche, sportive, di intrattenimento e divertimento (R) | Dove lavora | Istat, ASIA unità locali | 2024 |
| Oro | Valore aggiunto delle imprese di industria e servizi, in euro | Nel comune delle unità locali delle imprese | Istat, risultati economici delle imprese a livello territoriale | 2023 |

Come si sommano:

- **Città.** Si sommano solo i comuni del SLL che stanno nelle due regioni. Se un SLL comprende comuni della
  Lombardia o del Friuli Venezia Giulia (Verona, Storo, Pieve di Cadore), quei comuni non contano e sono elencati
  nella città come `members_outside`.
- **Province.** Si sommano i comuni della provincia. Per l'Oro si usa invece il totale provinciale che Istat pubblica.
- **Nord-Est.** Si sommano tutti gli 842 comuni delle due regioni, anche i 17 che appartengono a un SLL con il centro
  fuori regione e quindi non hanno una città. Per l'Oro si usa la somma dei nove totali provinciali pubblicati.

Prima di ogni somma, ogni dato è riportato ai confini comunali del 1° gennaio 2026: i comuni che si sono fusi dopo
l'anno della fonte si sommano nel comune nuovo (SPEC §5, regola 5).

## Gli addetti per settore (`jobs`)

Il pannello di una città mostra anche gli addetti per settore. Le chiavi sono quelle dell'originale americano, così
i colori e le icone della mappa continuano a funzionare. La tabella dice a quale sezione ATECO corrisponde ognuna.

| Chiave | Nell'originale (NAICS) | Qui (sezioni ATECO 2007) | Fonte |
| --- | --- | --- | --- |
| `agriculture` | Agricoltura, silvicoltura, pesca e caccia | A | Censimento 2021, **residenti** |
| `mining` | Estrazione | B | ASIA 2024 |
| `manufacturing` | Manifattura | C | ASIA 2024 |
| `utilities` | Energia, gas, acqua | D (energia) + E (acqua, reti fognarie, rifiuti) | ASIA 2024 |
| `construction` | Costruzioni | F | ASIA 2024 |
| `trade` (chiave nuova) | `wholesale` + `retail` | G (commercio all'ingrosso e al dettaglio, riparazione di veicoli) | ASIA 2024 |
| `transportation` | Trasporti e magazzinaggio | H | ASIA 2024 |
| `accommodation` | Alloggio e ristorazione | I | ASIA 2024 |
| `information` | Informazione | J | ASIA 2024 |
| `finance` | Finanza e assicurazioni | K | ASIA 2024 |
| `real_estate` | Attività immobiliari | L | ASIA 2024 |
| `professional` | Attività professionali, scientifiche e tecniche | M | ASIA 2024 |
| `admin` | Servizi amministrativi e di supporto | N | ASIA 2024 |
| `education` | Istruzione | P, solo imprese | ASIA 2024 |
| `health` | Sanità e assistenza sociale | Q, solo imprese | ASIA 2024 |
| `arts` | Arte, spettacolo e tempo libero | R | ASIA 2024 |
| `other` | Altri servizi | S | ASIA 2024 |
| — | `management` (direzione d'impresa) | è dentro M | — |
| — | `public_admin` (pubblica amministrazione) | O: ASIA non la copre | manca |

Perché tre righe non sono uno a uno:

- **G** mette insieme ingrosso e dettaglio: non si possono separare nelle due chiavi dell'originale, quindi c'è una
  chiave nuova, `trade`. Il front end le dovrà dare un colore e un'icona.
- **D + E** finiscono in `utilities`. Nell'originale i rifiuti stavano con i servizi di supporto; qui stanno con
  acqua ed energia, perché ATECO li mette nella sezione E.
- **A** non è in ASIA. Per non lasciare l'agricoltura fuori dal pannello si usano gli occupati residenti del
  censimento 2021: è un'altra fonte, un altro anno e un altro modo di contare (dove si abita, non dove si lavora).
  L'etichetta lo dice.

## Avvertenze

- **Dove si lavora e dove si abita.** Produzione, Scienza e Cultura contano chi lavora nel SLL, anche se abita
  altrove; il Cibo conta chi abita nel SLL, anche se lavora altrove. Gli SLL sono disegnati da Istat proprio perché
  la maggior parte dei residenti lavori dentro l'area, quindi la differenza è piccola, ma esiste. Anche gli
  "occupati" del pannello (`employed`) sono residenti del censimento 2021, mentre gli addetti per settore sono del
  2024 e contati dove si lavora: le due cifre non si dividono l'una per l'altra.
- **Anni diversi.** Popolazione 2025 (crescita 2019–2025), Cibo e occupati 2021, addetti 2024, Oro 2023.
  `nation.json` li elenca nel campo `years`.
- **Solo imprese.** ASIA conta gli addetti delle imprese: mancano i dipendenti pubblici (scuola e sanità pubbliche,
  pubblica amministrazione). Per questo Istruzione e Sanità contano solo la parte privata di chi ci lavora.
- **Gli addetti sono medie annue**, con decimali: i totali per città e provincia sono arrotondati all'unità.
- **L'Oro non è il PIL.** Il valore aggiunto delle imprese esclude agricoltura, finanza e assicurazioni, pubblica
  amministrazione, famiglie e organismi extraterritoriali. Istat lo pubblica in migliaia di euro.
- **Comuni oscurati.** Istat non pubblica il valore aggiunto 2023 di Arsiero (024007) e di Laghi (024049) per
  riservatezza statistica. Non lo si ricostruisce: l'Oro della città di Schio, che li comprende, è la somma degli
  altri comuni e la città lo segnala in `gdp_suppressed`. Il totale della provincia di Vicenza pubblicato da Istat
  invece li comprende: per questo supera di 74.442.000 € la somma dei comuni. Nelle altre otto province la differenza
  tra totale pubblicato e somma dei comuni è di pochi migliaia di euro (al massimo 5.000 €, a Padova), cioè
  l'arrotondamento della fonte.
- **Cambi di territorio senza cambio di codice** (Arsiero ↔ Laghi nel 2024, Bressanone → Varna nel 2025) non si
  possono correggere nei dati per comune.
- **Che cosa manca.** Reddito mediano, affitto, valore delle case, disoccupazione e incidenza dell'affitto non hanno
  una fonte comunale aperta usata in questa versione: sono vuoti (`null`). Manca anche il valore aggiunto per
  settore (`gdp_by_industry`). Nel pannello delle persone (`citizens.json`) c'è solo la riga dell'età: professioni,
  spostamenti verso il lavoro, titolo di studio e luogo di nascita sono vuoti nella versione 1.
