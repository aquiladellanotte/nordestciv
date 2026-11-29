// Every text of the interface, in one place (SPEC section 5: "Testi dell'interfaccia in italiano, in un unico file di
// stringhe"). Code and comments stay in English; only the text values are Italian.
//
// HOW TO CORRECT A SENTENCE
//   Find it below and change the words between the quotes. Leave the {names} in braces where they are: the program
//   fills them in ("{n} esagoni" becomes "12 esagoni"). Keep the quotes, commas and braces as they are.
//
// CONVENTIONS (for whoever adds texts)
//   * Keys are plain English words in camelCase, grouped in one section per area of the interface (topbar, search,
//     help, panel, lenses, almanac, share, map...). A text is read with t("section.key"), e.g. t("topbar.share").
//   * Parameters: write {name} in the text and pass {name: value}: t("legend.noData", {n: 12}). A number is printed
//     with the Italian thousands point when it is a whole number (1234 → "1.234"); format anything else yourself
//     with format.js (money, pct, dec, compact) and pass the resulting string. Pass years as strings
//     (String(2025)), or they would read "2.025".
//   * Plurals: write an object {one: "...", other: "..."} and pass the count as `n`:
//     t("panel.plants", {n: 1}) → "1 centrale", t("panel.plants", {n: 3}) → "3 centrali". `zero` is optional.
//   * Plain text vs HTML: t() returns plain text; escape it (format.js esc) before putting it into HTML, as with any
//     other text. Keys whose name ends in "Html" hold markup written here (links, bold); t() escapes the parameters
//     put into them, unless a parameter is wrapped in raw() because it is markup itself.
//   * What does NOT go here: texts that come from the data files (names of places, lenses, yields' descriptions,
//     sources: they are written in Italian by the pipeline), numbers, dates and money (format.js), ids, URLs of data
//     files, CSS class names. The page's <head> (title, description, link-preview tags) and the "loading" line must
//     work before any script runs, so web/index.html repeats `site.title`, `site.description` and `loading`: change
//     them in both places.
//   * Sections `advisors`, `cityView` and `layers` belong to those extensions (web/js/ext/...): they fill them in.
//
// A SECOND LANGUAGE (not in version 1): copy the `it` object into a new one with the same keys (e.g. `de`), translate
// the values, and point STRINGS at it. Nothing else in the code needs to change.
import { dec } from "./format.js";

