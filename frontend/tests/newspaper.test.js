import { describe, expect, it } from "vitest";
import { layout } from "../src/lib/newspaper.js";

const s = (article_id, size, title) => ({ article_id, size, section: title ? { title, color: "blu" } : null });

describe("Edizione come giornale (#92)", () => {
  it("apertura, spalla, sezioni nell'ordine d'importanza e notizie in breve", () => {
    const page = layout([s(1, "lead", "Città"), s(2, "story", "Sport"), s(3, "story", "Sport"), s(4, "story", ""), s(5, "story", "Sport"), s(6, "brief", "Città")]);
    expect(page.lead.article_id).toBe(1);
    expect(page.side.article_id).toBe(2);
    expect(page.sections.map((x) => [x.title, x.stories.map((y) => y.article_id)])).toEqual([["Sport", [3, 5]], ["", [4]]]);
    expect(page.briefs.map((x) => x.article_id)).toEqual([6]);
  });

  it("un'uscita con una notizia sola, o vuota, non si rompe", () => {
    expect(layout([s(1, "lead")])).toMatchObject({ side: null, sections: [], briefs: [] });
    expect(layout([]).lead).toBeNull();
  });
});
