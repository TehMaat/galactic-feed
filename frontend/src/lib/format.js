// Formati nella lingua dell'interfaccia: tempi relativi, iniziali delle fonti, frequenze, colori.

import { i18n, locale, t, tk, tn } from "./i18n.svelte.js";

const MONTHS = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];

function ago(iso, now) {
  const t0 = new Date(iso).getTime();
  const s = Math.max(0, Math.round((now - t0) / 1000));
  if (s < 60) return { kind: "now" };
  const m = Math.round(s / 60);
  if (m < 60) return { kind: "min", n: m };
  const h = Math.round(m / 60);
  if (h < 24) return { kind: "h", n: h };
  const d = Math.round(h / 24);
  if (d === 1) return { kind: "yesterday" };
  if (d < 7) return { kind: "days", n: d };
  return { kind: "date", date: new Date(t0) };
}

function shortDate(date, now) {
  const sameYear = date.getFullYear() === new Date(now).getFullYear();
  const month = i18n.lang === "it" ? MONTHS[date.getMonth()] : new Intl.DateTimeFormat(locale(), { month: "short" }).format(date);
  return `${date.getDate()} ${month}${sameYear ? "" : " " + date.getFullYear()}`;
}

/** «25 min», «3 h», «ieri», «4 giorni», «12 ott». */
export function timeAgo(iso, now = Date.now()) {
  if (!iso) return "";
  const a = ago(iso, now);
  if (a.kind === "now") return t("adesso");
  if (a.kind === "min") return t("{n} min", { n: a.n });
  if (a.kind === "h") return t("{n} h", { n: a.n });
  if (a.kind === "yesterday") return t("ieri");
  if (a.kind === "days") return t("{n} giorni", { n: a.n });
  return shortDate(a.date, now);
}

/** Come timeAgo, ma da leggere in una frase: «25 min fa», «ieri», «il 12 ott». */
export function timeAgoLong(iso, now = Date.now()) {
  if (!iso) return "";
  const a = ago(iso, now);
  if (a.kind === "now") return t("adesso");
  if (a.kind === "yesterday") return t("ieri");
  if (a.kind === "date") return t("il {date}", { date: shortDate(a.date, now) });
  return t("{when} fa", { when: timeAgo(iso, now) });
}

/** Durata in giorni da un momento passato: «da 2 giorni», «da 3 ore». */
export function since(iso, now = Date.now()) {
  if (!iso) return "";
  const h = Math.round((now - new Date(iso).getTime()) / 3600000);
  if (h < 1) return t("da poco");
  if (h < 24) return tn(h, "da un'ora", "da {n} ore");
  const d = Math.round(h / 24);
  return tn(d, "da un giorno", "da {n} giorni");
}

/** Due lettere per l'avatar della fonte: «Orbita» → «Or», «Bit & Byte» → «BB». */
export function initials(title) {
  const words = String(title || "").replace(/^(https?:\/\/)?(www\.)?/, "").split(/[\s\-–—_/.:]+/).filter((w) => /[\p{L}\p{N}]/u.test(w));
  if (!words.length) return "·";
  if (words.length === 1) {
    const w = words[0].replace(/[^\p{L}\p{N}]/gu, "");
    return w.charAt(0).toUpperCase() + w.charAt(1).toLowerCase();
  }
  return (words[0].replace(/[^\p{L}\p{N}]/gu, "").charAt(0) + words[1].replace(/[^\p{L}\p{N}]/gu, "").charAt(0)).toUpperCase();
}

export function intervalLabel(min) {
  if (min < 60) return `${min} min`;
  return `${min / 60} h`;
}

/** Frequenza di pubblicazione di un feed trovato: «circa 25 articoli al giorno», «3 a settimana». */
export function frequency(perWeek) {
  if (perWeek == null) return "";
  if (perWeek >= 10.5) return t("circa {n} articoli al giorno", { n: Math.round(perWeek / 7) });
  if (perWeek >= 1) return t("{n} a settimana", { n: Math.round(perWeek) });
  return t("meno di uno a settimana");
}