const it = {
  // --- the site: name, address, credits, contact ------------------------------------------------------------------
  site: {
    // Public name shown in the top bar, the page title and the shared images (a working name: change it here).
    name: "Nord-Est",
    title: "Nord-Est · Mappa strategica di Veneto e Trentino-Alto Adige",
    description: "Una mappa di città, province e comuni di Veneto e Trentino-Alto Adige, costruita con i dati pubblici di Istat e di altre fonti ufficiali.",
    subtitle: "Mappa strategica di Veneto e Trentino-Alto Adige",
    brandTitle: "Nord-Est: Veneto e Trentino-Alto Adige",
    url: "https://nordest.virtualux.it/",
    // The address printed on shared images (no https://, no trailing slash).
    shortUrl: "nordest.virtualux.it",
    mapLabel: "Mappa a esagoni del Veneto e del Trentino-Alto Adige",
    // Credits (SPEC section 10): the exact sentence, with links. Karpathy's name and the MIT licence stay visible.
    virtualuxUrl: "https://www.virtualux.it/",
    usacivUrl: "https://karpathy.ai/usaciv/",
    creditHtml: 'Realizzato da <a href="{virtualux}" target="_blank" rel="noopener">Virtualux</a>. Basato su <a href="{usaciv}" target="_blank" rel="noopener">usaciv</a> di Andrej Karpathy (licenza MIT).',
    // The one invitation to get in touch (help panel and bottom of the Almanac only).
    contactUrl: "https://www.virtualux.it/it-it?utm_source=nordest&utm_medium=mappa&utm_campaign=nordest#contatti",
    contactText: "Anche nella tua azienda i dati sono sparsi tra gestionali, fogli di calcolo e archivi? Virtualux può trasformarli in uno strumento da consultare, come questa mappa. Parliamo del tuo caso.",
    contactButton: "Contatta Virtualux",
    logoAlt: "Virtualux",
    // The source code bundle that `pipeline package` puts next to the site.
    sourceZip: "usaciv-source.zip",
  },

  // --- shared bits --------------------------------------------------------------------------------------------------
  common: {
    close: "Chiudi",
    closeEsc: "Chiudi (Esc)",
    noData: "nessun dato",
    almanacLink: "Almanacco ›",
    source: "Fonte: {source}",
    province: "Provincia",
    city: "Città",
    municipality: "Comune",
    nation: "Nord-Est",
    inhabitants: { one: "{n} abitante", other: "{n} abitanti" },
    hexes: { one: "{n} esagono", other: "{n} esagoni" },
  },

  // The five yields as the interface names them. The gold yield is the value added (never «PIL»).
  yields: {
    gold: "Valore aggiunto",
    goldShort: "V. aggiunto",
    goldLong: "valore aggiunto delle imprese di industria e servizi",
  },

  loading: "Caricamento della mappa…",
  loadError: "Non è stato possibile caricare i dati della mappa ({message}). Ricarica la pagina; se il problema resta, riprova più tardi.",

  // --- top bar ------------------------------------------------------------------------------------------------------
  topbar: {
    yieldsAria: "I numeri del Nord-Est",
    statTip: "{name}: {description} Clicca per aprire il quadro completo.",
    statAria: "{name}: {value}. Apri il quadro",
    yearHtml: "Anno <b>{year}</b>",
    share: "Condividi",
    shareAria: "Condividi questa vista",
    shareTitle: "Condividi: copia il link o scarica un'immagine",
    help: "Aiuto",
    helpAria: "Aiuto: comandi e crediti",
    helpTitle: "Aiuto (?)",
    almanac: "Almanacco",
    almanacAria: "Apri l'Almanacco",
    almanacTitle: "Che cosa significa ogni numero e da dove viene",
    kbdTitle: "Premi / o Ctrl K per cercare",
  },

  // --- national stats and their reports (ui/yieldReport.js) -----------------------------------------------------------
  report: {
    kind: "Il Nord-Est in cifre",
    population: "Popolazione",
    populationDescription: "Persone residenti nei comuni delle due regioni al 1° gennaio.",
    unemployment: "Disoccupazione",
    unemploymentName: "Tasso di disoccupazione",
    unemploymentDescription: "Persone in cerca di lavoro ÷ forze di lavoro.",
    closeAria: "Chiudi il quadro (Esc)",
    source: "Fonte: {source}",
    leaderboards: "Classifiche",
    areasAria: "Aree",
    rankingAria: "Classifica",
    tabProvinces: "Province",
    tabCities: "Città",
    showFewer: "Mostra meno",
    showAll: "Mostra tutti ({n})",
    noData: "Nessun dato.",
    openRow: "Apri {name}",
    openRowExact: "Apri {name} ({exact})",
    lensNote: "Misura collegata, non questo totale: {what}.",
    lensNoteVintage: "Misura collegata, non questo totale: {what} ({vintage}).",
    lensButton: "Mappa collegata: lente {name}",
    advisorButton: "Apri il consigliere: {label}",
    advisorTitle: "Apri il consigliere {label}: grafici, tabelle e mappa collegati",
    // advisor labels in the report buttons (ext/advisors ids: people, economy, land, energy)
    advisorPeople: "Persone",
    advisorEconomy: "Economia",
    advisorLand: "Territorio",
    advisorFarming: "Economia (agricoltura)",
    advisorManufacturing: "Economia (manifattura)",
    advisorEnergy: "Energia e risorse",
    advisorArts: "Economia (cultura)",
    // scope of the province rankings
    provinces: "Province",
    scopeNote: "Classifica le {n} province della mappa; {outside} sono nel totale ma non in classifica.",
    residents: "{n} residenti",
    // population
    sinceYear: "dal {year}",
    growthContext: "{growth} {since} (Istat, popolazione residente)",
    employedContext: "{n} occupati, {share} dei residenti",
    citiesFrom: "città da {n} abitanti in su",
    growingMost: "{what} che crescono di più",
    growingLeast: "{what} che crescono di meno",
    shrinking: "{what} in calo",
    provincesWhat: "Province",
    citiesWhat: "Città da {n} abitanti in su",
    popChange: "Variazione della popolazione",
    popChangeYears: "Variazione della popolazione {y0}–{y1}",
    largest: "Più popolose",
    fastestGrowing: "Crescita",
    growthHint: "Variazione della popolazione {since}; città da {n} abitanti in su.",
    growthHintNoYear: "Variazione della popolazione; città da {n} abitanti in su.",
    // unemployment
    unemploymentContext: "Circa una persona su {n} nelle forze di lavoro è senza lavoro",
    rangeContext: "{what}: da {lo} a {hi}",
    highest: "Più alta",
    median: "Mediana",
    lowest: "Più bassa",
    spread: "Distribuzione",
    largeCities: "Città da {n} abitanti in su",
    citiesHint: "Città da {n} abitanti in su.",
    rowLabel: "{label}: {name}",
    // value added
    goldYears: "valore aggiunto {gdpYear} ÷ residenti {popYear}",
    goldPerResident: "valore aggiunto ÷ residenti",
    perPersonContext: "{value} per abitante ({years})",
    goldYearContext: "Anno {year}, euro correnti",
    goldByIndustry: "Valore aggiunto per settore",
    largestGold: "Valore aggiunto più alto",
    perPerson: "Per abitante",
    perPersonHint: "{years}; città da {n} abitanti in su.",
    // jobs yields
    jobsShare: "{share} dei {n} addetti",
    per1000: "{n} ogni 1.000 residenti",
    industriesProduce: "Questi settori producono {value} di valore aggiunto ({share})",
    industryProduces: "Il settore produce {value} di valore aggiunto ({share})",
    sourceWorkers: "{source} (addetti)",
    sourceGold: "{source} (valore aggiunto)",
    ofAllJobs: "{share} di tutti gli addetti",
    goldOfIndustry: "valore aggiunto {value}",
    workersByIndustry: "Addetti per settore",
    workersNoteFallback: "Occupati residenti, contati nel comune dove vivono.",
    ofJobs: "{share} degli addetti",
    mostWorkers: "Più addetti",
    specialisation: "Specializzazione",
    specialisationHint: "Quota degli addetti dell'area nei settori della resa «{label}» ÷ quota del Nord-Est ({share}); città da {n} abitanti in su.",
  },

  // --- search (app/search.js) ---------------------------------------------------------------------------------------
  search: {
    placeholder: "Cerca comune o città",
    placeholderShort: "Cerca",
    aria: "Cerca un comune, una città o una provincia (/ o Ctrl K)",
    resultsAria: "Risultati della ricerca",
    empty: "Nessun comune, città o provincia corrisponde a «{q}»",
    provinceSub: "Provincia · {region}",
    provinceSubShort: "Provincia",
    municipalitySub: "Comune · {province}",
    municipalityCitySub: "Comune · {province} · città di {city}",
    alsoKnownAs: "anche «{name}»",
    // after picking a municipality (a short message under the top bar)
    pickedInCity: "{name}: comune del sistema locale di {city}",
    pickedInProvince: "{name}: comune della provincia di {province}",
  },

  // --- share (app/share.js) -----------------------------------------------------------------------------------------
  share: {
    title: "Condividi questa vista",
    copy: "Copia il link",
    image: "Scarica l'immagine",
    imageFormat: "PNG 1600×900",
    urlAria: "Link a questa vista",
    copied: "Link copiato negli appunti",
    copiedToast: "Link copiato",
    copyThis: "Copia questo link:",
    drawing: "Disegno la mappa…",
    saved: "Salvata: {file}",
    failed: "Non è stato possibile creare l'immagine in questo browser.",
    // texts drawn into the image
    imageSubtitle: "Mappa strategica di Veneto e Trentino-Alto Adige",
    lensTitle: "Lente: {name}",
    terrain: "Terreno",
    terrainNote: "Uso del suolo, rilievo, fiumi e risorse",
    credit: "Dati: Istat, ISPRA, MEF, OpenStreetMap e altre fonti pubbliche",
    // file name of the downloaded image (lowercase, no spaces)
    fileStem: "nord-est",
    fileTerrain: "terreno",
  },

  // --- help (app/help.js) -------------------------------------------------------------------------------------------
  help: {
    title: "Comandi",
    closeAria: "Chiudi l'aiuto",
    // [section title, [[keys], what]]: the keys are shown as keyboard caps
    rows: [
      ["Muoversi", [
        [["Trascina", "←↑→↓", "WASD"], "Sposta la mappa"],
        [["Rotella", "+", "–"], "Avvicina e allontana"],
        [["Doppio clic"], "Avvicina un punto"],
        [["Due dita"], "Pizzica per lo zoom, trascina per spostarti (touch)"],
        [["Minimappa"], "Clicca o trascina per saltare"],
      ]],
      ["Esplorare", [
        [["Clic su una città"], "Apri la scheda della città"],
        [["Clic sul territorio"], "Apri la provincia"],
        [["/", "{mod} K"], "Cerca comuni, città e province"],
        [["L", "Maiusc L"], "Lente successiva / precedente"],
        [["Legenda"], "Passa sopra la scala o trascinala per mostrare solo quell'intervallo"],
        [["R"], "Mostra o nascondi le risorse"],
      ]],
      ["Pannelli", [
        [["?"], "Questo aiuto"],
        [["Esc"], "Chiude aiuto, ricerca e Almanacco, poi il pannello"],
      ]],
    ],
    footHtml: "Ogni numero viene da dati pubblici: le fonti sono nell'<b>Almanacco</b>. L'indirizzo nella barra del browser riapre sempre questa stessa vista. Codice sorgente: <a href=\"{zip}\" download>{zip}</a> (licenza MIT; si avvia con uv, istruzioni nel README).",
  },

  // --- city and province quick panels (ui/infoPanel.js, cityPanel.js, statePanel.js) ------------------------------
  panel: {
    closeAria: "Chiudi il pannello (Esc)",
    aria: "{kind}: {name}",
    capital: "Capoluogo",
    openPlace: "Apri {name}",
    yields: "Rese",
    yieldsRank: "Rese · posizione tra le province",
    amenities: "Servizi e casa",
    jobs: "Addetti per settore",
    topJobs: "Settori principali · addetti",
    plantsOnMap: "Centrali sulla mappa",
    biggestCities: "Città principali",
    data: "Dati",
    noStatesFile: "Le statistiche delle province non sono in questa versione dei dati (manca states.json).",
    members: "Comuni del sistema locale",
    membersOutside: {
      one: "Un altro comune del sistema locale sta fuori dalle due regioni e non entra in nessun numero.",
      other: "Altri {n} comuni del sistema locale stanno fuori dalle due regioni e non entrano in nessun numero.",
    },
    noCities: "Nessuna città ha il comune centrale in questa provincia.",
    noIndustry: "Nessun dato sui settori.",
    plants: { one: "{n} centrale", other: "{n} centrali" },
    noPlant: "Nessuna centrale sulla mappa.",
    total: "Totale",
    rank: "{rank}ª su {of}",
    rankTitle: "Posizione tra le {n} province della mappa (1 = la più grande)",
    floorTip: "Valore minimo: Istat oscura per riservatezza statistica il valore aggiunto di alcuni comuni del sistema locale, che qui restano fuori.",
    vsNation: "Nord-Est {value}",
    lqTip: "La quota di addetti è {x} volte quella del Nord-Est",
    goldRow: "Valore aggiunto",
    goldRowYear: "Valore aggiunto ({year})",
    perPerson: "{value} per abitante",
    popLineHtml: "{pop} abitanti · {employed} occupati",
    growthSince: "dal {year}",
    growthTip: "Variazione della popolazione {period}, Istat: {growth}",
    growthTipNation: "Variazione della popolazione {period}, Istat: {growth} (Nord-Est {nation})",
    lastYears: "negli ultimi anni",
    unemployment: "Disoccupazione",
    income: "Reddito mediano delle famiglie",
    homeValue: "Valore mediano delle abitazioni",
    rent: "Affitto mediano al mese",
    rentBurden: "Affitto ÷ reddito",
    // footers
    sourceFoot: "Fonte: {vintage}",
    goldFoot: "; valore aggiunto: {vintage}",
    jobsFoot: "; addetti per settore: nel comune dove lavorano, {year}",
    foodFoot: " (agricoltura: occupati residenti, {year})",
    lqFoot: "Il riquadro verde ×N indica un settore in cui la quota di addetti è N volte quella del Nord-Est.",
    ranksFoot: "Le posizioni sono tra le {n} province della mappa (1 = la più grande).",
    regionCode: "codice Istat {code}",
  },

  // --- hover tooltip on the map (ui/tooltip.js) -------------------------------------------------------------------
  tooltip: {
    people: "{pop} abitanti",
    deep: "{n} m di profondità",
    water: "Acqua",
    land: "Terra",
    beyond: "Oltre i confini (fuori mappa)",
    more: "+{n} altre",
    resourceSource: "Fonte: {source}",
    osm: " · © OpenStreetMap contributors, ODbL",
    openCity: "Clicca per aprire la città",
    openProvince: "Clicca per aprire {name}",
  },

  // --- lenses: dock, picker, legend (ui/lenses.js) ----------------------------------------------------------------
  lenses: {
    terrain: "Terreno",
    dockAria: "Lenti della mappa",
    pickerAria: "Scegli una lente",
    legendAria: "Legenda della lente",
    lensTitle: "Lente {name}",
    terrainTitle: "{name} (nessuna lente)",
    more: "Lenti",
    moreTitle: "Tutte le lenti (L le scorre)",
    choose: "Scegli una lente",
    closePicker: "Chiudi la scelta delle lenti",
    baseMap: "Mappa di base",
    other: "Altre",
    resources: "Risorse",
    resourcesAria: "Risorse sulle caselle (R)",
    resourcesTitle: "Mostra o nascondi le risorse sulle caselle (R)",
    // legend
    expand: "Mostra la legenda completa",
    details: "Dettagli",
    off: "Spegni la lente (torna al terreno)",
    offTitle: "Torna al terreno",
    categoriesAria: "{name}: categorie. Clicca su una per mostrare solo quella",
    categoryTitle: "{name} ({hexes})",
    categoryHint: "Clicca su una categoria per mostrare solo quella",
    scaleAria: "Evidenzia un intervallo di valori di {name}. Passa sopra o trascina; le frecce spostano l'evidenziazione, Esc la toglie.",
    scaleHint: "Passa sopra la scala o trascinala per mostrare solo quell'intervallo",
    scaleHintTouch: "Trascina sulla scala per mostrare solo quell'intervallo",
    showingOnly: "Si vede solo: {what}",
    allValues: "tutti i valori",
    higherBetter: "▲ Più alto è meglio",
    higherWorse: "▲ Più alto è peggio",
    noDataTitle: "Gli esagoni senza valore sono grigi, non zero",
    noData: "Nessun dato · {hexes}",
    years: "{n} anni",
  },

  // --- map: canvas description, municipality highlight, neighbour labels, minimap, map layers menu -------------
  map: {
    terrainDescription: "con il terreno",
    lensDescription: "colorata con la lente {name}",
    selected: "selezione: {name}",
    announceSelected: "Selezione: {name}. {full}",
    announceSelectedShort: "Selezione: {name}.",
    announceClosed: "Selezione chiusa.",
    minimapAria: "Minimappa: clicca o trascina per spostarti",
    minimapShow: "Mostra la minimappa",
    minimapHide: "Nascondi la minimappa",
    panelAria: "Dettagli",
    layersMenu: "Livelli della mappa",
    layersButton: "Mappa",
    layersAria: "Livelli della mappa ({on} attivi su {all})",
    layersTitle: "Livelli della mappa: {list}",
    // wonder kinds (render/art/sites.js; shown in the wonders' tooltips)
    wonderNatural: "Meraviglia naturale",
    wonderUniversity: "Grande università",
    wonderLandmark: "Monumento",
  },

  // --- the Almanac (ui/pedia.js) ------------------------------------------------------------------------------------
  almanac: {
    title: "Almanacco",
    aria: "Almanacco",
    closeAria: "Chiudi l'Almanacco",
    navAria: "Pagine dell'Almanacco",
    // page titles (the ids in brackets are what the code uses to open a page: About, Yields, States, Terrain,
    // Lenses, Resources, Sources)
    pages: {
      About: "La mappa",
      Yields: "Rese",
      States: "Province",
      Terrain: "Territorio",
      Lenses: "Lenti",
      Resources: "Risorse",
      Sources: "Fonti",
    },
    aboutHtml: `<p>Il Veneto e il Trentino-Alto Adige/Südtirol disegnati come una mappa strategica. Niente è inventato: ogni
      casella, città e numero viene da dati pubblici, elencati nella pagina <i>Fonti</i> con l'indirizzo, la data e
      l'impronta di ogni file.</p>
      <h4>Come è fatta</h4>
      <p>Le due regioni sono proiettate (UTM, fuso 32N) e divise in {cols}×{rows} esagoni, ognuno di {size} km da vertice
      a vertice. Ogni esagono appartiene alla provincia e al comune che stanno sotto il suo centro. Il rilievo viene dalle
      quote campionate dentro ogni esagono.</p>
      <p><b>Le città</b> sono i sistemi locali del lavoro 2021 di Istat: aree che Istat disegna sugli spostamenti casa-lavoro,
      l'equivalente italiano delle aree metropolitane. Sulla mappa ci sono quelli con il comune centrale in una delle due
      regioni; ognuno prende il nome del comune centrale e i suoi numeri sommano tutti i comuni del sistema locale dentro
      le due regioni, non solo quello centrale. Se un sistema locale comprende comuni di altre regioni, quei comuni non
      entrano nei numeri e la scheda della città lo dice. I comuni delle due regioni che appartengono a un sistema locale
      con il centro fuori regione compaiono nelle lenti, ma senza il banner di una città.</p>
      <p><b>Le province</b> sono le {provinces} delle due regioni; <b>i comuni</b> ({municipalities}) sono l'unità delle lenti.
      Il totale in alto, il Nord-Est, è la somma delle due regioni.</p>
      <h4>Comandi</h4>
      <p>Trascina, oppure usa le frecce o WASD, per spostarti · rotella, + / – o doppio clic per avvicinarti · clicca una
      città o una provincia per aprirla · / o Ctrl K per cercare · L per cambiare lente · R per mostrare o nascondere le
      risorse · ? per tutte le scorciatoie · Esc per chiudere.</p>
      <p>La barra degli indirizzi contiene sempre il link a quello che stai guardando (lente, selezione e inquadratura): con
      <i>Condividi</i> lo copi oppure scarichi un'immagine.</p>`,
    yieldsIntro: "Cinque rese legate a misure reali; la descrizione di ognuna dice che cosa conta, dove e in quale anno.",
    jobsNoteTitle: "Addetti per settore",
    statesHtml: `<p>Clicca un esagono di terra senza città per aprire la sua provincia. I numeri di una provincia sono
      sommati su tutti i suoi comuni ({vintage}{gold}), non sulle sue città: contano anche i comuni che non stanno in
      nessuna città della mappa.</p>
      <p><b>Le posizioni</b> («3ª su {n}») confrontano le province della mappa; 1 è la più grande.</p>
      <p>Le città con comuni in più province compaiono sotto ogni provincia che toccano, con i numeri dell'intera città.</p>`,
    statesGold: "; valore aggiunto: {vintage}",
    noStatesFile: "Questa versione dei dati non ha states.json: i pannelli delle province mostrano solo nomi e città.",
    shading: "L'ombreggiatura viene dalle differenze di quota con gli esagoni vicini, con la luce da nord-ovest.",
    landCover: "Uso del suolo",
    landCoverText: "Il colore di base di ogni esagono è il suo gruppo di uso del suolo prevalente: il più esteso tra i punti di terra campionati al suo interno. Piccoli simboli mostrano la mescolanza: gli alberi crescono con la quota di bosco; campi, canneti, arbusti e ciuffi d'erba segnano coltivi, zone umide, arbusteti e prati.",
    noLandCover: "Questa versione dei dati non ha ancora l'uso del suolo: la terra è colorata secondo la quota.",
    relief: "Rilievo",
    water: "Acqua",
    residents: "Residenti per esagono",
    rivers: "Fiumi",
    beyond: "Oltre i confini",
    beyondText: "La terra fuori dalle due regioni (le altre regioni italiane, l'Austria e la Svizzera) è disegnata sotto una nebbia leggera, con i nomi dei vicini: serve da contesto e non è rappresentata nel dettaglio.",
    lensesIntro: "Le lenti ricolorano la mappa secondo una misura ({vintage}). Per ogni lente qui sotto: come si calcola il valore, l'anno, tutte le fonti da cui vengono i numeri e che cosa non dice. Gli esagoni senza valore sono grigi: dato mancante, non zero.",
    lensesLegend: "La legenda mostra quanti esagoni cadono su ogni valore. Passa sopra la legenda o trascinala per mostrare sulla mappa solo quell'intervallo.",
    scale: "Scala {scale}, {lo}–{hi} {unit}",
    scaleLog: "logaritmica",
    scaleLinear: "lineare",
    higherBetter: " · più alto è meglio",
    higherWorse: " · più alto è peggio",
    caveat: "Avvertenza.",
    noResources: "Questa versione dei dati non ha il livello delle risorse.",
    resourcesIntro: "Le risorse segnano luoghi sulle caselle dove si trovano; la soglia di ogni tipo è nella sua descrizione.",
    resourcesZoom: "Da lontano un esagono mostra la sua risorsa più importante; avvicinati per vederne di più. Premi <b>R</b> per mostrarle o nasconderle.",
    category: { energy: "Energia", mineral: "Minerali", agri: "Agricoltura" },
    type: "Tipo",
    whatCounts: "Che cosa conta",
    sites: "Siti",
    valueIn: "valore in {unit}",
    sourceOf: "Fonte: {source}",
    sourcesIntro: { one: "Una fonte. Ogni file è elencato come è stato scaricato: indirizzo, data, impronta SHA-256 e dimensione.", other: "{n} fonti. Ogni file è elencato come è stato scaricato: indirizzo, data, impronta SHA-256 e dimensione." },
    homepage: "sito",
    licence: "Licenza.",
    usedFor: "Usata per.",
    file: "File",
    downloaded: "Scaricato",
    size: "Dimensione",
    delivered: "Consegnato a mano",
    deliveredBy: " da {who}",
    deliveredOn: " il {date}",
    notVerified: "; l'indirizzo è quello da cui dichiara di provenire, non verificato",
    // the closing block of every page (credits and the invitation to get in touch)
    madeBy: "Chi l'ha fatta",
  },

  // --- reserved for the extensions (filled in by the agents that convert them) --------------------------------------
  advisors: {},
  cityView: {},
  layers: {},
};

