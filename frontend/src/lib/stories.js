// Una notizia uscita su più fonti (#71): quali fonti mostrare nella card e quale versione è aperta.

/**
 * Le fonti di una notizia, ognuna una volta sola, dalla prima che l'ha pubblicata:
 * [{article_id, id, title, icon, folder_id}]. L'ordine non cambia passando da una versione all'altra.
 */
export function storySources(article) {
  if (!article) return [];
  const own = { ...article.source, article_id: article.id, published_at: article.published_at };
  const others = (article.also_on || []).map((o) => ({
    id: o.source_id, title: o.title, icon: o.icon, folder_id: o.folder_id, article_id: o.article_id, published_at: o.published_at || "",
  }));
  // Della fonte dell'articolo aperto vale quell'articolo, anche se la stessa fonte ne ha un altro.
  const seen = new Set([own.id]);
  const list = [own];
  for (const o of others) {
    if (seen.has(o.id)) continue;
    seen.add(o.id);
    list.push(o);
  }
  return list.sort((a, b) => String(a.published_at).localeCompare(String(b.published_at)) || a.article_id - b.article_id);
}

/** L'articolo dell'elenco che mostra questa notizia: lui stesso, o quello di cui è un'altra versione. */
export function storyIn(items, id) {
  return items.find((a) => a.id === id) || items.find((a) => a.also_on?.some((o) => o.article_id === id)) || null;
}
