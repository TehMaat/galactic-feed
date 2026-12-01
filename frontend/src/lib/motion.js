// Animazioni di navigazione (#104), come suggeriscono le linee guida di Apple: brevi, e dicono da
// dove arriva una schermata e dove torna. Si fanno con le View Transitions del browser: lo stato
// cambia dentro document.startViewTransition, il browser fotografa prima e dopo e anima il passaggio
// con il CSS di styles/motion.css. Dove le View Transitions non ci sono (o la pagina non si vede)
// lo stato cambia e basta, come prima.
//
// Tipi: "push" (una pagina più dentro: entra da destra), "pop" (si torna indietro), "fade" (tra
// sezioni allo stesso livello, come le schede della Dock), "zoom-in"/"zoom-out" (un'Edizione che si
// apre dalla sua scheda e ci torna). Con «Riduci movimento» resta solo la dissolvenza.
import { flushSync } from "svelte";

const ZOOM = "gf-zoom";
let running = null;

const matches = (query) => typeof window !== "undefined" && window.matchMedia(query).matches;
export const isWideScreen = () => matches("(min-width: 1100px)");

// Su telefono e tablet queste sezioni si aprono dal Profilo, con «Indietro» per tornarci.
const PROFILE_CHILDREN = new Set(["impostazioni", "amministrazione", "fonti", "interessi", "salvati"]);

/** Il tipo di animazione per passare da una sezione all'altra. */
export function tabMotion(from, to) {
  if (!from || !to || from === to) return null;
  // La giornata del calendario (#129) è una pagina più dentro, da qualunque sezione.
  if (to === "giorno") return "push";
  if (from === "giorno") return "pop";
  if (isWideScreen()) return "fade";
  if (from === "profilo" && PROFILE_CHILDREN.has(to)) return "push";
  if (PROFILE_CHILDREN.has(from) && to === "profilo") return "pop";
  return "fade";
}

/**
 * Cambia lo stato con un'animazione. update deve cambiare lo stato in modo sincrono: lo si applica
 * subito al DOM (flushSync) perché il browser fotografi la schermata nuova. Per lo zoom, from è
 * l'elemento da cui si parte (nella schermata vecchia) e to quello in cui si arriva (una funzione,
 * cercato nella schermata nuova).
 */
export function navigate(kind, update, { from = null, to = null } = {}) {
  // Tra sezioni allo stesso livello niente View Transition (#127): la sezione nuova entra con la sua
  // animazione (.view.is-entering) e la Dock, che resta viva, fa scivolare il suo evidenziatore.
  if (kind === "fade") {
    update();
    return;
  }
  if (!kind || running || typeof document === "undefined" || !document.startViewTransition || document.visibilityState !== "visible") {
    update();
    return;
  }
  const root = document.documentElement;
  const still = matches("(prefers-reduced-motion: reduce)");
  const zoom = !still && kind.startsWith("zoom");
  root.dataset.vt = still ? "fade" : kind;
  if (zoom) from?.style.setProperty("view-transition-name", ZOOM);
  let target = null;
  try {
    running = document.startViewTransition(() => {
      if (zoom) from?.style.removeProperty("view-transition-name");
      flushSync(update);
      target = zoom && to ? to() : null;
      target?.style.setProperty("view-transition-name", ZOOM);
    });
  } catch {
    running = null;
    delete root.dataset.vt;
    from?.style.removeProperty("view-transition-name");
    update();
    return;
  }
  running.finished
    .catch(() => {})
    .finally(() => {
      running = null;
      delete root.dataset.vt;
      from?.style.removeProperty("view-transition-name");
      target?.style.removeProperty("view-transition-name");
    });
}

/** La scheda di un'Edizione visibile sullo schermo, per tornarci con lo zoom. */
export function editionCard(id) {
  const cards = [...document.querySelectorAll(`.ed-card[data-ed="${id}"]`)];
  return cards.find((el) => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.bottom > 0 && r.top < window.innerHeight;
  }) || null;
}

/** Il pannello in cui si apre l'Edizione (lo stesso dell'articolo). */
export function readerPanel() {
  return document.querySelector(".reader");
}