// The language in use. A second language would be another object with the same keys (see the header).
export const STRINGS = it;

const warned = new Set();
const RAW = Symbol("raw");

/** Marks markup that t() must not escape when it fills a parameter of an "...Html" key. */
export const raw = (html) => ({ [RAW]: String(html ?? "") });

const escHtml = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function lookup(key) {
  let v = STRINGS;
  for (const part of String(key).split(".")) {
    if (v == null || typeof v !== "object") return undefined;
    v = v[part];
  }
  return v;
}

function show(v) {
  if (v && typeof v === "object" && RAW in v) return v[RAW];
  if (typeof v === "number") return Number.isInteger(v) ? dec(v) : String(v).replace(".", ",");
  return v == null ? "" : String(v);
}

/**
 * The text for `key` ("section.key"), with {name} placeholders filled from `params`. Plural entries
 * ({one, other, zero?}) pick their form from params.n. Keys ending in "Html" escape the parameters (see raw()).
 * Arrays and objects (lists such as help.rows) are returned as they are. A missing key returns the key itself.
 */
export function t(key, params = null) {
  let v = lookup(key);
  if (v === undefined) {
    if (!warned.has(key)) {
      warned.add(key);
      console.warn(`strings.js: no text for "${key}"`);
    }
    return key;
  }
  if (v && typeof v === "object" && !Array.isArray(v) && ("other" in v || "one" in v)) {
    const n = Number(params?.n);
    v = (n === 0 && v.zero != null) ? v.zero : n === 1 && v.one != null ? v.one : v.other ?? v.one;
  }
  if (typeof v !== "string") return v;
  if (!params) return v;
  const html = /Html$/.test(key);
  return v.replace(/\{(\w+)\}/g, (m, name) => {
    if (!(name in params)) return m;
    const p = params[name];
    return html && !(p && typeof p === "object" && RAW in p) ? escHtml(show(p)) : show(p);
  });
}

/**
 * Fills static markup from the strings: data-t="key" sets the text, data-t-<attr>="key" sets an attribute
 * (data-t-aria-label, data-t-title, data-t-placeholder). Used for web/index.html.
 */
export function applyStrings(root = document) {
  for (const el of root.querySelectorAll("[data-t]")) el.textContent = t(el.dataset.t);
  for (const el of root.querySelectorAll("*")) {
    for (const a of [...el.attributes]) {
      if (a.name.startsWith("data-t-")) el.setAttribute(a.name.slice(7), t(a.value));
    }
  }
}
