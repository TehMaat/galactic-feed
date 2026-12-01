import { afterEach, describe, expect, it, vi } from "vitest";
import { navigate, tabMotion } from "../src/lib/motion.js";

// Nei test Svelte usa la versione per il server, dove flushSync non fa niente: qui la si sostituisce.
vi.mock("svelte", () => ({ flushSync: (fn) => fn?.() }));

afterEach(() => vi.unstubAllGlobals());

// Uno schermo largo o stretto, e «Riduci movimento» acceso o spento.
function screen({ wide = false, still = false } = {}) {
  vi.stubGlobal("window", {
    matchMedia: (q) => ({ matches: q.includes("min-width") ? wide : q.includes("reduced-motion") ? still : false }),
    innerHeight: 800,
  });
}

describe("tabMotion (#104)", () => {
  it("dal Profilo alle sue pagine avanti, e indietro verso il Profilo", () => {
    screen();
    expect(tabMotion("profilo", "impostazioni")).toBe("push");
    expect(tabMotion("profilo", "fonti")).toBe("push");
    expect(tabMotion("salvati", "profilo")).toBe("pop");
    expect(tabMotion("amministrazione", "profilo")).toBe("pop");
  });

  it("tra le sezioni della Dock, e sul computer, solo una dissolvenza", () => {
    screen();
    expect(tabMotion("oggi", "cerca")).toBe("fade");
    expect(tabMotion("cerca", "profilo")).toBe("fade");
    screen({ wide: true });
    expect(tabMotion("profilo", "impostazioni")).toBe("fade");
  });

  it("niente animazione restando sulla stessa sezione", () => {
    screen();
    expect(tabMotion("oggi", "oggi")).toBeNull();
  });
});

describe("navigate (#104)", () => {
  it("tra sezioni allo stesso livello niente View Transition (#127)", () => {
    screen();
    const start = vi.fn();
    vi.stubGlobal("document", { visibilityState: "visible", documentElement: { dataset: {} }, startViewTransition: start });
    const update = vi.fn();
    navigate("fade", update);
    expect(update).toHaveBeenCalledOnce();
    expect(start).not.toHaveBeenCalled();
  });

  it("senza View Transitions cambia lo stato subito", () => {
    screen();
    vi.stubGlobal("document", { visibilityState: "visible", documentElement: { dataset: {} } });
    const update = vi.fn();
    navigate("push", update);
    expect(update).toHaveBeenCalledOnce();
  });

  it("con «Riduci movimento» resta solo la dissolvenza", async () => {
    screen({ still: true });
    const root = { dataset: {} };
    let seen = null;
    vi.stubGlobal("document", {
      visibilityState: "visible",
      documentElement: root,
      startViewTransition(cb) {
        seen = root.dataset.vt;
        cb();
        return { finished: Promise.resolve() };
      },
    });
    const update = vi.fn();
    navigate("push", update);
    expect(seen).toBe("fade");
    expect(update).toHaveBeenCalledOnce();
    await Promise.resolve();
    await Promise.resolve();
    expect(root.dataset.vt).toBeUndefined();
  });
});