export function readingInfo(a) {
  if (a.video) return t("Video");
  return a.reading_minutes ? t("{n} min di lettura", { n: a.reading_minutes }) : "";
}

export const KIND_LABEL = { rss: "RSS", youtube: "YouTube" };

/** Colore CSS di una cartella (stessa palette del mockup). */
export function folderColor(color) {
  return `var(--c-${color || "grigio"})`;
}

/** Colore della fonte: rosso-arancio per YouTube, altrimenti quello della cartella. */
export function sourceColor(source, foldersById) {
  if (source?.kind === "youtube") return "var(--c-video)";
  const f = source?.folder_id != null ? foldersById[source.folder_id] : null;
  return folderColor(f?.color);
}

export function shortUrl(url) {
  try {
    const u = new URL(url);
    return (u.hostname.replace(/^www\./, "") + u.pathname + u.search).replace(/\/$/, "");
  } catch {
    return url;
  }
}

export function pathOf(url) {
  try {
    const u = new URL(url);
    return (u.pathname + u.search) || "/";
  } catch {
    return url;
  }
}

/** Colori principali tra cui scegliere (gli stessi valori di styles/base.css, verificati dai test). */
export const ACCENTS = [
  { key: "galassia", name: tk("Galassia"), light: "#096E5F", dark: "#5FE0C7" },
  { key: "indaco", name: tk("Indaco"), light: "#4A54D7", dark: "#A3AAFF" },
  { key: "blu", name: tk("Blu"), light: "#1B63B7", dark: "#74B2FF" },
  { key: "viola", name: tk("Viola"), light: "#8141C3", dark: "#C9A3FF" },
  { key: "rosa", name: tk("Rosa"), light: "#B42F55", dark: "#FF94B4" },
  { key: "arancio", name: tk("Arancio"), light: "#A5451A", dark: "#FF9F7A" },
  { key: "ambra", name: tk("Ambra"), light: "#8A5600", dark: "#F2B35B" },
  { key: "verde", name: tk("Verde"), light: "#277137", dark: "#86DC95" },
];

/** Varianti dei temi: [chiave, nome, sfondo, scheda, testo] per l'anteprima (valori di base.css). */
export const DARK_STYLES = [
  ["notte", tk("Notte"), "#0C0F1C", "#151A2D", "#ECEAF3"],
  ["grigio", tk("Grigio"), "#18181B", "#232327", "#EDEDF0"],
  ["nero", tk("Nero"), "#000000", "#121214", "#EDEDF0"],
  ["solarized", tk("Solarized"), "#002B36", "#05303B", "#EEE8D5"],
];
export const LIGHT_STYLES = [
  ["neutro", tk("Neutro"), "#F4F5F9", "#FFFFFF", "#13162A"],
  ["carta", tk("Carta"), "#F8F5EE", "#FBF8F2", "#26211A"],
  ["solarized", tk("Solarized"), "#FDF6E3", "#FFFBF0", "#073642"],
];

/** Un solo font per interfaccia e articoli (#75): [chiave, nome, font per l'anteprima]. */
export const FONTS = [
  ["galactic", "Galactic", '"Plus Jakarta Sans Variable", var(--font-system)'],
  ["classico", tk("Classico"), "var(--font-serif)"],
  ["lora", "Lora", '"Lora Variable", var(--font-serif)'],
  ["inter", "Inter", '"Inter Variable", var(--font-system)'],
  ["google", "Google Sans", '"Google Sans Flex Variable", var(--font-system)'],
  ["roboto", "Roboto", '"Roboto Flex Variable", var(--font-system)'],
  ["noto", "Noto Sans", '"Noto Sans Variable", var(--font-system)'],
  ["sistema", tk("Sistema"), "var(--font-system)"],
  ["leggibile", tk("Alta leggibilità"), '"Atkinson Hyperlegible", var(--font-system)'],
];
export const SIZES = [[0.92, tk("Piccolo")], [1, tk("Normale")], [1.12, tk("Grande")]];

