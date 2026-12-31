// Screenshot della documentazione (#55). Prepara un'istanza con dati inventati (utenti, cartelle,
// fonti, interessi, un'Edizione) e fotografa le schermate principali su telefono e computer, in
// chiaro e in scuro. Le immagini vanno in docs/img/screenshot/<lingua>/ in WebP, senza metadati, come
// <schermata>-<dispositivo>-light|dark.webp (standard comune, .github/standard/readme.md).
// Una lingua per volta (#116): SHOT_LANG=en per l'inglese, con dati e interfaccia in inglese.
//
//   npm run build && npm run screenshots

import { expect, test } from "@playwright/test";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const LANG = process.env.SHOT_LANG === "en" ? "en" : "it";
const PORT = LANG === "en" ? 8297 : 8197;
const BASE = `http://127.0.0.1:${PORT}`;
const OUT = path.resolve(here, "..", "..", "docs", "img", "screenshot", LANG);
const LOG = path.join(os.tmpdir(), `galactic-feed-screenshots-${LANG}`, "server.log");
const SITE = `http://127.0.0.1:${PORT + 1}`;
const LOCALE = LANG === "en" ? { locale: "en-GB", timezoneId: "Europe/London" } : { locale: "it-IT", timezoneId: "Europe/Rome" };
// I testi che servono per trovare i pulsanti e i dati demo, nelle due lingue.
const L = {
  it: {
    username: "Nome utente", signIn: "Entra", today: "Oggi", firstStart: /Primo avvio/, news: "Notiziario", filters: "Filtri",
    look: "Aspetto", users: "Utenti e inviti", instant: /^Notifiche immediate/, folders: ["Spazio", "Tecnologia", "Tempo libero"], presets: ["Scienza", "Tecnologia"],
    keyword: "Luna", edition: "Il Mattino", morning: "Mattina", spaceOnly: "Solo spazio", noteTeo: "Per Teo", noteNora: "Per Nora",
  },
  en: {
    username: "Username", signIn: "Sign in", today: "Today", firstStart: /First start/, news: "News feed", filters: "Filters",
    look: "Look", users: "Users and invitations", instant: /^Immediate notifications/, folders: ["Space", "Technology", "Free time"], presets: ["Science", "Technology"],
    keyword: "Moon", edition: "The Morning", morning: "Morning", spaceOnly: "Space only", noteTeo: "For Teo", noteNora: "For Nora",
  },
}[LANG];
const TODAY = `section[aria-label='${L.today}']`;
const PHONE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const COMPUTER = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 };
const ADMIN = { username: "livia", display_name: "Livia Ferraris", password: "una-password-di-prova" };
const SECOND = { username: "teo", display_name: "Teo Marchetti", password: "un'altra-password-di-prova" };

test.describe.configure({ mode: "serial" });
fs.mkdirSync(OUT, { recursive: true });

/** Salva lo screenshot in WebP: lo converte il browser stesso, così non servono altri programmi. */
async function shot(page, name) {
  // Niente cursore lampeggiante, animazioni ferme, toast spariti.
  await page.addStyleTag({ content: "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}.toast{display:none!important}" });
  await page.waitForTimeout(300);
  const png = await page.screenshot();
  const webp = await page.evaluate(async (b64) => {
    const img = new Image();
    img.src = `data:image/png;base64,${b64}`;
    await img.decode();
    const canvas = document.createElement("canvas");
    canvas.width = img.naturalWidth;
    canvas.height = img.naturalHeight;
    canvas.getContext("2d").drawImage(img, 0, 0);
    return canvas.toDataURL("image/webp", 0.86).split(",")[1];
  }, png.toString("base64"));
  const file = name.replace(/-chiaro$/, "-light").replace(/-scuro$/, "-dark");
  fs.writeFileSync(path.join(OUT, `${file}.webp`), Buffer.from(webp, "base64"));
}

async function api(request, method, url, data) {
  const res = await request.fetch(`/api${url}`, { method, data });
  expect(res.ok(), `${method} ${url}: ${res.status()} ${await res.text()}`).toBeTruthy();
  return res.json();
}

