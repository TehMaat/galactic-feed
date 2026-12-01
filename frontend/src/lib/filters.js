// Filtri del Notiziario (#68): le voci che si possono includere o escludere e il riepilogo a parole.
// Le chiavi sono le stesse del server (reading/query.py): t:<tag>, g:<gruppo>, f:<cartella>|f:none,
// s:<fonte>, c:<nazione>, v (video).
import { countryName, flag, folderColor } from "./format.js";
import { t, tn } from "./i18n.svelte.js";

/** Le sezioni del pannello Filtri, con le voci: { key, label, color?, icon? }. */
export function filterGroups(data) {
  const interests = [
    ...data.tags.map((t) => ({ key: `t:${t.id}`, label: t.name, color: folderColor(t.color) })),
    ...(data.interests.groups || []).filter((g) => g.mode === "interest").map((g) => ({ key: `g:${g.id}`, label: g.name, icon: "spark" })),
  ];
  const folders = [
    ...data.folders.map((f) => ({ key: `f:${f.id}`, label: f.name, color: folderColor(f.color) })),
    ...(data.sources.some((s) => s.folder_id == null) && data.folders.length ? [{ key: "f:none", label: t("Senza cartella"), color: folderColor("grigio") }] : []),
  ];
  const countries = [...new Set(data.sources.map((s) => s.country).filter(Boolean))].sort();
  return [
    { id: "interessi", title: t("Interessi"), items: interests },
    { id: "tipo", title: t("Tipo"), items: [{ key: "v", label: t("Video"), icon: "play" }] },
    { id: "cartelle", title: t("Cartelle"), items: folders },
    { id: "nazioni", title: t("Nazioni"), items: countries.length > 1 ? countries.map((c) => ({ key: `c:${c}`, label: `${flag(c)} ${countryName(c)}` })) : [] },
    { id: "fonti", title: t("Fonti"), items: data.sources.map((s) => ({ key: `s:${s.id}`, label: s.title, source: s })) },
  ].filter((g) => g.items.length);
}

/** Il nome leggibile di una chiave, per il riepilogo. */
export function keyLabel(key, data) {
  for (const group of filterGroups(data)) {
    const item = group.items.find((i) => i.key === key);
    if (item) return item.label;
  }
  return key === "v" ? t("Video") : t("una voce non più disponibile");
}

/** «Tutte · non letti · solo Spazio, Tecnologia · senza Motori». */
export function describeFilter(f, data) {
  const parts = [f.scope === "perte" ? t("Per te") : t("Tutte")];
  if (f.unread) parts.push(t("non letti"));
  if (f.inc.length) parts.push(t("solo {items}", { items: f.inc.map((k) => keyLabel(k, data)).join(", ") }));
  if (f.exc.length) parts.push(t("senza {items}", { items: f.exc.map((k) => keyLabel(k, data)).join(", ") }));
  return parts.join(" · ");
}

/** «12 notizie · 5 da leggere», «1 notizia · tutte lette» (#66). */
export function tallyText(tally) {
  if (!tally) return "";
  const n = tn(tally.total, "1 notizia", "{n} notizie");
  return tally.unread ? `${n} · ${t("{n} da leggere", { n: tally.unread })}` : tally.total ? `${n} · ${tally.total === 1 ? t("letta") : t("tutte lette")}` : t("Nessuna notizia");
}
