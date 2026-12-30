import "@fontsource/newsreader/400.css";
import "@fontsource/newsreader/400-italic.css";
import "@fontsource/newsreader/500.css";
import "@fontsource/newsreader/600.css";
import "@fontsource/unbounded/500.css";
import "@fontsource/unbounded/700.css";
import "@fontsource/jetbrains-mono/400.css";
// Font a scelta nelle Impostazioni: il browser li scarica solo se servono, il service worker li tiene per l'offline.
import "@fontsource-variable/inter/wght.css";
// Titoli dello stile «Galactic» (#75).
import "@fontsource-variable/plus-jakarta-sans/wght.css";
import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/700.css";
// Altri preset (#97): Lora per titoli e articoli; Google Sans, Roboto e Noto Sans ovunque.
import "@fontsource-variable/lora/wght.css";
import "@fontsource-variable/lora/wght-italic.css";
import "@fontsource-variable/google-sans-flex/wght.css";
import "@fontsource-variable/roboto-flex/wght.css";
import "@fontsource-variable/noto-sans/wght.css";
import "@fontsource/jetbrains-mono/500.css";
import "./styles/base.css";
import "./styles/app.css";
import "./styles/extra.css";
// Nuovo aspetto in vetro (#64, #65): viene per ultimo e ridisegna sopra gli stili precedenti.
import "./styles/glass.css";
// Animazioni di navigazione (#104).
import "./styles/motion.css";

import { mount } from "svelte";
import App from "./App.svelte";
import { registerServiceWorker } from "./lib/pwa.svelte.js";
import { startLang } from "./lib/i18n.svelte.js";

// La lingua prima di disegnare l'interfaccia (#116): i testi si leggono una volta sola.
startLang();
mount(App, { target: document.getElementById("root") });
registerServiceWorker();
