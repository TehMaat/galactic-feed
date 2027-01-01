// Il font caricato dall'utente (#98). Il file arriva da /api/me/font/file, con il service worker che lo
// tiene anche offline; qui diventa il font «Galactic User» e data-user-ui / data-user-read dicono a
// base.css dove usarlo. La scelta resta in localStorage, così theme-init.js la applica prima di disegnare.

export const USER_FONT = "Galactic User";
export const USER_FONT_KEY = "gf-user-font";
export const MAX_FONT_BYTES = 2 * 1024 * 1024;

let face = null;
let faceUrl = "";

/** Cosa applicare: { url, variable, ui, read }, oppure null se non c'è un font o la funzione è spenta. */
export function userFontChoice(user, enabled) {
  const file = user?.font_file;
  if (!enabled || !file) return null;
  return { url: file.url, variable: !!file.variable, ui: user.prefs?.custom_font_ui !== false, read: user.prefs?.custom_font_read !== false };
}

/** Un font con più pesi dichiara tutta la scala; di uno normale il grassetto lo disegna il browser. */
export function fontDescriptors(variable) {
  return { weight: variable ? "100 900" : "normal", display: "swap" };
}

export function applyUserFont(choice) {
  const root = document.documentElement;
  if (face && faceUrl !== choice?.url) {
    document.fonts.delete(face);
    face = null;
    faceUrl = "";
  }
  if (choice && !face) {
    // Il font messo da theme-init.js lascia il posto a questo: è lo stesso file, già in cache.
    for (const f of [...document.fonts]) if (f.family.replace(/["']/g, "") === USER_FONT) document.fonts.delete(f);
    face = new FontFace(USER_FONT, `url("${choice.url}")`, fontDescriptors(choice.variable));
    faceUrl = choice.url;
    document.fonts.add(face);
  }
  root.toggleAttribute("data-user-ui", !!choice?.ui);
  root.toggleAttribute("data-user-read", !!choice?.read);
  try {
    if (choice) localStorage.setItem(USER_FONT_KEY, JSON.stringify(choice));
    else localStorage.removeItem(USER_FONT_KEY);
  } catch {
    /* localStorage spento: si applica comunque per questa volta */
  }
}

/** Vero se il browser sa leggere il file: lo si prova prima di mandarlo al server. */
export async function readableFont(file) {
  try {
    await new FontFace("Galactic Prova", await file.arrayBuffer()).load();
    return true;
  } catch {
    return false;
  }
}
