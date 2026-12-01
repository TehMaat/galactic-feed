// Ogni testo passato a t() o tn() nell'interfaccia ha la sua traduzione in inglese (#116).
import { describe, expect, it } from "vitest";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import en from "../src/lib/i18n/en.js";
import { browserLang, i18n, savedLang, setLang, t, tn } from "../src/lib/i18n.svelte.js";

const SRC = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "src");
const STRING = String.raw`"((?:[^"\\]|\\.)*)"`;
const CALLS = [new RegExp(String.raw`\bt[k]?\(\s*` + STRING, "g"), new RegExp(String.raw`\btn\([^,()]+(?:\([^()]*\))?,\s*` + STRING + String.raw`,\s*` + STRING, "g")];

function files(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === "i18n" ? [] : files(p);
    if (e.name === "i18n.svelte.js") return [];
    return /\.(svelte|js)$/.test(e.name) ? [p] : [];
  });
}

function used() {
  const keys = new Map();
  for (const file of files(SRC)) {
    const text = fs.readFileSync(file, "utf8");
    for (const re of CALLS) {
      for (const m of text.matchAll(re)) {
        for (const s of m.slice(1)) if (s !== undefined) keys.set(JSON.parse(`"${s}"`), path.relative(SRC, file));
      }
    }
  }
  return keys;
}

describe("traduzioni", () => {
  it("ogni testo dell'interfaccia ha la traduzione inglese", () => {
    const missing = [...used()].filter(([k]) => !(k in en)).map(([k, f]) => `${f}: ${k}`);
    expect(missing).toEqual([]);
  });

  it("le traduzioni hanno gli stessi segnaposto", () => {
    const names = (s) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
    const wrong = Object.entries(en).filter(([k, v]) => names(k).join() !== names(v).join()).map(([k]) => k);
    expect(wrong).toEqual([]);
  });

  it("t() e tn() traducono e riempiono i segnaposto", () => {
    setLang("en");
    expect(t("{n} giorni", { n: 3 })).toBe("3 days");
    expect(tn(1, "1 ora", "{n} ore")).toBe("1 hour");
    expect(tn(5, "1 ora", "{n} ore")).toBe("5 hours");
    setLang("it");
    expect(t("{n} giorni", { n: 3 })).toBe("3 giorni");
    expect(i18n.lang).toBe("it");
  });

  it("la lingua del browser, se l'app la conosce", () => {
    expect(browserLang(["en-US", "it"])).toBe("en");
    expect(browserLang(["de-DE", "it-IT"])).toBe("it");
    expect(browserLang(["fr"])).toBe("it");
  });

  it("la lingua dell'ultima volta, dal cookie", () => {
    expect(savedLang("a=1; gf_lang=en; b=2")).toBe("en");
    expect(savedLang("gf_lang=fr")).toBe(null);
    expect(savedLang("")).toBe(null);
  });
});
