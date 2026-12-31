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

// Notifiche (#99): dentro l'app il Web Push non c'è. Il telefono chiede da solo al server le sue
// notifiche ogni 15 minuti, con un token che vale solo per quello (vedi PushCheck.java).

/** true se questa versione dell'app Android sa mostrare le notifiche. */
export function nativePushSupported() {
  return Boolean(plugins()?.GalacticPush);
}

/** Lo stato sul telefono: { on, allowed, device, instant }, con instant se il server lo sveglia subito (#101). */
export const nativePushStatus = () => plugins().GalacticPush.status();

/** Chiede il permesso, registra il telefono e fa partire i controlli. false se il permesso manca. */
export async function enableNativePush(api) {
  const push = plugins().GalacticPush;
  if (!(await push.allow()).allowed) return false;
  const { id, token } = await api("/push/app", { method: "POST" });
  await push.enable({ device: id, token });
  return true;
}

export async function disableNativePush(api) {
  const push = plugins().GalacticPush;
  const { on, device } = await push.status();
  await push.disable();
  if (on) await api(`/push/app/${device}`, { method: "DELETE" }).catch(() => {});
}

/** Un controllo adesso, senza aspettare il prossimo. */
export const checkNativePush = () => plugins().GalacticPush.check();

/** Niente da leggere: le notifiche rimaste (e il numero sull'icona) non servono più. */
export function clearNativeNotifications() {
  plugins()?.GalacticPush?.read().catch(() => {});
}

// Accesso con il provider (#99): si fa nel browser del telefono, dove ci sono già accessi e passkey
// (e dove Google lo permette). Il browser torna nell'app con un codice monouso, che vale solo insieme al
// segreto creato qui.
const LOGIN_KEY = "gf-app-login";

const base64url = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

/** Apre l'accesso nel browser del telefono. false se non si può: allora si segue il link normale. */
export async function openProviderLogin({ remember = true, link = false, lang = "it" } = {}) {
  const login = plugins()?.GalacticLogin;
  // crypto.subtle c'è solo in https: con un server in http si resta nell'app.
  if (!login || !globalThis.crypto?.subtle) return false;
  try {
    const verifier = base64url(crypto.getRandomValues(new Uint8Array(32)));
    const challenge = base64url(new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier))));
    // Sul telefono e non in memoria: mentre si è nel browser Android può chiudere l'app.
    localStorage.setItem(LOGIN_KEY, verifier);
    await login.open({ path: `/api/auth/oidc/start?remember=${remember ? 1 : 0}&link=${link ? 1 : 0}&lang=${lang}&app=${challenge}` });
    return true;
  } catch {
    return false;
  }
}

/** L'esito tornato dal browser: null, oppure { error } o { linked }. */
export async function takeProviderLogin(api) {
  const login = plugins()?.GalacticLogin;
  if (!login) return null;
  let query;
  try {
    query = (await login.take())?.query;
  } catch {
    return null;
  }
  if (!query) return null;
  const params = new URLSearchParams(query);
  const verifier = localStorage.getItem(LOGIN_KEY) || "";
  localStorage.removeItem(LOGIN_KEY);
  if (params.get("oidc_error")) return { error: params.get("oidc_error") };
  try {
    const { linked } = await api("/auth/oidc/app", { method: "POST", body: { code: params.get("code") || "", verifier }, quiet401: true });
    return { linked };
  } catch (err) {
    return { error: err.message };
  }
}

/** Avvisa quando il browser riporta nell'app già aperta. */
export function onProviderLogin(fn) {
  if (plugins()?.GalacticLogin) window.addEventListener("galacticlogin", fn);
}
