// Consigli di fonti con l'AI (#47): le categorie da proporre e i testi dell'avanzamento.
import { t } from "./i18n.svelte.js";

/** Le categorie tra cui scegliere: prima i gruppi accesi come interesse, poi gli altri. I silenziati no. */
export function topics(interests) {
  const own = (interests?.groups || []).filter((g) => g.mode !== "mute" && g.words?.length);
  const pick = (g) => ({ key: `g${g.id}`, name: g.name, body: { group_id: g.id } });
  return [
    ...own.filter((g) => g.mode === "interest").map(pick),
    ...own.filter((g) => g.mode !== "interest").map(pick),
    ...(interests?.presets || []).map((p) => ({ key: `p${p.id}`, name: p.name, body: { preset_id: p.id } })),
  ];
}

export function progressLabel(job, web) {
  if (job.status === "checking") return t("Controllo i siti trovati: {n} su {total}…", { n: job.checked, total: job.total });
  return web ? t("L'AI cerca sul web: di solito ci mette meno di un minuto…") : t("Il modello pensa alle fonti che conosce…");
}