async function newPage(browser, device, scheme) {
  const context = await browser.newContext({ ...device, colorScheme: scheme, baseURL: BASE, ...LOCALE });
  return context.newPage();
}

async function login(page, who = ADMIN) {
  await page.goto("/");
  await page.getByLabel(L.username).fill(who.username);
  await page.getByLabel("Password", { exact: true }).fill(who.password);
  await page.getByRole("button", { name: L.signIn, exact: true }).click();
  await expect(page.locator(TODAY)).toBeVisible();
}

test("primo avvio e dati demo", async ({ browser }) => {
  const page = await newPage(browser, PHONE, "light");
  await page.goto("/");
  await expect(page.getByRole("heading", { name: L.firstStart })).toBeVisible();
  await shot(page, "primo-avvio-telefono-chiaro");

  const code = fs.readFileSync(LOG, "utf8").match(/Codice di primo avvio: ([A-Z2-9]{10})/)[1];
  const r = page.request;
  await api(r, "POST", "/auth/setup", { ...ADMIN, code });

  const folders = {};
  const [space, tech, free] = L.folders;
  for (const name of L.folders) {
    folders[name] = (await api(r, "POST", "/folders", { name })).folder.id;
  }
  const sources = [
    ["orione.xml", space], ["gazzettino.xml", space],
    ["officina.xml", tech], ["circuiti.xml", tech],
    ["pedale.xml", free],
  ];
  for (const [file, folder] of sources) {
    await api(r, "POST", "/sources", { url: `${SITE}/${file}`, folder_id: folders[folder] });
  }

  // Interessi: due gruppi pronti accesi e una parola chiave importante.
  const interests = await api(r, "GET", "/interests");
  const presets = interests.presets || [];
  for (const name of L.presets) {
    const preset = presets.find((p) => p.name === name);
    if (preset) await api(r, "POST", "/groups", { preset_id: preset.id, mode: "interest", level: "media" });
  }
  await api(r, "POST", "/interests/keywords", { keyword: L.keyword, level: "alta" });

  // Un'Edizione del mattino, con un'uscita già pronta.
  const created = await api(r, "POST", "/edition-configs", { name: L.edition, active: true });
  const config = created.configs.find((c) => c.name === L.edition).id;
  await api(r, "POST", "/editions", { config_id: config });

  // Profilo (#76) e preset del Notiziario (#68): un colore per le iniziali e due preset.
  await api(r, "PATCH", "/me", {
    avatar_color: 0,
    prefs: { lang: LANG, presets: [
      { id: "mattina", name: L.morning, filter: { scope: "perte", unread: true, inc: [], exc: [] } },
      { id: "solo-spazio", name: L.spaceOnly, filter: { scope: "tutte", unread: false, inc: [`f:${folders[space]}`], exc: [] } },
    ] },
  });
  // Qualche articolo aperto, per le statistiche (#78).
  const list = await api(r, "GET", "/articles?view=tutti");
  for (const a of list.items.slice(2, 7)) await api(r, "PUT", `/articles/${a.id}/read`);

  // Un secondo utente, invitato dall'amministratrice.
  const invite = await api(r, "POST", "/admin/invites", { note: L.noteTeo });
  const token = invite.invite.url.split("/").pop();
  const other = await browser.newContext({ baseURL: BASE, ...LOCALE });
  await api(other.request, "POST", `/invites/${token}/accept`, SECOND);
  await other.close();
  // E un invito ancora da usare, per la lista in Amministrazione.
  await api(r, "POST", "/admin/invites", { note: L.noteNora });
  await page.context().close();
});

