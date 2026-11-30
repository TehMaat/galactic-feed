// App Android (#99): il guscio Capacitor carica questa stessa interfaccia dal server e aggiunge
// window.Capacitor con i plugin nativi. Nel browser e nella PWA non c'è e qui non succede niente.

function plugins() {
  const cap = typeof window !== "undefined" ? window.Capacitor : undefined;
  return cap?.isNativePlatform?.() ? cap.Plugins || {} : null;
}

/** true dentro l'app Android. */
export const isNativeApp = plugins() !== null;

/** Icone della barra di stato chiare sui temi scuri e scure sui temi chiari. */
export function syncSystemBars() {
  const bars = plugins()?.SystemBars;
  if (!bars) return;
  const theme = document.documentElement.dataset.theme;
  const dark = theme ? theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  bars.setStyle({ style: dark ? "DARK" : "LIGHT" }).catch(() => {});
}

if (isNativeApp) matchMedia("(prefers-color-scheme: dark)").addEventListener("change", syncSystemBars);

// Colore del sistema: le pagine web su Android ricevono sempre il blu di Chrome, l'app invece legge
// quello di Material You. Lo stesso adattamento di base.css (--sys-acc-*), con il colore vero al posto
// di AccentColor; una copia sul telefono lo applica già prima di disegnare (vedi index.html).
const SYSTEM_ACCENT_KEY = "gf-sys-accent";

export function applySystemAccent(colors) {
  const style = document.documentElement.style;
  if (colors?.light && colors?.dark) {
    style.setProperty("--sys-acc-l", `oklch(from ${colors.light} min(l, 0.45) min(c, 0.15) h)`);
    style.setProperty("--sys-acc-d", `oklch(from ${colors.dark} max(l, 0.78) min(c, 0.15) h)`);
  } else {
    style.removeProperty("--sys-acc-l");
    style.removeProperty("--sys-acc-d");
  }
}

/** true se l'app ha dato il colore di Material You. */
export function hasNativeAccent() {
  return document.documentElement.style.getPropertyValue("--sys-acc-l") !== "";
}

export async function syncSystemAccent() {
  const colors = plugins()?.GalacticColors;
  if (!colors) return;
  try {
    const accent = await colors.accent();
    const value = accent?.light && accent?.dark ? { light: accent.light, dark: accent.dark } : null;
    applySystemAccent(value);
    try {
      if (value) localStorage.setItem(SYSTEM_ACCENT_KEY, JSON.stringify(value));
      else localStorage.removeItem(SYSTEM_ACCENT_KEY);
    } catch {}
  } catch {}
}

// All'avvio e quando si torna nell'app (lo sfondo, e quindi il colore, può essere cambiato).
if (isNativeApp) {
  syncSystemAccent();
  document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && syncSystemAccent());
}

/** Indirizzo del server e versione dell'app, o null fuori dall'app. */
export async function nativeServer() {
  const server = plugins()?.GalacticServer;
  if (!server) return null;
  try {
    return await server.get();
  } catch {
    return null;
  }
}

/** Torna alla schermata dell'app per scegliere un altro server. */
export function changeServer() {
  plugins()?.GalacticServer?.reset().catch(() => {});
}
