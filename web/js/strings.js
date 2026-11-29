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
//   * Parameters: write {name} in the text and pass {name: value}: t("common.hexes", {n: 12}). A number is printed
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
    // The public repository, linked from the help panel (licence: MIT).
    sourceUrl: "https://github.com/aquiladellanotte/nordestciv",
    // Visit statistics (app/analytics.js): shown under the credits only while analytics is switched on.
    privacyUrl: "https://www.virtualux.it/it-it/privacy-policy",
    analyticsNoteHtml: 'Le visite sono contate senza cookie e senza profilazione. <a href="{privacy}" target="_blank" rel="noopener">Informativa sulla privacy</a>.',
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
    advisorButton: "Consigliere: {label}",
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
    growingMost: "Crescono di più: {what}",
    growingLeast: "Crescono di meno: {what}",
    shrinking: "In calo: {what}",
    provincesWhat: "province",
    citiesWhat: "città da {n} abitanti in su",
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
    footHtml: "Ogni numero viene da dati pubblici: le fonti sono nell'<b>Almanacco</b>. L'indirizzo nella barra del browser riapre sempre questa stessa vista. <a href=\"{source}\" target=\"_blank\" rel=\"noopener\" data-track=\"source\">Codice sorgente su GitHub</a> (licenza MIT).",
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
  // --- the advisors (web/js/ext/advisors): the council and its five dashboards -----------------------------------------
  // Levels: "città" is an Istat local labour system (sistema locale del lavoro); "comune" a municipality.
  advisors: {
    // the frame: top-bar button, tabs, council page
    shell: {
      button: "Consiglieri",
      buttonTitle: "Consiglieri: esplora i dati dietro la mappa",
      dock: "Consiglieri",
      tabs: "Consiglieri",
      council: "Consiglio",
      councilTitle: "Tutti i consiglieri",
      closeAria: "Chiudi i consiglieri (Esc)",
      closeTitle: "Chiudi (Esc)",
      tabTitle: "{name}: {role}",
      loading: "Raccolta dei dati in corso…",
      loadError: "Questo consigliere non si è caricato ({message}).",
      mountError: "Qualcosa è andato storto nel disegnare questo consigliere.",
      councilKind: "Il tuo consiglio",
      councilHeading: "Consiglieri",
      councilIntro: "Ogni consigliere apre un quadro su una parte dei dati. Passa il puntatore su un elemento per vederlo sulla mappa, passa sulla mappa per ritrovarlo nei grafici, fai clic per approfondire.",
      councilNote: "Tutti i numeri sono dati pubblici, dalle {n} fonti elencate nell'Almanacco. Ogni quadro indica in fondo le sue fonti e le cautele di lettura.",
      groupWealth: "Ricchezza e lavoro",
      groupPeople: "Persone e territorio",
      groupOwn: "Le tue domande",
    },
    // the five advisors: name, role (the character speaking) and one line for the council
    names: {
      economy: "Economia",
      energy: "Energia e risorse",
      people: "Persone",
      land: "Territorio",
      explorer: "Explorer",
    },
    roles: {
      economy: "Tesoriere",
      energy: "Ministro dell'energia",
      people: "Custode dell'anagrafe",
      land: "Agrimensore",
      explorer: "Cartografo",
    },
    blurbs: {
      economy: "Chi produce che cosa: il valore aggiunto, le città in testa e la specializzazione di ciascuna.",
      energy: "Le grandi centrali elettriche sulla mappa e la fonte che usano.",
      people: "Dove vive la gente, dove la popolazione cresce o cala, quanto è anziana.",
      land: "Bosco, prati, coltivi, roccia e abitati: che cosa copre il territorio.",
      explorer: "Tutti i numeri a portata di mano: qualsiasi livello, qualsiasi colonna, qualsiasi grafico.",
    },
    // shared pieces of the dashboards (charts, tables, footers)
    kit: {
      noData: "Nessun dato.",
      noRows: "Nessuna riga.",
      histogram: "Istogramma",
      table: "Tabella",
      tableAria: "{caption}: usa le frecce per spostarti tra le righe e Invio per aprirne una",
      sortBy: "Ordina per {label}",
      rowsShown: "{n} di {total}",
      scatterAria: "Grafico a dispersione di {n} punti: {y} rispetto a {x}",
      scatterHint: { one: "{n} punto · trascina per selezionare", other: "{n} punti · trascina per selezionare" },
      logAxis: "{label} (scala log.)",
      size: "dimensione",
      offScreen: "{label} (fuori schermo)",
      map: "Mappa",
      mapColour: "Colore della mappa",
      frame: "Inquadra sulla mappa",
      frameTitle: "Porta la mappa sulla selezione",
      clear: "Azzera",
      readWithCare: "Da leggere con cautela",
      sources: "Fonti",
      almanacLink: "Tutte le fonti, i file e le impronte nell'Almanacco",
      lensShowing: "Lente {name} attiva",
      lensShow: "Mostra la lente {name} sulla mappa",
      years: "{v} anni",
      minutes: "{v} min",
      perKm2: "{v} /km²",
      atLeast: "≥ {v}",
      atLeastResidents: "da {v} residenti",
      nation: "Nord-Est",
      nationValue: "Nord-Est {v}",
      others: "altri",
    },
    // the columns of the data model (core/data.js) and the Explorer's levels
    data: {
      provinces: "Province",
      cities: "Città",
      municipalities: "Comuni",
      provincesLower: "province",
      citiesLower: "città",
      municipalitiesLower: "comuni",
      province: "Provincia",
      city: "Città",
      municipality: "Comune",
      groupName: "Nome",
      groupPeople: "Persone",
      groupEconomy: "Economia",
      groupProsperity: "Redditi",
      groupHazards: "Rischi naturali",
      groupLand: "Territorio",
      groupYields: "Rese",
      groupEnergy: "Energia",
      groupDistricts: "Distretti",
      groupAge: "Età",
      groupOther: "Altro",
      population: "Popolazione",
      populationUnit: "residenti",
      populationDesc: "Residenti ({vintage}).",
      growth: "Crescita",
      growthUnit: "variazione della popolazione",
      growthDesc: "Variazione della popolazione {years} ({vintage}; comuni ai confini del 2026 in entrambi gli anni).",
      gdp: "Valore aggiunto",
      gdpUnit: "€ all'anno",
      gdpDesc: "{vintage}: valore aggiunto delle imprese di industria e servizi, contato dove si lavora. Non è il PIL: mancano agricoltura, finanza, pubblica amministrazione e famiglie.",
      gdpPc: "Valore aggiunto per residente",
      gdpPcUnit: "€ per residente",
      gdpPcDesc: "Valore aggiunto ÷ residenti (valore aggiunto del {gold} ÷ residenti del {pop}).",
      employed: "Occupati",
      employedUnit: "occupati residenti",
      employedDesc: "Occupati di 15 anni e più, contati nel comune dove vivono (censimento {year}).",
      // the yields as columns: census workers are «occupati», business-register workers «addetti»
      yieldFood: "Cibo: occupati in agricoltura",
      yieldProduction: "Produzione: addetti",
      yieldScience: "Scienza: addetti",
      yieldCulture: "Cultura: addetti",
      yieldOther: "{label}: addetti",
      occupatiUnit: "occupati",
      addettiUnit: "addetti",
      aggDesc: "{desc} Somma sui comuni membri di numeratori e denominatori, non media di rapporti.",
      aggDescTourism: "{desc} Somma sui comuni membri di numeratori e denominatori, non media di rapporti; è un minimo dove un comune non ha una riga pubblicata.",
      landUnit: "quota del territorio",
      landDesc: "Quota del territorio coperta da {cover} ({source}, media sugli esagoni dell'area).",
      energy: "Potenza sulla mappa",
      energyUnit: "MW delle centrali sulla mappa",
      energyDesc: "Potenza delle sole centrali sulla mappa: non è la potenza installata.",
      cityDesc: "La città è un sistema locale del lavoro (Istat, SLL 2021) e prende il nome dal suo comune centrale.",
      provincesCol: "Province",
      provincesColDesc: "Le province dei suoi comuni dentro le due regioni.",
      metroCol: "Città",
      metroColDesc: { one: "La città (sistema locale del lavoro, Istat SLL 2021) a cui appartiene il comune; vuota per il comune il cui sistema locale ha il centro fuori dal Nord-Est.", other: "La città (sistema locale del lavoro, Istat SLL 2021) a cui appartiene il comune; vuota per i {n} comuni il cui sistema locale ha il centro fuori dal Nord-Est." },
      // land cover (ESA WorldCover classes)
      landForest: "Bosco",
      landCrop: "Coltivi",
      landPasture: "Prati e pascoli",
      landGrass: "Muschi e licheni",
      landShrub: "Arbusteti",
      landWetland: "Zone umide",
      landDeveloped: "Edificato",
      // districts.json and citizens.json columns (loaded when the Explorer opens)
      cityType: "Tipo di città",
      cityTypeDesc: "Il tipo della città come lo mostra il suo stendardo, dal nome del distretto più forte ({vintage}). Vuoto: nessun distretto supera la regola.",
      districts: "Distretti",
      districtsDesc: "I distretti produttivi della città, dal più forte. {rule}",
      districtsMunDesc: "I distretti produttivi del comune, dal più forte ({vintage}). {rule}",
      nDistricts: "Numero di distretti",
      nDistrictsDesc: "Quanti distretti superano la regola (al massimo {n}).",
      asiaEmp: "Addetti delle imprese",
      asiaEmpUnit: "addetti, dove lavorano",
      asiaEmpDesc: "Addetti delle unità locali delle imprese, sommati sui comuni membri dentro le due regioni ({vintage}). Contati dove lavorano, a differenza degli occupati del censimento.",
      topIndustry: "Attività più specializzata",
      topIndustryDesc: "Il gruppo ATECO (tre cifre) con il quoziente di localizzazione più alto fra quelli con almeno {n} addetti nella città ({vintage}).",
      topLq: "Suo quoziente di localizzazione",
      topLqUnit: "× la quota italiana",
      topLqDesc: "Quoziente di localizzazione dell'attività più specializzata: la sua quota sugli addetti della città ÷ la sua quota sugli addetti in Italia.",
      lowerBound: "{v} (almeno)",
      ageChild: "Meno di 18 anni",
      ageYoung: "18–34 anni",
      ageMidlife: "35–64 anni",
      ageElder: "65 anni e più",
      ageUnit: "quota dei residenti",
      ageDesc: "{label}: quota dei residenti ({vintage}), sommati sui comuni membri dentro le due regioni.",
    },
    // advisor-made map colourings
    lens: {
      growthCity: "Crescita per città",
      growthProvince: "Crescita per provincia",
      growthUnit: "variazione della popolazione",
      growthCityDesc: "Variazione della popolazione {years} per città, cioè per sistema locale del lavoro (residenti Istat al 1° gennaio, comuni ai confini del 2026). Gli esagoni grigi sono i comuni il cui sistema locale ha il centro fuori dal Nord-Est.",
      growthProvinceDesc: "Variazione della popolazione {years} per provincia (residenti Istat al 1° gennaio, comuni ai confini del 2026).",
    },
    economy: {
      tileValueAdded: "Valore aggiunto {year}",
      tileValueAddedSub: "imprese di industria e servizi",
      tilePerResident: "Per residente",
      tilePerResidentSub: "valore aggiunto ÷ residenti",
      tileSector: "Primo settore",
      tileSectorSub: "{share} dei lavoratori",
      mapTitle: "Le economie delle città",
      mapNote: "Ogni cerchio è una città: l'area è il suo valore aggiunto, il colore il valore aggiunto per residente. Passa sopra un cerchio per i numeri; fai clic per aprire la città.",
      tipHtml: "<b>{name}</b> <span class=\"sub\">{sub}</span><br>Valore aggiunto <b>{va}</b> · per residente <b>{pc}</b><br>{pop} residenti",
      showCircles: "Mostra i cerchi del valore aggiunto",
      legendPerResident: "Valore aggiunto per residente",
      legendArea: "Area del cerchio = valore aggiunto (allo zoom iniziale)",
      leadersTitle: "Le città in testa",
      leadersNote: "Valore aggiunto per residente e crescita mettono in classifica solo le {n} città con almeno {min} residenti: in una piccola valle un solo grande stabilimento o una località turistica sposta il dato. ≥: Istat oscura il valore aggiunto di un comune membro, quindi il dato è un minimo.",
      rankBy: "Classifica per",
      rankGdp: "Valore aggiunto",
      rankPc: "Per residente",
      rankGrowth: "Crescita",
      colCity: "Città",
      colGdp: "Valore aggiunto",
      colPc: "Per residente",
      colGrowth: "Crescita",
      tableCaption: "Città per valore aggiunto",
      search: "Cerca una città",
      specTitle: "Chi è specializzato in che cosa",
      specNote: "Quoziente di localizzazione: la quota dei lavoratori di una città nel settore divisa per la stessa quota nel Nord-Est. ×2 vuol dire una concentrazione doppia. Città con almeno {min} lavoratori nel settore; le 15 più specializzate sono evidenziate sulla mappa.",
      sector: "Settore",
      colShare: "Quota dei lavoratori",
      colLq: "QL",
      colLqTitle: "Quoziente di localizzazione",
      colWorkers: "Lavoratori",
      specCaption: "Città più specializzate",
      specInfoHtml: "Nord-Est: <b>{share}</b> dei lavoratori ({n}) nel settore {sector}.<br><span class=\"sub\">{full}</span>",
      scTitle: "Crescita e produzione",
      scNote: "Ogni punto è una città: in orizzontale il valore aggiunto per residente, in verticale la crescita della popolazione, dimensione = popolazione. Trascina un rettangolo per selezionare delle città ed evidenziarle sulla mappa.",
      colour: "Colore",
      colourLq: "Specializzazione nel settore scelto",
      colourNone: "Nessuno",
      citiesSeg: "Città",
      citiesAll: "Tutte",
      axisX: "Valore aggiunto per residente",
      axisY: "Crescita della popolazione",
      size: "Popolazione",
      legendSpec: "Specializzazione: {sector}",
      brushHtml: { one: "<b>{n}</b> città selezionata · {pop} residenti · {va} di valore aggiunto ({share} del Nord-Est)", other: "<b>{n}</b> città selezionate · {pop} residenti · {va} di valore aggiunto ({share} del Nord-Est)" },
      caveatYears: "Valore aggiunto: {gdp}. Popolazione: {pop}. I valori per residente dividono numeri di anni diversi.",
      caveatNotGdp: "Il valore aggiunto non è il PIL: mancano agricoltura, finanza e assicurazioni, pubblica amministrazione e famiglie. Una città somma i suoi comuni dentro le due regioni; il totale del Nord-Est è quello delle province pubblicato da Istat, che comprende i comuni oscurati.",
    },
    energy: {
      groupHydro: "Idroelettrico",
      groupThermal: "Centrali termiche",
      groupRenew: "Eolico, solare e batterie",
      groupOther: "Altro",
      noFile: "Il file delle centrali (resources.json) non c'è: non c'è nulla da mostrare.",
      tileMapped: "Potenza sulla mappa",
      plants: { one: "{n} centrale", other: "{n} centrali" },
      tileHydro: "Idroelettrico",
      tileHydroSub: "della potenza mappata, pompaggi compresi",
      tileOsm: "Centrali in OpenStreetMap",
      tileOsmSub: "{n} con la potenza indicata",
      calloutFallback: "Totali delle sole centrali sulla mappa.",
      mixTitle: "Il mix elettrico della mappa",
      mixKicker: "Centrali da 10 MW in su",
      mixNoteHtml: "Potenza delle centrali sulla mappa, per tipo. Sono mappate solo le centrali da 10 MW in su con la potenza indicata in OpenStreetMap{coverage}, quindi questa <b>non</b> è la potenza installata nel Nord-Est: mostra dove sono le grandi centrali e che fonte usano.",
      mixCoverage: " ({mapped} delle {plants} centrali che OpenStreetMap conta nelle due regioni)",
      mixAria: "Potenza mappata per tipo",
      filterTitle: "Filtra la mappa",
      filterNote: "Attiva o disattiva i tipi (Alt+clic per mostrarne uno solo). La mappa attenua il terreno e disegna ogni centrale come un cerchio proporzionale alla potenza.",
      typesAria: "Tipi di centrale",
      all: "Tutte",
      none: "Nessuna",
      minSize: "Potenza minima",
      minAria: "Potenza minima delle centrali, in MW",
      anySize: "Qualsiasi",
      plantsTitle: "Centrali",
      plantsNote: "Ogni centrale mappata che passa i filtri. Passa sopra per trovarla sulla mappa; fai clic per andarci.",
      plantsCaption: "Centrali sulla mappa",
      plantsSearch: "Cerca centrale, provincia, gestore",
      colPlant: "Centrale",
      colType: "Tipo",
      colProvince: "Prov.",
      colProvinceTitle: "Provincia",
      colSize: "Potenza",
      sortSize: "Ordina per potenza (MW)",
      byProvTitle: "Potenza per provincia",
      byProvNote: "Potenza mappata per provincia, per tipo. Fai clic su una provincia per filtrare tutto su di essa; fai di nuovo clic per togliere il filtro.",
      byProvAria: "Potenza mappata per provincia",
      noPlant: "Nessuna centrale mappata: {list}.",
      symbolsTitle: "Che cosa indicano i simboli",
      symbolsNote: "Ogni tipo di centrale, che cosa è mappato e da dove vengono i dati.",
      typeMeta: { one: "{n} sulla mappa{total} · in {unit}", other: "{n} sulla mappa{total} · in {unit}" },
      typeSource: "Fonte: {source}",
      caveatCapacity: "La potenza è quella che i mappatori hanno scritto in OpenStreetMap, non quanta elettricità la centrale produce in un anno.",
      caveatProvince: "Una centrale conta nella provincia del suo esagono.",
      crosscheck: "{source}: usata solo come riscontro, non è la fonte delle centrali sulla mappa. {note}",
      provinceChipHtml: { one: "Provincia: <b>{name}</b> · {n} centrale", other: "Provincia: <b>{name}</b> · {n} centrali" },
      clearProvince: "Togli il filtro della provincia",
      legendArea: "Area del cerchio = potenza",
    },
    people: {
      tileResidents: "Residenti",
      tileGrowth: "Crescita {years}",
      tileGrowthSub: "stessi confini nei due anni",
      tileCities: "Città",
      tileCitiesSub: "{m} comuni, {p} province",
      tileCitiesSubShort: "{p} province",
      mapGrowth: "Crescita",
      mapDensity: "Densità",
      mapAge: "Età",
      mapTerrain: "Terreno",
      growthTitle: "Chi cresce e chi cala",
      growthNote: "Variazione della popolazione {years}: residenti Istat al 1° gennaio, con i comuni ai confini del 2026 in entrambi gli anni. Città: le {n} con almeno {min} residenti.",
      areas: "Aree",
      areaCities: "Città",
      areaProvinces: "Province",
      allProvinces: "Tutte le {n} province",
      provincesAria: "Province per crescita",
      fastest: "Crescono di più",
      shrinking: "In calo",
      slowest: "Crescono di meno",
      noCounties: "Il file dei comuni (counties.json) non c'è: mancano i grafici dei comuni.",
      densTitle: "Quanto è densa la popolazione",
      densNoteHtml: "Comuni per residenti per km² della superficie ufficiale (scala logaritmica; laguna e laghi compresi). Passa a <i>Residenti</i> per pesare ogni comune con la sua popolazione. Passa sopra una barra per vedere quei comuni; fai clic per tenerli evidenziati.",
      count: "Conta",
      countMun: "Comuni",
      countRes: "Residenti",
      colourDensity: "Colora la mappa per densità",
      unitMun: "comuni",
      weightRes: "{n} residenti",
      histLabel: "Istogramma della densità abitativa dei comuni",
      binHtml: { one: "<b>{n}</b> comune da {a} a {b} residenti/km² · {pop} residenti", other: "<b>{n}</b> comuni da {a} a {b} residenti/km² · {pop} residenti" },
      ageTitle: "Età e crescita",
      ageNote: "Ogni punto è un comune: in orizzontale l'indice di vecchiaia (residenti di 65 anni e più ogni 100 sotto i 15), in verticale la crescita della popolazione; dimensione = popolazione, colore = densità. Trascina un rettangolo per selezionare dei comuni: si illuminano sulla mappa. Passa sulla mappa per ritrovare un comune qui.",
      colourBy: "Colora la mappa per",
      byOld: "indice di vecchiaia",
      byGrowth: "crescita",
      axisOld: "Indice di vecchiaia",
      axisGrowth: "Crescita della popolazione",
      size: "Popolazione",
      colourDensityLabel: "Densità",
      legendDensity: "Residenti per km²",
      selHtml: { one: "<b>{n}</b> comune · {pop} residenti ({share} del Nord-Est)<br><span class=\"sub\">{list}</span>", other: "<b>{n}</b> comuni · {pop} residenti ({share} del Nord-Est)<br><span class=\"sub\">I più popolosi: {list}</span>" },
      caveatGrowthMap: { one: "La mappa della crescita colora ogni città con la sua variazione; gli esagoni grigi sono il comune il cui sistema locale del lavoro ha il centro fuori dal Nord-Est. Passa il grafico a Province per colorare ogni esagono con la sua provincia.", other: "La mappa della crescita colora ogni città con la sua variazione; gli esagoni grigi sono i {n} comuni il cui sistema locale del lavoro ha il centro fuori dal Nord-Est. Passa il grafico a Province per colorare ogni esagono con la sua provincia." },
      caveatDensity: "La densità divide per la superficie ufficiale del comune, laguna e laghi compresi; la lente della densità divide invece per la terra di ogni esagono.",
      caveatOffMap: { one: "{n} comune è più piccolo di un esagono: selezionarlo non evidenzia nulla sulla mappa.", other: "{n} comuni sono più piccoli di un esagono: selezionarli non evidenzia nulla sulla mappa." },
    },
    land: {
      noPct: "Il file del mondo (world.json) non ha le quote di copertura del suolo.",
      tileForest: "Bosco",
      tileForestSub: "del territorio",
      tileFarm: "Coltivi e prati",
      tileFarmSub: "coltivi + prati e pascoli",
      tileBuilt: "Edificato",
      tileBuiltSub: "suolo edificato",
      coverTitle: "Che cosa copre il territorio",
      coverNote: "Quota del territorio del Nord-Est per tipo di copertura (ESA WorldCover 2021, media su tutti gli esagoni; prati e pascoli comprendono le praterie d'alta quota). Passa sopra un tipo per illuminare gli esagoni dove prevale; fai clic per tenerli illuminati.",
      other: "Altro (roccia nuda, neve e ghiaccio)",
      lensForest: "Lente Bosco",
      lensFarm: "Lente Coltivi e prati",
      lensBuilt: "Lente Edificato",
      pinHtml: { one: "<b>{cover}</b> prevale in <b>{n}</b> esagono ({share} degli esagoni di terra) e copre il {all} del territorio.", other: "<b>{cover}</b> prevale in <b>{n}</b> esagoni ({share} degli esagoni di terra) e copre il {all} del territorio." },
      showLens: "Mostra la lente {name}",
      provTitle: "Com'è fatta ogni provincia",
      provNote: "Il territorio di ogni provincia per tipo di copertura. Ordina per una copertura; passa sopra una provincia per evidenziarla, fai clic per aprirla.",
      colProvince: "Provincia",
      colLand: "Territorio",
      colLargest: "Prevale",
      sortBy: "Ordina per",
      showAs: "Mostra come",
      asTable: "Tabella",
      asGrid: "Griglia",
      tableCaption: "Copertura del suolo per provincia",
      // short names for the sort buttons
      shortPasture: "Prati",
      shortGrass: "Muschi",
      shortShrub: "Arbusti",
      workTitle: "Chi lavora la terra",
      workNote: "{desc} In classifica per quota sugli occupati residenti (stesso censimento).",
      workDescFallback: "Occupati in agricoltura, silvicoltura e pesca.",
      workAria: "Occupati in agricoltura, silvicoltura e pesca",
      workSub: { one: "{n} occupato", other: "{n} occupati" },
      citiesMin: "Città con almeno {min} residenti.",
      caveatFarm: "Gli occupati in agricoltura sono contati dove vivono (censimento 2021) e comprendono silvicoltura e pesca.",
    },
    explorer: {
      title: "Esplora i dati",
      note: "Scegli che cosa confrontare, filtra, ordina la tabella e metti in grafico due colonne qualsiasi. Le città sono i sistemi locali del lavoro di Istat. Passa su una riga o su un punto per vederlo sulla mappa; trascina sul grafico per selezionare un gruppo.",
      level: "Livello",
      columns: "Colonne ({n})",
      filter: "Filtro",
      comparison: "Confronto",
      value: "Valore",
      add: "Aggiungi",
      notNumber: "Non è un numero",
      opContains: "contiene",
      phDefault: "es. 10 mila, 25%, VI",
      phPct: "es. 25%",
      phMoney: "es. 30 mila",
      phNumber: "es. 10 mila",
      phText: "testo",
      phTextExample: "es. {v}",
      removeFilter: "Togli il filtro {f}",
      clearAll: "Togli tutti",
      tableTitle: "Tabella",
      chartTitle: "Grafico",
      tip: "Suggerimento: trascina sul grafico qui sotto per selezionare un gruppo.",
      selected: { one: "{n} selezionato sul grafico", other: "{n} selezionati sul grafico" },
      clearSel: "Annulla la selezione",
      onlySel: "Mostra solo la selezione",
      name: "Nome",
      headerTitle: "{label}. Fai clic per ordinare.",
      headerTitleUnit: "{label} ({unit}). Fai clic per ordinare.",
      tableCaption: "Tabella: {level}",
      searchStates: "Cerca una provincia",
      searchMetros: "Cerca una città",
      searchCounties: "Cerca un comune",
      x: "X",
      y: "Y",
      size: "Dimensione",
      colour: "Colore",
      none: "Nessuna",
      logX: "X in scala log.",
      logY: "Y in scala log.",
      lensShowing: "Lente {name} attiva",
      lensShow: "Mostra «{label}» sulla mappa come lente",
      noLens: "Nessuna lente per queste colonne: passa il puntatore o seleziona per vedere i luoghi sulla mappa.",
      caveatAgg: "Le colonne di città e province prese dalla tabella dei comuni sono somme di numeratori e denominatori sui comuni membri, non medie di rapporti.",
      caveatOffMap: { one: "{n} comune è più piccolo di un esagono: è nella tabella e nel grafico ma non si può evidenziare sulla mappa.", other: "{n} comuni sono più piccoli di un esagono: sono nella tabella e nel grafico ma non si possono evidenziare sulla mappa." },
      summaryHtml: "<b>{n}</b> di {total} {level} · {pop} residenti",
      summarySelHtml: "<b>{n}</b> di {total} {level} · {pop} residenti · <b>{sel}</b> selezionati",
      // short table headers (narrow columns; ­ marks where a long word may break)
      short: {
        population: "Resi­denti",
        gdp_pc: "V. agg. per resid.",
        land_km2: "Super­ficie",
        energy_mw: "Potenza mappata",
        productivity: "€ per ad­detto",
        manufacturing: "Quota mani­fattura",
        old_age: "Vec­chiaia",
        income: "Reddito medio",
        growth: "Cre­scita",
        city_type: "Tipo di città",
        n_districts: "Distretti (n)",
        asia_emp: "Addetti",
        top_industry: "Attività di punta",
        top_lq: "QL di punta",
        y_food: "Cibo (occu­pati)",
        y_production: "Produ­zione",
        y_science: "Scienza",
        y_culture: "Cultura",
        density: "Den­sità",
        employed: "Occu­pati",
        gdp: "Valore aggiunto",
      },
    },
  },
  // --- the City View (ext/cityView): the screen of one city, its map layer and the quick panel's button ----------
  // "Città" is a sistema locale del lavoro of Istat; the comparisons are with the Nord-Est (the two regions
  // together), except the districts' quotients, which compare with Italy (the area is named by districts.json).
  cityView: {
    // quick panel (ui/cityPanel.js) and map
    open: "Apri la Vista città",
    openTitle: "Apri {name} nella Vista città: la città sulla mappa, i cittadini, i distretti, l'economia, gli addetti, le risorse e le città simili",
    districtsLink: "I distretti in cui la città è specializzata sono nella Vista città.",
    districtsLinkButton: "Distretti ›",
    tipSwitch: "Clicca per aprire la sua Vista città",
    dockAria: "Vista città: {name}",
    // header
    kind: "Vista città · sistema locale del lavoro",
    closeAria: "Chiudi la Vista città (Esc)",
    closeTitle: "Torna alla mappa (Esc)",
    openProvince: "Apri la provincia di {name}",
    population: "Popolazione",
    populationYears: "Popolazione {from}–{to}",
    growthTip: "Variazione della popolazione {from}–{to}, Istat. Nord-Est: {nation}",
    growthTipNoYears: "Variazione della popolazione, Istat. Nord-Est: {nation}",
    since: "dal {year}",
    goldYear: "Valore aggiunto {year}",
    perPerson: "{value} per abitante",
    ranksAria: { one: "Posizione tra le città della mappa", other: "Posizioni tra le {n} città della mappa" },
    rankPopulation: "Popolazione",
    rankPerCapita: "Per abitante",
    rankGrowth: "Crescita",
    medal: "{rank}ª",
    rankTip: "{label}: {rank}ª su {of} città (1 = il valore più alto)",
    rankGrowthTip: "Crescita: {rank}ª su {of} città (1 = la crescita più forte)",
    rankOf: "{rank}ª su {of}",
    of: "su {n}",
    tabsAria: "Sezioni della Vista città",
    tabs: {
      citizens: "Cittadini",
      districts: "Distretti",
      economy: "Economia",
      workforce: "Addetti",
      resources: "Risorse",
      compare: "Confronto",
    },
    // charts
    tickNation: "Nord-Est",
    tickNationShare: "Quota del Nord-Est",
    lqTip: "Quoziente di localizzazione: la quota di addetti di questo settore è {x} volte quella del Nord-Est",
    // citizens section
    sparkTitle: "Popolazione di {name} per anno",
    sparkEmpty: "Nessuna serie annuale per questa città.",
    populationNote: "{vintage}, sui comuni che oggi formano la città.",
    employed: "Occupati residenti",
    employedYear: "Occupati residenti ({year})",
    employedSub: "{share} dei residenti",
    employedSubNation: "{share} dei residenti · Nord-Est {nation}",
    employedTip: "Persone di 15 anni e più che lavorano, contate nel comune dove vivono (Istat, censimento permanente). La tacca segna la quota del Nord-Est.",
    tilesNoteHtml: "Sulla mappa ogni esagono abitato della città mostra i <b>residenti</b> (censimento 2021, dalla griglia di popolazione di Istat a 1 km) e l'<b>uso del suolo prevalente</b> (la sua quota della terra dell'esagono); gli esagoni senza residenti non hanno etichetta.{sum}",
    tilesNoteEstimateHtml: "Sulla mappa ogni esagono abitato della città mostra i <b>residenti stimati</b> (densità del comune × superficie dell'esagono) e l'<b>uso del suolo prevalente</b> (la sua quota della terra dell'esagono).{sum}",
    tilesSum: " Insieme i {n} esagoni contano circa {sum} residenti.",
    oneHex: "Questa città sta dentro un solo esagono della mappa (circa {area} km²), disegnato con la città.",
    landHexes: { one: "{name}: uso del suolo prevalente in {n} esagono", other: "{name}: uso del suolo prevalente in {n} esagoni" },
    land: { built: "Edificato", farm: "Coltivi e prati", forest: "Bosco", open: "Aree aperte" },
    members: "Comuni della città",
    membersLoading: "Caricamento dei comuni…",
    membersMissing: "La tabella dei comuni non è disponibile.",
    membersNone: "Nessun comune di questa città nella tabella.",
    membersAll: { one: "L'unico comune", other: "Tutti i {n} comuni" },
    membersMore: { one: "e un altro.", other: "e altri {n}." },
    membersNote: "Reddito = {income} ({unit}). {vintage}.",
    colPeople: "Abitanti",
    colDensity: "Ab./km²",
    colIncome: "Reddito",
    // the age row (citizens.json): category names come from the file
    citizens: {
      loading: "Caricamento dei cittadini…",
      missing: "I dati sui cittadini non sono disponibili.",
      noCity: "Nessun dato sull'età dei residenti di {name}.",
      noCounts: "Nessun conteggio per questa riga.",
      standout: "Cittadini in evidenza",
      standoutText: "{share} dei residenti qui, {nation} nel Nord-Est: {ratio} volte la quota del Nord-Est.",
      caption: "Ogni figura ≈ {per} residenti · {total} in tutto",
      groupAria: "{title}: {list}",
      groupItem: "{label}: {k} su {n}",
      legendTip: "{label}: {share}",
      legendTipNation: "{label}: {share} (Nord-Est {nation})",
      noFigure: ". Arrotondata, non arriva a una figura.",
      ratioTip: "{ratio} volte la quota del Nord-Est",
      nationBar: "N-E",
      nationBarTip: "La composizione del Nord-Est, nello stesso ordine",
      nationShareTip: "{label}: {share} nel Nord-Est",
      here: "{share} qui",
      inNation: "{share} nel Nord-Est",
      people: "≈{n} persone",
      sentence: "{who} a {city} {what}",
      sentenceNation: "{who} a {city} {what} (Nord-Est: {nation})",
      oneInShort: { none: "nessuno", few: "meno di 1 su 1.000", tenths: "{n} su 10", all: "quasi tutti", one: "1 su {n}" },
      note: "{vintage}. Le figure sono arrotondate (metodo dei resti maggiori) perché la riga torni al totale; passa sopra una figura o toccala per vederne la quota. ▲▼ = almeno 1,5 volte o al massimo 0,67 volte la quota del Nord-Est.",
      rows: {
        age: {
          title: "Generazioni",
          sub: "residenti per età",
          short: { child: "0–17", young: "18–34", midlife: "35–64", elder: "65+" },
          oneIn: {
            none: "nessun residente",
            few: "meno di 1 residente su 1.000",
            tenths: { one: "1 residente su 10", other: "{n} residenti su 10" },
            all: "quasi tutti i residenti",
            one: "1 residente su {n}",
          },
          // the verb agrees with the number above: one = "ha", other = "hanno"
          phrase: {
            child: { one: "ha meno di 18 anni", other: "hanno meno di 18 anni" },
            young: { one: "ha tra 18 e 34 anni", other: "hanno tra 18 e 34 anni" },
            midlife: { one: "ha tra 35 e 64 anni", other: "hanno tra 35 e 64 anni" },
            elder: { one: "ha 65 anni o più", other: "hanno 65 anni o più" },
          },
        },
      },
    },
    // names of the age figures (render/art/people.js)
    figures: { child: "Bambino o ragazzo (0–17)", young: "Giovane adulto (18–34)", midlife: "Età di mezzo (35–64)", elder: "Anziano (65 e oltre)" },
    // districts section (names, rule, nicknames and notes come from districts.json)
    districts: {
      loading: "Caricamento dei distretti…",
      missing: "I dati dei distretti non sono disponibili.",
      areaFallback: "Italia",
      diversified: "Diversificata",
      diversifiedText: "Nessun distretto supera la regola: nessun settore spicca",
      typeTip: "Tipo di città: {text} ({vintage})",
      noRow: "La fonte non ha addetti per i comuni di {name}: nessun distretto.",
      counted: "{n} addetti contati.",
      countedAll: "{n} addetti contati in tutti i {b} comuni della città.",
      countedSome: "{n} addetti contati in {a} dei {b} comuni della città.",
      none: "Nessun distretto supera la regola: gli addetti della città si distribuiscono tra i settori come in {area}.",
      jobs: "Addetti",
      jobsUnit: "addetti",
      ofCity: "{share} della città",
      nights: "Presenze per residente",
      above: "Oltre la norma",
      aboveTip: "Addetti oltre la norma di {area}: addetti − addetti ÷ quoziente (il criterio che ordina i distretti)",
      qualifies: "Entra grazie a",
      strongest: "Specialità più forte",
      subJobs: "{n} addetti",
      subLqTip: "Quoziente di localizzazione: {x} volte la quota di addetti in {area}",
      lqTip: "Quoziente di localizzazione: la quota di addetti della città in questi settori è {x} volte quella in {area}",
      viaSpecialty: "I settori del distretto nel loro insieme valgono {x} volte la quota in {area}: è questa specialità da sola a superare la regola.",
      lowerBound: " Valore minimo: la fonte ne oscura una parte.",
      topTitle: "Settori più specializzati",
      topBy: "per quoziente di localizzazione",
      colSector: "Settore",
      colJobs: "Addetti",
      colLq: "×QL",
      colLqTip: "Quoziente di localizzazione rispetto a {area}",
      istatClassHtml: "Classe Istat <b>{code}</b> · {name}",
      istatTip: "La classificazione dei sistemi locali del lavoro per specializzazione produttiva fatta da Istat, come riscontro",
      tourism: "Turismo",
      tourismHtml: "<b>{value}</b> presenze per residente nel {year}",
      tourismNights: "{n} presenze",
      tourismMembers: "dati pubblicati per {a} comuni su {b}",
      schematicHtml: "<b>◆ Sulla mappa</b> ogni distretto è una placca su un esagono della città vicino al centro. Le posizioni sono schematiche: dicono in che cosa è specializzata la città, non dove lavorano gli addetti.",
      ruleTitle: "Come si scelgono i distretti",
      note: "{vintage}. ×N = quoziente di localizzazione rispetto a {area}; ≥ = valore minimo.",
      // the short names on the map plaques
      short: {
        campus: "Campus", commercial_hub: "Finanza", industrial_zone: "Industria", harbor: "Porto", theater_square: "Teatri",
        entertainment_complex: "Svago", aerodrome: "Aeroporto", aqueduct: "Acquedotto", tourist_district: "Turismo",
      },
    },
    // economy section
    goldPerPerson: "Valore aggiunto per abitante",
    vsNation: "Nord-Est {value}",
    shareOfNation: "Quota del Nord-Est",
    shareOfPeople: "{share} degli abitanti",
    yields: "Rese",
    yieldsRank: "posizione tra le città",
    goldNote: "Valore aggiunto = {long}, contato nel comune dove si produce ({vintage}).",
    goldFloor: {
      one: "≥ = valore minimo: Istat oscura per riservatezza statistica il valore aggiunto di un comune della città, che qui resta fuori.",
      other: "≥ = valore minimo: Istat oscura per riservatezza statistica il valore aggiunto di {n} comuni della città, che qui restano fuori.",
    },
    // workforce section (sector names: nation.json industries; short names below)
    workforceLeadHtml: "Gli addetti della città per settore: <b>{n}</b> in tutto. <span class=\"cv-lq hi\">×N</span> confronta la quota di addetti di un settore con quella del Nord-Est.",
    jobTip: "{label}: {jobs} ({share}; Nord-Est {nation})",
    noIndustry: "Nessun dato sui settori.",
    industries: {
      agriculture: "Agricoltura", mining: "Estrazione", manufacturing: "Manifattura", utilities: "Energia e acqua",
      construction: "Costruzioni", trade: "Commercio", transportation: "Trasporti", accommodation: "Alberghi e ristoranti",
      information: "Informazione", finance: "Finanza", real_estate: "Immobiliare", professional: "Professioni",
      admin: "Servizi alle imprese", education: "Istruzione", health: "Sanità", arts: "Arte e svago", other: "Altri servizi",
    },
    // resources section (site names and types come from resources.json)
    siteFly: "Vai a {name}",
    sitesLead: { one: "Un impianto sulla mappa{power}. Cliccalo per andarci.", other: "{n} impianti sulla mappa{power}. Clicca su uno per andarci." },
    sitesPower: " · {power} di potenza indicata",
    sitesNone: "Nessun impianto della mappa in questa città. Sulla mappa ci sono solo gli impianti oltre la soglia del loro tipo.",
    sitesNote: "Impianti il cui esagono cade in un comune della città: solo quelli sulla mappa, non tutta la potenza installata.",
    // compare section
    cmpLead: { one: "La città più vicina per popolazione. Cliccala per aprirla.", other: "Le {n} città più vicine per popolazione. Clicca su una per aprirla." },
    cmpAria: "{name} e le città simili",
    cmpOpen: "Apri {name} nella Vista città",
    cmpPopulation: "Abitanti",
    cmpPerCapita: "V. agg. / ab.",
    cmpGrowth: "Crescita",
    // footer
    foot: "Fonti: {vintage}. Le posizioni sono tra le {n} città della mappa.",
    footGold: "Fonti: {vintage}; valore aggiunto: {gold}. Le posizioni sono tra le {n} città della mappa.",
    // the map key (top left while a City View is open)
    legend: {
      aria: "{name} sulla mappa",
      key: "Legenda",
      show: "Mostra la legenda",
      hide: "Nascondi la legenda",
      schematic: "Le posizioni dei distretti sono schematiche",
      residents: "residenti per esagono",
      residentsCensus: "censimento 2021",
      residentsEstimate: "densità × superficie",
      land: "uso del suolo prevalente",
      districts: "distretti: specializzazioni reali",
      districtsSource: "Istat, ASIA",
      districtsNote: "I distretti sono reali (settori con una quota di addetti alta rispetto all'Italia), ma la loro posizione è schematica: non è dove lavorano gli addetti.",
    },
  },

  // --- map layers (ext/layers): the switches in the «Mappa» menu and the tooltips of ports, airports, wonders, roads
  // and railways. Names, classes, rules and notes come from infrastructure.json and wonders.json.
  layers: {
    toggles: {
      roads: { label: "Autostrade", title: "Autostrade" },
      rail: { label: "Ferrovie", title: "Linee ferroviarie principali" },
      hubs: { label: "Porti e aeroporti", title: "Porti principali e aeroporti" },
      wonders: { label: "Meraviglie", title: "Siti UNESCO, parchi, università e beni culturali" },
    },
    toggleTitle: "{what}: {sources}",
    toggleTitleOdbl: "{what}: {sources} (ODbL)",
    source: "Fonte: {source}",
    rule: "Regola: {rule}",
    moved: "Disegnato sull'esagono accanto per restare visibile: la posizione vera cade nell'esagono della città di {city}.",
    movedNoCity: "Disegnato sull'esagono accanto per restare visibile: la posizione vera cade nell'esagono di una città.",
    road: "Autostrada",
    railLine: "Linea ferroviaria",
    port: "Porto",
    portType: { coastal: "Porto marittimo", inland: "Porto fluviale" },
    portRankHtml: "{rank}° tra i porti italiani per merci · <b>{tons}</b> tonnellate ({year})",
    passengersHtml: "<b>{n}</b> passeggeri nel {year} (arrivi e partenze)",
    departingHtml: "<b>{n}</b> passeggeri in partenza nel {year}{change}",
    change: " ({change} sul {year})",
    wonder: {
      kind: "Meraviglia",
      rule: { unesco: "Patrimonio mondiale UNESCO", park: "Parco", university: "Università", landmark: "Bene culturale" },
      rank: "{name} · n. {rank} nella sua classifica",
      inscribed: "Iscritto nel {year}",
      inscribedNone: "Anno di iscrizione: nessun dato",
      criteria: "Criteri {list}",
      components: { one: "{a} componente su {n} nelle due regioni", other: "{a} componenti su {n} nelle due regioni" },
      placedAt: "Sulla mappa: {name}",
      parkAreaHtml: "<b>{area} km²</b> per decreto",
      parkHexes: { one: "{n} esagono nelle due regioni", other: "{n} esagoni nelle due regioni" },
      enrolledHtml: "<b>{n}</b> iscritti ({year})",
      sitelinks: { one: "{n} pagina nei progetti Wikimedia", other: "{n} pagine nei progetti Wikimedia" },
    },
    // names of the wonder drawings (render/art/sites.js; listed in the dev gallery)
    motifs: {
      peak: "Vetta innevata", canyon: "Canyon", forest: "Foresta", desert: "Deserto", geyser: "Sorgenti calde", coast: "Costa e faro",
      bridge: "Ponte", dam: "Diga", arch: "Arco d'acciaio", obelisk: "Obelisco", hall: "Aula a cupola", redhall: "Aula a cupola rossa",
      spire: "Campanile", statue: "Statua", mission: "Missione", gantry: "Torre di lancio", mound: "Tumulo", adobe: "Villaggio di adobe",
      ballpark: "Stadio", brickhall: "Palazzo in mattoni", rotunda: "Rotonda", carved: "Montagna scolpita", quarter: "Centro storico",
      flight: "Primo volo", spike: "Chiodo d'oro", memorial: "Arco commemorativo",
    },
  },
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