for (const scheme of ["light", "dark"]) {
  const tone = scheme === "light" ? "chiaro" : "scuro";

  test(`telefono, ${tone}`, async ({ browser }) => {
    const page = await newPage(browser, PHONE, scheme);
    await login(page);
    const oggi = page.locator(TODAY);
    await expect(oggi.locator(".card").first()).toBeVisible();
    await expect(oggi.locator(".ed-card").first()).toBeVisible();
    await shot(page, `oggi-telefono-${tone}`);

    if (scheme === "light") {
      await oggi.locator(".ed-card").first().click();
      await page.waitForTimeout(800);
      await shot(page, "edizione-telefono-chiaro");
      await page.keyboard.press("Escape");
      await page.waitForTimeout(400);
    }

    await oggi.locator(".card").first().click();
    await page.waitForTimeout(800);
    await shot(page, `articolo-telefono-${tone}`);
    await page.keyboard.press("Escape");
    await page.waitForTimeout(400);

    if (scheme === "light") {
      await page.getByRole("button", { name: L.news }).click();
      await page.waitForTimeout(800);
      await page.getByRole("button", { name: L.filters, exact: true }).click();
      await page.waitForTimeout(700);
      await shot(page, "filtri-telefono-chiaro");
      await page.keyboard.press("Escape");

      await page.goto("/fonti");
      await expect(page.locator(".src-row").first()).toBeVisible();
      await shot(page, "fonti-telefono-chiaro");
      await page.goto("/interessi");
      await page.waitForTimeout(800);
      await shot(page, "interessi-telefono-chiaro");
      await page.goto("/impostazioni");
      await page.locator(".settings-search.main input").fill("dark");
      await page.waitForTimeout(600);
      await shot(page, "impostazioni-ricerca-telefono-chiaro");
      // Il sottomenù delle Impostazioni (#102).
      await page.locator(".settings-search.main input").fill("");
      await expect(page.locator(".settings-menu")).toBeVisible();
      await page.waitForTimeout(400);
      await shot(page, "impostazioni-telefono-chiaro");
    }
    await page.goto("/profilo");
    await expect(page.locator(".stat-grid")).toBeVisible();
    await page.waitForTimeout(500);
    await shot(page, `profilo-telefono-${tone}`);

    // Calendario dalla data in alto e giornata (#129): prima si salvano due notizie, per il puntino.
    if (scheme === "light") {
      const list = await (await page.request.get("/api/articles?view=tutti&limit=3")).json();
      await page.request.post("/api/articles/sync", { data: { actions: list.items.slice(0, 2).map((a) => ({ id: a.id, saved: true })) } });
      await page.locator(".appbar .date-pill").click();
      await expect(page.locator(".sheet.is-open .cal-grid")).toBeVisible();
      await page.waitForTimeout(700);
      await shot(page, "calendario-telefono-chiaro");
      await page.locator(".sheet.is-open .cal-day.is-today").click();
      await expect(page.locator(".giorno-view h2")).toBeVisible();
      await page.waitForTimeout(900);
      await shot(page, "giorno-telefono-chiaro");
    }
    await page.context().close();
  });

  test(`computer, ${tone}`, async ({ browser }) => {
    const page = await newPage(browser, COMPUTER, scheme);
    await login(page);
    await expect(page.locator(`${TODAY} .card`).first()).toBeVisible();
    await page.locator(`${TODAY} .card`).first().click();
    await page.waitForTimeout(800);
    await shot(page, `oggi-computer-${tone}`);
    if (scheme === "dark") {
      await page.locator(`${TODAY} .ed-card`).first().click();
      await page.waitForTimeout(800);
      await shot(page, "edizione-computer-scuro");
    }
    await page.goto("/profilo");
    await expect(page.locator(".stat-grid")).toBeVisible();
    await page.waitForTimeout(500);
    await shot(page, `profilo-computer-${tone}`);

    if (scheme === "light") {
      await page.goto("/impostazioni");
      await page.locator(".page-nav").getByRole("button", { name: L.look }).click();
      await page.waitForTimeout(600);
      await shot(page, "impostazioni-aspetto-computer-chiaro");
    } else {
      await page.goto("/amministrazione");
      await page.locator(".page-nav").getByRole("button", { name: L.users }).click();
      await expect(page.getByText("Teo Marchetti").first()).toBeVisible();
      await page.waitForTimeout(600);
      await shot(page, "amministrazione-computer-scuro");
    }
    await page.context().close();
  });
}

test("accesso", async ({ browser }) => {
  const page = await newPage(browser, PHONE, "dark");
  await page.goto("/");
  await expect(page.getByLabel(L.username)).toBeVisible();
  await shot(page, "accesso-telefono-scuro");
  await page.context().close();
});

