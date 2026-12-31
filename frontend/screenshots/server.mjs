// Ambiente per gli screenshot della documentazione (#55): tutto inventato.
// - un sito di notizie finto su http://127.0.0.1:8198, con cinque testate che non esistono;
// - il server di Galactic Feed su http://127.0.0.1:8197, con un database nuovo e la PWA compilata.
// In inglese (SHOT_LANG=en) le porte sono 8298 e 8297, e testate e articoli sono in inglese.
// Nomi, testate, articoli e indirizzi sono di fantasia: negli screenshot non deve comparire
// niente di reale (siti, loghi, persone). Il codice di primo avvio finisce nel log, come sempre.

import { spawn } from "node:child_process";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "..", "..");
// Una lingua per volta (#116): SHOT_LANG=it (predefinita) o en, con le sue porte e i suoi dati.
const LANG = process.env.SHOT_LANG === "en" ? "en" : "it";
const PORT = LANG === "en" ? 8297 : 8197;
export const WORK = path.join(os.tmpdir(), `galactic-feed-screenshots-${LANG}`);
fs.rmSync(WORK, { recursive: true, force: true });
fs.mkdirSync(WORK, { recursive: true });

const SITE = `http://127.0.0.1:${PORT + 1}`;
const now = Date.now();

const paragraphsIt = (lead, topic) =>
  [
    lead,
    `Chi segue ${topic} da qualche anno lo sa: le notizie vere arrivano piano, una conferma alla volta. Anche questa volta i primi dati sono stati letti e riletti prima di essere annunciati.`,
    "Il gruppo di lavoro ha pubblicato i numeri completi, con le tabelle e le note sui metodi usati. Chiunque può rifare i conti e controllare dove le stime sono più incerte.",
    "Restano domande aperte, e i prossimi mesi diranno quanto reggono le prime conclusioni. Intanto il calendario è già fitto: nuove misure, un secondo gruppo indipendente e un incontro pubblico in primavera.",
    "«Non è un punto d'arrivo», ha detto la coordinatrice del progetto, «ma un buon punto da cui ripartire con più strumenti e più persone».",
  ]
    .map((p) => `<p>${p}</p>`)
    .join("");

// [titolo, estratto, ore fa, categoria]
const SOURCES_IT = {
  "orione.xml": {
    title: "Cronache di Orione",
    topic: "lo spazio",
    items: [
      ["La sonda Aurora-7 manda la prima foto ravvicinata della luna ghiacciata di Teti", "Crepe lunghe centinaia di chilometri e una superficie più giovane del previsto.", 0.6, "Spazio"],
      ["Perché le prossime missioni lunari puntano tutte al polo sud", "Ghiaccio nei crateri in ombra perenne: acqua, ossigeno e carburante.", 2.5, "Luna"],
      ["Come si misura la distanza di una galassia lontana", "Parallasse, Cefeidi e redshift: la scala delle distanze spiegata bene.", 6, "Astronomia"],
      ["Un telescopio sul lato nascosto della Luna: il progetto è pronto", "Lontano dal rumore radio della Terra si ascolta l'universo giovane.", 20, "Luna"],
    ],
  },
  "gazzettino.xml": {
    title: "Il Gazzettino Stellare",
    topic: "l'astronomia",
    items: [
      ["Pioggia di meteore stanotte: gli orari migliori per guardarla", "Cielo sereno quasi ovunque, picco dopo mezzanotte.", 1.2, "Astronomia"],
      ["Nuova cometa scoperta da un gruppo di astrofili", "Sarà visibile a occhio nudo a febbraio, se resiste al Sole.", 9, "Astronomia"],
      // La stessa notizia di «Cronache di Orione»: nell'Edizione si vede «su 2 fonti» (#91).
      ["Un telescopio sul lato nascosto della Luna: il progetto è pronto", "Antenne in un cratere, lontano dal rumore radio della Terra.", 4, "Luna"],
      ["Il planetario cittadino riapre con una cupola nuova", "Proiezioni in 8K e serate dedicate alle scuole.", 30, "Eventi"],
    ],
  },
  "officina.xml": {
    title: "Officina Byte",
    topic: "la tecnologia",
    items: [
      ["Un server di casa in un mini PC da 150 euro: guida passo passo", "Docker, backup automatici e consumi sotto i 10 watt.", 1.5, "Tecnologia"],
      ["Le web app su telefono: cosa possono fare davvero", "Notifiche, badge, lettura offline e installazione.", 4, "Tecnologia"],
      ["Raspberry Pi come lettore di notizie: abbastanza veloce?", "Le prove su un modello da 4 GB con una dozzina di feed.", 12, "Tecnologia"],
      ["Password e passkey: come organizzarsi in famiglia", "Un gestore condiviso e qualche regola semplice.", 26, "Sicurezza"],
    ],
  },
  "circuiti.xml": {
    title: "Rete & Circuiti",
    topic: "l'elettronica",
    items: [
      ["La stazione meteo fatta in casa che parla con il telefono", "Sensori economici, un microcontrollore e un grafico in tempo reale.", 3, "Tecnologia"],
      ["Saldare senza paura: i cinque errori più comuni", "Temperatura, stagno e un po' di pazienza.", 15, "Elettronica"],
    ],
  },
  "pedale.xml": {
    title: "Pedale Lento",
    topic: "il ciclismo",
    items: [
      ["Il giro delle colline in tre tappe: percorso e consigli", "Strade bianche, salite brevi e paesi da non perdere.", 5, "Sport"],
      ["Bici e treno: dove si viaggia meglio con la bicicletta al seguito", "Posti, prenotazioni e piccoli trucchi.", 18, "Viaggi"],
    ],
  },
};

