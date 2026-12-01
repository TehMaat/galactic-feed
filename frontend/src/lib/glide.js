// La selezione che scivola (#127): nella Dock, nella barra in alto e nei selettori a segmenti
// l'evidenziatore della voce scelta si sposta fino alla voce nuova, come su iOS, invece di
// cambiare di colpo. È uno pseudo-elemento (::before) del contenitore, disegnato in CSS
// (styles/motion.css): qui si misura la voce scelta e se ne passano posizione e misure come
// variabili --glide-*. Con «Riduci movimento» il CSS toglie la transizione.

const SELECTED = ':scope > [aria-pressed="true"], :scope > [aria-current="page"], :scope > [aria-selected="true"]';

/** Azione Svelte: use:glide sul contenitore dei pulsanti. skip = selettore delle voci da ignorare. */
export function glide(node, skip = "") {
  node.classList.add("has-glide", "glide-still");
  let frame = 0;

  function place() {
    const items = [...node.querySelectorAll(SELECTED)].filter((el) => !(skip && el.matches(skip)));
    const el = items.find((x) => x.offsetParent !== null);
    if (!el) {
      node.style.setProperty("--glide-o", "0");
      return;
    }
    node.style.setProperty("--glide-x", `${el.offsetLeft}px`);
    node.style.setProperty("--glide-y", `${el.offsetTop}px`);
    node.style.setProperty("--glide-w", `${el.offsetWidth}px`);
    node.style.setProperty("--glide-h", `${el.offsetHeight}px`);
    node.style.setProperty("--glide-o", "1");
  }

  // La prima posizione (e quella dopo un cambio di misure) senza animazione.
  function settle() {
    node.classList.add("glide-still");
    place();
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(() => (frame = requestAnimationFrame(() => node.classList.remove("glide-still"))));
  }

  const mo = new MutationObserver(place);
  mo.observe(node, { subtree: true, childList: true, attributes: true, attributeFilter: ["aria-pressed", "aria-current", "aria-selected", "hidden", "class"] });
  const ro = typeof ResizeObserver !== "undefined" ? new ResizeObserver(settle) : null;
  ro?.observe(node);
  settle();

  return {
    destroy() {
      mo.disconnect();
      ro?.disconnect();
      cancelAnimationFrame(frame);
    },
  };
}
