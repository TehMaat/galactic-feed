import { describe, expect, it } from "vitest";
import { storyIn, storySources } from "../src/lib/stories.js";

const orbita = { id: 1, published_at: "2026-11-01T08:00:00Z", source: { id: 10, title: "Orbita" } };
const also = (article_id, source_id, title, published_at) => ({ article_id, source_id, title, published_at, icon: null, folder_id: null });

describe("notizie su più fonti (#71)", () => {
  it("elenca ogni fonte una volta, dalla prima che l'ha pubblicata", () => {
    const a = { ...orbita, also_on: [also(2, 11, "Bit & Byte", "2026-11-01T07:00:00Z"), also(3, 11, "Bit & Byte", "2026-11-01T09:00:00Z"), also(4, 10, "Orbita", "2026-11-01T10:00:00Z")] };
    expect(storySources(a).map((s) => [s.title, s.article_id])).toEqual([["Bit & Byte", 2], ["Orbita", 1]]);
  });

  it("l'ordine resta lo stesso aprendo un'altra versione", () => {
    const first = { ...orbita, also_on: [also(2, 11, "Bit & Byte", "2026-11-01T09:00:00Z")] };
    const second = { id: 2, published_at: "2026-11-01T09:00:00Z", source: { id: 11, title: "Bit & Byte" }, also_on: [also(1, 10, "Orbita", "2026-11-01T08:00:00Z")] };
    expect(storySources(first).map((s) => s.article_id)).toEqual(storySources(second).map((s) => s.article_id));
  });

  it("una notizia di una sola fonte ha solo la sua", () => {
    expect(storySources({ ...orbita, also_on: [] })).toHaveLength(1);
    expect(storySources(null)).toEqual([]);
  });

  it("ritrova nell'elenco la card di un'altra versione", () => {
    const items = [{ ...orbita, also_on: [also(2, 11, "Bit & Byte", "")] }, { id: 5, also_on: [] }];
    expect(storyIn(items, 2).id).toBe(1);
    expect(storyIn(items, 5).id).toBe(5);
    expect(storyIn(items, 9)).toBe(null);
  });
});