const paragraphsEn = (lead, topic) =>
  [
    lead,
    `Anyone who has followed ${topic} for a few years knows it: real news arrives slowly, one confirmation at a time. This time too, the first data were read and read again before being announced.`,
    "The working group has published the full numbers, with the tables and the notes on the methods used. Anyone can redo the sums and check where the estimates are less certain.",
    "Open questions remain, and the coming months will tell how well the first conclusions hold. Meanwhile the calendar is already full: new measurements, a second independent group and a public meeting in the spring.",
    "«It isn't a finish line», said the project coordinator, «but a good place to start again with more tools and more people».",
  ]
    .map((p) => `<p>${p}</p>`)
    .join("");

const SOURCES_EN = {
  "orione.xml": {
    title: "Orion Chronicles",
    topic: "space",
    items: [
      ["The Aurora-7 probe sends the first close-up photo of Tethys, the icy moon", "Cracks hundreds of kilometres long and a surface younger than expected.", 0.6, "Space"],
      ["Why the next lunar missions all aim for the south pole", "Ice in permanently shadowed craters: water, oxygen and fuel.", 2.5, "Moon"],
      ["How to measure the distance of a faraway galaxy", "Parallax, Cepheids and redshift: the distance ladder explained well.", 6, "Astronomy"],
      ["A telescope on the far side of the Moon: the project is ready", "Far from the Earth's radio noise, it listens to the young universe.", 20, "Moon"],
    ],
  },
  "gazzettino.xml": {
    title: "The Stellar Gazette",
    topic: "astronomy",
    items: [
      ["Meteor shower tonight: the best times to watch it", "Clear skies almost everywhere, peak after midnight.", 1.2, "Astronomy"],
      ["New comet discovered by a group of amateur astronomers", "It will be visible to the naked eye in February, if it survives the Sun.", 9, "Astronomy"],
      ["A telescope on the far side of the Moon: the project is ready", "Antennas in a crater, far from the Earth's radio noise.", 4, "Moon"],
      ["The city planetarium reopens with a new dome", "8K projections and evenings for schools.", 30, "Events"],
    ],
  },
  "officina.xml": {
    title: "Byte Workshop",
    topic: "technology",
    items: [
      ["A home server on a 150-euro mini PC: a step-by-step guide", "Docker, automatic backups and less than 10 watts.", 1.5, "Technology"],
      ["Web apps on the phone: what they can really do", "Notifications, badges, offline reading and installation.", 4, "Technology"],
      ["A Raspberry Pi as a news reader: fast enough?", "Tests on a 4 GB model with a dozen feeds.", 12, "Technology"],
      ["Passwords and passkeys: how to organise them as a family", "A shared manager and a few simple rules.", 26, "Security"],
    ],
  },
  "circuiti.xml": {
    title: "Networks & Circuits",
    topic: "electronics",
    items: [
      ["The home-made weather station that talks to your phone", "Cheap sensors, a microcontroller and a live chart.", 3, "Technology"],
      ["Soldering without fear: the five most common mistakes", "Temperature, solder and a little patience.", 15, "Electronics"],
    ],
  },
  "pedale.xml": {
    title: "Slow Pedal",
    topic: "cycling",
    items: [
      ["The hills tour in three stages: route and tips", "Gravel roads, short climbs and villages not to miss.", 5, "Sports"],
      ["Bike and train: where travelling with your bicycle works best", "Spaces, bookings and little tricks.", 18, "Travel"],
    ],
  },
};

