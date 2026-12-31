import { describe, expect, it } from "vitest";
import { progressLabel, topics } from "../src/lib/suggestions.js";

describe("consigli di fonti con l'AI (#47)", () => {
  it("prima i gruppi accesi, poi gli altri e quelli pronti; mai i silenziati o vuoti", () => {
    const interests = {
      groups: [
        { id: 1, name: "Cinema", mode: "off", words: ["film"] },
        { id: 2, name: "Calcio", mode: "mute", words: ["gol"] },
        { id: 3, name: "Spazio", mode: "interest", words: ["razzo"] },
        { id: 4, name: "Vuoto", mode: "interest", words: [] },
      ],
      presets: [{ id: 9, name: "Videogiochi", words: ["console"] }],
    };
    expect(topics(interests).map((x) => x.name)).toEqual(["Spazio", "Cinema", "Videogiochi"]);
    expect(topics(interests)[0].body).toEqual({ group_id: 3 });
    expect(topics(interests)[2].body).toEqual({ preset_id: 9 });
    expect(topics(null)).toEqual([]);
  });

  it("l'avanzamento dice se si cerca sul web e quanti siti sono controllati", () => {
    expect(progressLabel({ status: "searching" }, true)).toContain("sul web");
    expect(progressLabel({ status: "searching" }, false)).not.toContain("web");
    expect(progressLabel({ status: "checking", checked: 3, total: 12 }, true)).toContain("3 su 12");
  });
});