// La pagina «Segnale perso» dell'app Android (#141): la stessa res/raw/server_error.html che riempie
// MainActivity.java, con i testi italiani di strings.xml e un server inventato.
test("app Android: segnale perso", async ({ browser }) => {
  const res = path.resolve(here, "..", "..", "app-android", "android", "app", "src", "main", "res");
  const strings = Object.fromEntries(
    [...fs.readFileSync(path.join(res, "values", "strings.xml"), "utf8").matchAll(/<string name="([^"]+)"[^>]*>([^<]*)<\/string>/g)]
      .map(([, k, v]) => [k, v.replace(/\\'/g, "'")]),
  );
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  const font = (name) => fs.readFileSync(path.join(res, "raw", name)).toString("base64");
  const version = fs.readFileSync(path.resolve(here, "..", "..", "VERSION"), "utf8").trim();
  const fill = {
    lang: "it", title: esc(strings.server_error_title), subtitle: esc(strings.server_error_subtitle),
    label: esc(strings.server_error_label), server: "notizie.example.org", text: esc(strings.server_error_message),
    retry: esc(strings.server_error_retry), change: esc(strings.server_change), auto_one: strings.server_error_auto_one,
    auto_many: strings.server_error_auto_many, auto_now: strings.server_error_auto_now, version, delay: "12",
    font_display: font("font_display.woff2"), font_italic: font("font_italic.woff2"),
  };
  const html = fs.readFileSync(path.join(res, "raw", "server_error.html"), "utf8").replace(/\{\{(\w+)\}\}/g, (m, k) => fill[k] ?? m);
  for (const [scheme, tone] of [["dark", "scuro"], ["light", "chiaro"]]) {
    const page = await newPage(browser, PHONE, scheme);
    await page.setContent(html);
    await expect(page.getByRole("heading", { name: "Segnale perso." })).toBeVisible();
    await shot(page, `app-segnale-perso-telefono-${tone}`);
    await page.context().close();
  }
});

// L'Edizione come giornale (#92), con i pezzi scritti da un modello finto (server.mjs). In fondo, perché
// accende l'AI: alla fine tutto torna com'era.
test("giornale", async ({ browser }) => {
  const page = await newPage(browser, PHONE, "light");
  await login(page);
  const r = page.request;
  const before = await api(r, "GET", "/admin/ai");
  await api(r, "PUT", "/admin/ai", { provider: "ollama", base_url: `${SITE}/v1`, model: "demo" });
  const config = (await api(r, "GET", "/edition-configs")).configs.find((c) => c.name === L.edition).id;
  await api(r, "PATCH", `/edition-configs/${config}`, { layout: "paper" });
  const id = (await api(r, "GET", "/editions/today")).editions[0].id;
  await expect.poll(async () => (await api(r, "GET", `/editions/${id}`)).edition.paper.writing, { timeout: 30_000 }).toBe(0);
  await page.goto(`/?e=${id}`);
  await expect(page.locator(".np-lead")).toBeVisible();
  await page.waitForTimeout(800);
  await shot(page, "giornale-telefono-chiaro");
  await page.context().close();

  const wide = await newPage(browser, COMPUTER, "light");
  await login(wide);
  await wide.goto(`/?e=${id}`);
  await expect(wide.locator(".np-lead")).toBeVisible();
  await wide.waitForTimeout(800);
  await shot(wide, "giornale-computer-chiaro");
  await api(wide.request, "PATCH", `/edition-configs/${config}`, { layout: "list" });
  await api(wide.request, "PUT", "/admin/ai", { provider: before.provider, base_url: before.base_url, model: before.model });
  await wide.context().close();
});

test("notifiche immediate", async ({ browser }) => {
  const page = await newPage(browser, COMPUTER, "light");
  await login(page);
  await page.goto("/amministrazione");
  await page.getByRole("button", { name: L.instant }).first().click();
  await expect(page.getByText("google-services.json")).toBeVisible();
  await page.waitForTimeout(600);
  await shot(page, "notifiche-immediate-computer-chiaro");
  await page.context().close();
});
