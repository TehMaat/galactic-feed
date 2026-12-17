// Lingue dell'interfaccia (#116). Il testo italiano fa da chiave, come in gettext: t("Impostazioni")
// restituisce l'italiano o, con la lingua inglese, la traduzione in i18n/en.js. Il test
// tests/i18n.test.js controlla che ogni testo passato a t() e tn() abbia la sua traduzione.

import en from "./i18n/en.js";

const DICTIONARIES = { en };
export const LANGS = ["it", "en"];

export const i18n = $state({ lang: "it" });

/** Cambia la lingua dell'interfaccia (e l'attributo lang della pagina). */
export function setLang(lang) {
  i18n.lang = LANGS.includes(lang) ? lang : "it";
  if (typeof document !== "undefined") {
    document.documentElement.lang = i18n.lang;
    // Anche per le pagine che il server apre senza l'app (il ritorno dal provider OIDC).
    document.cookie = `gf_lang=${i18n.lang}; path=/; max-age=31536000; SameSite=Lax`;
  }
}

/** La lingua del browser, se è una di quelle dell'app: serve come valore iniziale. */
export function browserLang(languages = typeof navigator !== "undefined" ? navigator.languages || [navigator.language] : []) {
  for (const l of languages) {
    const short = String(l || "").slice(0, 2).toLowerCase();
    if (LANGS.includes(short)) return short;
  }
  return "it";
}

/** La lingua usata l'ultima volta su questo dispositivo (cookie gf_lang, scritto da setLang). */
export function savedLang(cookie = typeof document !== "undefined" ? document.cookie : "") {
  const m = /(?:^|;\s*)gf_lang=(\w+)/.exec(cookie || "");
  return m && LANGS.includes(m[1]) ? m[1] : null;
}

/** All'avvio: quella dell'ultima volta, altrimenti quella del browser. Dopo l'accesso vale la preferenza dell'utente. */
export function startLang() {
  setLang(savedLang() || browserLang());
}

function fill(text, params) {
  return params ? text.replace(/\{(\w+)\}/g, (m, k) => (k in params ? String(params[k]) : m)) : text;
}

/** Il testo nella lingua scelta, con i segnaposto {nome} sostituiti. */
export function t(text, params) {
  const dict = DICTIONARIES[i18n.lang];
  return fill(dict ? (dict[text] ?? text) : text, params);
}

/** Singolare o plurale secondo n; {n} vale n. */
export function tn(n, one, other, params) {
  return t(n === 1 ? one : other, { n, ...params });
}

/** Segna un testo da tradurre più tardi, con t(), senza tradurlo subito (per le costanti). */
export const tk = (text) => text;

/** Il locale per Intl e toLocaleString. */
export function locale() {
  return i18n.lang === "en" ? "en-GB" : "it-IT";
}
