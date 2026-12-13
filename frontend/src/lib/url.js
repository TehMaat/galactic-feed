// Un indirizzo che arriva dal server o da un feed si mostra e si apre solo se è http o https.
// Un link javascript: o data: in un feed non deve mai finire in un href o in window.open.
export function webUrl(value) {
  const text = String(value ?? "").trim();
  if (!text) return "";
  try {
    const { protocol } = new URL(text);
    return protocol === "http:" || protocol === "https:" ? text : "";
  } catch {
    return "";
  }
}
