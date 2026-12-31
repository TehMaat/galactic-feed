// Impaginazione dell'Edizione come giornale (#92). I pezzi arrivano dal più importante.

/** Apertura, spalla accanto, il resto in sezioni per cartella (nell'ordine in cui compaiono) e «in breve». */
export function layout(stories) {
  const lead = stories.find((s) => s.size === "lead") || null;
  const [side = null, ...rest] = stories.filter((s) => s.size === "story");
  const sections = [];
  for (const s of rest) {
    const title = s.section?.title || "";
    let section = sections.find((x) => x.title === title);
    if (!section) sections.push((section = { title, color: s.section?.color || "grigio", stories: [] }));
    section.stories.push(s);
  }
  return { lead, side, sections, briefs: stories.filter((s) => s.size === "brief") };
}
