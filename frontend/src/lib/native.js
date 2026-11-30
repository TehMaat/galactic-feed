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