const SOURCES = LANG === "en" ? SOURCES_EN : SOURCES_IT;
const paragraphs = LANG === "en" ? paragraphsEn : paragraphsIt;

const slug = (s) => s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/\W+/g, "-").replace(/^-|-$/g, "");

function rss(file) {
  const src = SOURCES[file];
  const entries = src.items.map(([t, lead, hours, cat]) => {
    const id = slug(t);
    const date = new Date(now - hours * 3600e3).toUTCString();
    return `<item><title>${t}</title><link>${SITE}/${slug(src.title)}/${id}</link><guid>${id}</guid><pubDate>${date}</pubDate><category>${cat}</category><description>${lead}</description><content:encoded><![CDATA[${paragraphs(lead, src.topic)}]]></content:encoded></item>`;
  });
  return `<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><title>${src.title}</title><link>${SITE}/${slug(src.title)}/</link><language>${LANG}</language>${entries.join("")}</channel></rss>`;
}

// Un modello finto per l'Edizione come giornale (#92): racconta la notizia con le frasi degli articoli.
function fakeAi({ messages: [system, user] }) {
  if (system.content.includes("In breve")) {
    const groups = user.content.split(/^\[(?=\d+\] )/m).filter(Boolean);
    return { notizie: groups.map((g) => ({ n: parseInt(g), titolo: g.split("\n")[0].replace(/^\d+\] /, ""), testo: (g.split("\n- ")[1] || "").split(". ")[0].replace(/\.?$/, ".") })) };
  }
  const titolo = user.content.match(/^Titolo: (.*)$/m)[1];
  // Il testo arriva su una riga sola: un paragrafo ogni due frasi.
  const frasi = user.content.match(/^Testo: (.*)$/m)[1].split(/(?<=[.»]) (?=[A-Z«])/);
  const [lead, ...rest] = frasi.reduce((out, f, i) => (i % 2 ? out.with(-1, `${out.at(-1)} ${f}`) : [...out, f]), []);
  const long = system.content.includes("tre o quattro");
  const paragrafi = long ? [lead, ...rest.slice(0, 3)] : [lead, rest[titolo.length % Math.max(1, rest.length)]].filter(Boolean);
  const differenze = !user.content.includes("Articolo 2") ? "" : LANG === "en" ? "one source counts 40 antennas, the other 64." : "per una le antenne sono 40, per l'altra 64.";
  return { titolo, paragrafi, differenze };
}

const site = http.createServer((req, res) => {
  if (req.method === "POST" && req.url === "/v1/chat/completions") {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", () => {
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ model: "demo", choices: [{ message: { content: JSON.stringify(fakeAi(JSON.parse(raw))) }, finish_reason: "stop" }] }));
    });
    return;
  }
  const url = req.url.split("?")[0].slice(1);
  if (SOURCES[url]) {
    res.writeHead(200, { "Content-Type": "application/rss+xml; charset=utf-8" });
    return res.end(rss(url));
  }
  // Pagine degli articoli: il testo completo è già nel feed, qui basta una pagina semplice.
  if (req.method === "GET" && /^[\w-]+\/[\w-]+$/.test(url)) {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(`<html><body><article><p>${LANG === "en" ? "Test article." : "Articolo di prova."}</p></article></body></html>`);
  }
  res.writeHead(404);
  res.end();
});
site.listen(PORT + 1, "127.0.0.1");

const python = process.env.GF_PYTHON || (fs.existsSync(path.join(root, ".venv/bin/python")) ? path.join(root, ".venv/bin/python") : "python3");
const log = fs.openSync(path.join(WORK, "server.log"), "w");
const backend = spawn(python, ["-m", "app"], {
  cwd: path.join(root, "backend"),
  env: {
    ...process.env,
    DATA_DIR: path.join(WORK, "data"),
    PUBLIC_URL: `http://127.0.0.1:${PORT}`,
    PORT: String(PORT),
    HOST: "127.0.0.1",
    TZ: LANG === "en" ? "Europe/London" : "Europe/Rome",
    FRONTEND_DIR: path.join(root, "frontend", "dist"),
    // Il sito finto dei test è sulla stessa macchina: la rete locale va permessa qui (il default la vieta).
    BLOCK_PRIVATE_NETWORKS: "false",
  },
  stdio: ["ignore", log, log],
});

const stop = () => {
  backend.kill();
  site.close();
  process.exit(0);
};
process.on("SIGTERM", stop);
process.on("SIGINT", stop);
backend.on("exit", (code) => {
  console.error(`Il server si è fermato (codice ${code}). Log: ${path.join(WORK, "server.log")}`);
  process.exit(1);
});
