// Map-art extension: tile improvements (motorways, main railway lines, ports, airports) and wonders with their
// protected land, each as a static layer drawn into the cached map (nothing animates; an idle map draws no frames),
// with a switch in the «Mappa» menu. Texts: strings.js `layers`.
//
// Data: infrastructure.json and wonders.json (loaded eagerly by main.js right after the first frame; app.loadData
// returns the same promise). A missing file (null) leaves its layers off and adds no switch. Defaults: all on (roads,
// rail and hubs only from the region view in: see each layer's minRpx). The original's military forts and freight
// trade routes have no data in this map (no military.json or trade.json, and none is planned): they get no switch, so
// their layers in layers.js never draw here (the dev gallery still draws them on made-up data).
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";
import { t } from "../../strings.js";

// file: the data file a switch draws; the switch appears only once that file has loaded (a missing file, null, adds
// no switch, so the menu never offers one that draws nothing). label / title: strings.js layers.toggles.<id>.
const TOGGLES = [
  { id: "roads", icon: "t-road", def: true, layers: ["roads"], file: "infrastructure" },
  { id: "rail", icon: "t-rail", def: true, layers: ["rail"], file: "infrastructure" },
  { id: "hubs", icon: "d-harbor", def: true, layers: ["hubs"], file: "infrastructure" },
  { id: "wonders", icon: "w-landmark", def: true, layers: ["wonders", "protected", "plates"], file: "wonders" },
];
const FILES = ["infrastructure", "wonders"];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((tg) => [tg.id, tg.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  model.sources = app.data.sources || []; // tooltips cite sources.json titles
  // A switch's tooltip: what it draws and the source the file itself gives (vintage).
  const labelOf = (tg) => t(`layers.toggles.${tg.id}.label`);
  const titleOf = (tg, data) => {
    const v = data?.vintage;
    const what = t(`layers.toggles.${tg.id}.title`);
    if (!v || typeof v !== "object") return what;
    const part = { roads: [v.roads], rail: [v.rail], hubs: [v.ports, v.airports], wonders: Object.values(v) }[tg.id];
    const odbl = data.license && tg.file === "infrastructure" && tg.id !== "hubs";
    return part ? t(odbl ? "layers.toggleTitleOdbl" : "layers.toggleTitle", { what, sources: [...new Set(part.filter(Boolean))].join("; ") }) : what;
  };
  const addToggles = (file, data) => {
    for (const tg of TOGGLES.filter((x) => x.file === file)) {
      app.ui.addMapToggle({
        id: tg.id, label: labelOf(tg), icon: tg.icon, title: titleOf(tg, data), default: tg.def,
        get: () => on[tg.id],
        set: (v) => {
          on[tg.id] = !!v;
          app.requestDraw();
        },
      });
    }
  };

  const apply = (name, data) => {
    model.setData(name, data);
    if (data) addToggles(name, data);
    app.requestDraw();
  };
  for (const name of FILES) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers };
}
