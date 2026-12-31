// Genera tutte le icone dell'app da una sola sorgente, docs/img/logo.svg (#154): «npm run icons».
// Web e PWA in public/icons/, launcher e avvio di Android in app-android/. Dopo una modifica al logo
// si rilancia e basta: le icone non si ritoccano a mano, così sono uguali ovunque.
// Usa il Chromium di Playwright (dipendenza di sviluppo); se non è installato:
// «npx playwright install chromium», oppure CHROMIUM_PATH=/percorso/del/browser.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";

const repo = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const web = join(repo, "frontend", "public", "icons");
const res = join(repo, "app-android", "android", "app", "src", "main", "res");

const logo = readFileSync(join(repo, "docs", "img", "logo.svg"), "utf8");
const defs = logo.match(/<defs>.*?<\/defs>/s)[0];
const background = logo.match(/<rect [^>]*\/>/)[0];
const drawing = logo.slice(logo.indexOf(background) + background.length, logo.lastIndexOf("</svg>"));

/**
 * Il logo in un quadrato di 64 unità.
 * shape: «rounded» (angoli del logo), «square» (pieno, la maschera la mette il sistema), «circle», «none» (senza sfondo).
 * scale: quanto è grande il disegno rispetto al logo, per restare nella zona sicura delle maschere.
 */
function icon(shape, scale = 1) {
  const back = {
    rounded: background,
    square: background.replace(/ rx="[^"]*"/, ""),
    circle: background.replace(/ rx="[^"]*"/, ' rx="32"'),
    none: "",
  }[shape];
  const move = 32 * (1 - scale);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">${defs}${back}<g transform="translate(${move} ${move}) scale(${scale})">${drawing}</g></svg>`;
}

const DENSITIES = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 };

// Schermata d'avvio (Android fino alla 11): il logo al centro sul blu dell'app. [cartella, larghezza, altezza]
const SPLASH_COLOR = "#0c0f1c";
const SPLASHES = [
  ["drawable", 480, 320],
  ["drawable-land-mdpi", 480, 320], ["drawable-land-hdpi", 800, 480], ["drawable-land-xhdpi", 1280, 720],
  ["drawable-land-xxhdpi", 1600, 960], ["drawable-land-xxxhdpi", 1920, 1280],
  ["drawable-port-mdpi", 320, 480], ["drawable-port-hdpi", 480, 800], ["drawable-port-xhdpi", 720, 1280],
  ["drawable-port-xxhdpi", 960, 1600], ["drawable-port-xxxhdpi", 1280, 1920],
];

// [file, svg, lato del disegno, larghezza e altezza se diverse dal lato, colore dietro]
const PNGS = [
  [join(web, "icon-192.png"), icon("rounded"), 192],
  [join(web, "icon-512.png"), icon("rounded"), 512],
  // Zona sicura delle icone «maskable»: un cerchio largo l'80% del lato.
  [join(web, "icon-maskable-512.png"), icon("square", 0.86), 512],
  // iOS mette da solo gli angoli e rende nere le parti trasparenti: quadrato pieno.
  [join(web, "apple-touch-icon.png"), icon("square"), 180],
  ...Object.entries(DENSITIES).flatMap(([name, density]) => [
    [join(res, `mipmap-${name}`, "ic_launcher.png"), icon("rounded"), 48 * density],
    [join(res, `mipmap-${name}`, "ic_launcher_round.png"), icon("circle", 0.86), 48 * density],
    // Icona adattiva: 108 dp, con il disegno nel cerchio sicuro di 66 dp. Lo sfondo è un drawable a parte.
    [join(res, `mipmap-${name}`, "ic_launcher_foreground.png"), icon("none", 0.667), 108 * density],
  ]),
  ...SPLASHES.map(([folder, w, h]) => [join(res, folder, "splash.png"), icon("rounded"), Math.round(Math.min(w, h) * 0.28), w, h, SPLASH_COLOR]),
];

writeFileSync(join(web, "favicon.svg"), `${icon("rounded")}\n`);

const browser = await chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {});
try {
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  for (const [target, svg, size, width = size, height = size, color = "transparent"] of PNGS) {
    await page.setViewportSize({ width, height });
    await page.setContent(`<style>html{background:${color}}body{margin:0;height:100vh;display:grid;place-items:center}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`);
    mkdirSync(dirname(target), { recursive: true });
    await page.screenshot({ path: target, omitBackground: true });
    console.log(`${relative(repo, target)} (${width}×${height})`);
  }
} finally {
  await browser.close();
}