/** Una durata in parole: (90, "giorni") → «90 giorni», (168, "ore") → «1 settimana», (60, "minuti") → «1 ora». */
export function durationLabel(n, unit) {
  if (unit === "minuti" && !n) return t("All'orario");
  if (unit === "minuti") return n < 60 ? t("{n} min", { n }) : tn(n / 60, "1 ora", "{n} ore");
  if (unit === "ore") {
    if (n === 168) return t("1 settimana");
    return tn(n, "1 ora", "{n} ore");
  }
  if (unit === "ricerche") return tn(n, "1 ricerca", "{n} ricerche");
  if (n === 7) return t("1 settimana");
  if (n === 365) return t("1 anno");
  if (n === 730) return t("2 anni");
  return tn(n, "1 giorno", "{n} giorni");
}

/** Dimensione di un file: «512 KB», «3,4 MB». */
export function bytesLabel(n) {
  if (n == null) return "—";
  if (n < 1024 * 1024) return `${Math.max(1, Math.round(n / 1024))} KB`;
  const dec = (x, d) => x.toLocaleString(locale(), { minimumFractionDigits: d, maximumFractionDigits: d });
  if (n < 1024 ** 3) return `${dec(n / 1024 ** 2, 1)} MB`;
  return `${dec(n / 1024 ** 3, 2)} GB`;
}

/** Il testo della corrispondenza: «Motori · Ferrari» per un gruppo di parole, altrimenti la parola trovata. */
export function matchLabel(match) {
  if (!match) return "";
  return match.group && match.group !== match.keyword ? `${match.group} · ${match.keyword}` : match.keyword;
}

// ---------- Nazioni (#20) ----------

/** Le nazioni proposte nelle scelte (le altre si possono comunque avere dalle fonti). */
export const COUNTRIES = ["IT", "US", "GB", "FR", "DE", "ES", "CH", "AT", "BE", "NL", "PT", "IE", "SE", "NO", "DK", "FI", "PL", "GR",
  "UA", "RU", "TR", "IL", "CA", "MX", "BR", "AR", "AU", "NZ", "JP", "CN", "KR", "IN", "ZA", "SM", "VA"];

const regionNames = {};
/** «IT» → «Italia» (o «Italy» in inglese). */
export function countryName(code) {
  if (!code) return "";
  try {
    regionNames[i18n.lang] ??= new Intl.DisplayNames([i18n.lang], { type: "region" });
    return regionNames[i18n.lang].of(code) || code;
  } catch {
    return code;
  }
}

/** «IT» → la bandierina (emoji). */
export function flag(code) {
  if (!code || !/^[A-Z]{2}$/.test(code)) return "";
  return String.fromCodePoint(...[...code].map((c) => 127397 + c.charCodeAt(0)));
}

/** Data di una prossima uscita, nel fuso dell'Edizione: «oggi alle 07:30», «lunedì 9 novembre alle 07:30». */
export function nextRun(iso, timeZone, now = Date.now()) {
  if (!iso) return "";
  const opts = timeZone ? { timeZone } : {};
  const d = new Date(iso);
  const dayOf = (t) => new Date(t).toLocaleDateString("en-CA", opts);
  const time = d.toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit", ...opts });
  if (dayOf(d) === dayOf(now)) return t("oggi alle {time}", { time });
  if (dayOf(d) === dayOf(now + 86400000)) return t("domani alle {time}", { time });
  return t("{day} alle {time}", { day: d.toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "long", ...opts }), time });
}

/** Colori per le iniziali dell'avatar (#76): coppie di tinte per il gradiente. Il server ne accetta 8. */
export const AVATAR_COLORS = [
  ["#6366F1", "#06B6D4"],
  ["#D946EF", "#8B5CF6"],
  ["#F43F5E", "#F97316"],
  ["#10B981", "#06B6D4"],
  ["#F59E0B", "#EF4444"],
  ["#3B82F6", "#6366F1"],
  ["#14B8A6", "#84CC16"],
  ["#64748B", "#334155"],
];
