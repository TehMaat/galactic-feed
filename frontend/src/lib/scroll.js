// Chi scorre (#38). Su telefono e tablet scorre il documento, così nel browser la barra degli
// indirizzi si riduce come sui normali siti; sul computer ogni sezione (.view) ha il suo scroll,
// perché lista e lettore stanno affiancati. Il limite è lo stesso del CSS (app.css, «Telefono e
// tablet»): 1024px (#58), così ci rientrano i portatili con lo schermo ingrandito e le finestre non a
// tutto schermo. Nel JS si usano solo queste due costanti.

export const WIDE_QUERY = "(min-width: 1024px)";
export const COMPACT_QUERY = "(max-width: 1023.98px)";

/** true con il layout da computer (barra in alto, elenco e articolo affiancati). */
export function isWide() {
  return typeof window !== "undefined" && window.matchMedia(WIDE_QUERY).matches;
}

/** true quando scorre il documento (telefono e tablet). */
export function docScroll() {
  return typeof window !== "undefined" && window.matchMedia(COMPACT_QUERY).matches;
}

/** Posizione verticale di una sezione, chiunque la faccia scorrere. */
export function viewScrollTop(view) {
  return docScroll() ? window.scrollY : view.scrollTop;
}

/** Fa scorrere una sezione (window.scrollTo su telefono e tablet). */
export function scrollViewTo(view, options) {
  (docScroll() ? window : view).scrollTo(options);
}
