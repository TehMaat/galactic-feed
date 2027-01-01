import { describe, expect, it } from "vitest";
import { fontDescriptors, userFontChoice } from "../src/lib/userfont.js";

const user = (prefs = {}, font_file = { name: "Atlante", variable: false, url: "/api/me/font/file?v=2" }) => ({ prefs, font_file });

describe("font dell'utente (#98)", () => {
  it("appena caricato vale per interfaccia e articoli", () => {
    expect(userFontChoice(user(), true)).toEqual({ url: "/api/me/font/file?v=2", variable: false, ui: true, read: true });
  });

  it("si accende e si spegne separatamente", () => {
    expect(userFontChoice(user({ custom_font_ui: false }), true)).toMatchObject({ ui: false, read: true });
    expect(userFontChoice(user({ custom_font_read: false }), true)).toMatchObject({ ui: true, read: false });
  });

  it("niente senza un file o con la funzione spenta dall'amministratore", () => {
    expect(userFontChoice(user({}, null), true)).toBe(null);
    expect(userFontChoice(user(), false)).toBe(null);
    expect(userFontChoice(null, true)).toBe(null);
  });

  it("solo un font variabile dichiara tutti i pesi", () => {
    expect(fontDescriptors(true).weight).toBe("100 900");
    expect(fontDescriptors(false).weight).toBe("normal");
  });
});
