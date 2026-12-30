<script>
  // L'app vera e propria: viste, barra di navigazione, lettore, schede e avvisi.
  // Il layout cambia con la larghezza (media query in app.css): su telefono e tablet una barra
  // in alto con il nome dell'app e le Impostazioni e la Dock in basso con le sezioni; sul
  // computer un'unica barra in alto (nome, sezioni, Impostazioni e Amministrazione a destra)
  // sopra lista e lettore affiancati.
  // Impostazioni e Amministrazione sono pagine (/impostazioni, /amministrazione), non finestre.
  // Toccando il nome dell'app si torna a Oggi.
  // Su telefono e tablet scorre il documento, così nel browser anche la barra degli indirizzi si
  // riduce (#38); le barre dell'app escono dallo schermo scorrendo giù e rientrano tornando su (#36).
  import { tick, untrack } from "svelte";
  import { glide } from "./lib/glide.js";
  import Confirm from "./components/Confirm.svelte";
  import Icon from "./components/Icon.svelte";
  import Reader from "./components/Reader.svelte";
  import Avatar from "./components/Avatar.svelte";
  import AddSource from "./sheets/AddSource.svelte";
  import EditionSheet from "./sheets/EditionSheet.svelte";
  import FilterSheet from "./sheets/FilterSheet.svelte";
  import KeysSheet from "./sheets/KeysSheet.svelte";
  import ProfileSheet from "./sheets/ProfileSheet.svelte";
  import Admin from "./views/Admin.svelte";
  import FolderSheet from "./sheets/FolderSheet.svelte";
  import Settings from "./views/Settings.svelte";
  import Giorno from "./views/Giorno.svelte";
  import CalendarSheet from "./sheets/CalendarSheet.svelte";
  import SourceSheet from "./sheets/SourceSheet.svelte";
  import TagsSheet from "./sheets/TagsSheet.svelte";
  import { barsAfterScroll } from "./lib/bars.js";
  import { applyUpdate, pwa } from "./lib/pwa.svelte.js";
  import { COMPACT_QUERY } from "./lib/scroll.js";
  import { shortcutFor } from "./lib/keys.js";
  import { closeReader, closeReaderWithMotion, closeSheet, confirmation, data, goHome, goPage, goTab, openPage, openSheet, refreshAll, session, stepArticle, switchTab, today, ui } from "./lib/store.svelte.js";
  import Cerca from "./views/Cerca.svelte";
  import Fonti from "./views/Fonti.svelte";
  import Interessi from "./views/Interessi.svelte";
  import Oggi from "./views/Oggi.svelte";
  import Profilo from "./views/Profilo.svelte";
  import Salvati from "./views/Salvati.svelte";
  import { locale, t, tk } from "./lib/i18n.svelte.js";

  // Telefono e tablet (#64): Dock a pillola con Oggi, Notiziario (solo se ci sono Edizioni: scorre
  // fino alla sezione), Cerca e Profilo; Fonti, Interessi, Salvati e Impostazioni si aprono dal
  // Profilo. Computer (#65): barra in alto con le sezioni a sinistra, Cerca, Impostazioni,
  // Amministrazione e l'avatar (Profilo) a destra.
  const WIDE_TABS = [
    ["oggi", "edition", tk("Oggi")],
    ["fonti", "rss", tk("Fonti")],
    ["interessi", "spark", tk("Interessi")],
    ["salvati", "bookmark", tk("Salvati")],
  ];
  const hasEditions = $derived(today.editions.length > 0);
  const dock = $derived([
    ["oggi", hasEditions ? "edition" : "notiziario", tk("Oggi")],
    ...(hasEditions ? [["notiziario", "notiziario", tk("Notiziario")]] : []),
    ["cerca", "search", tk("Cerca")],
    ["profilo", "user", tk("Profilo")],
  ]);
  const PROFILE_TABS = new Set(["profilo", "impostazioni", "amministrazione", "fonti", "interessi", "salvati"]);
  function dockCurrent(key) {
    if (key === "oggi") return ui.tab === "oggi" && !(hasEditions && ui.atNews);
    if (key === "notiziario") return ui.tab === "oggi" && ui.atNews;
    if (key === "profilo") return PROFILE_TABS.has(ui.tab);
    return ui.tab === key;
  }
  function dockTap(key) {
    if (key === "notiziario") {
      if (ui.tab !== "oggi") switchTab("oggi");
      ui.newsTick += 1;
    } else if (key === "oggi" && ui.tab === "oggi") goHome();
    else goTab(key);
  }
  const todayLabel = $derived(new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "short" }).format(new Date()).replace(/^./, (c) => c.toUpperCase()));
  const ts = $derived(session.user?.prefs?.text_size ?? 1);
  let scrimVisible = $state(false);
  let barsHidden = $state(false);
  let barsRef = 0; // posizione di riferimento per le barre
  // Su telefono e tablet scorre il documento (#38); sul computer ogni sezione ha il suo scroll.
  const compact = window.matchMedia(COMPACT_QUERY);
  let docMode = $state(compact.matches);
  $effect(() => {
    const sync = () => (docMode = compact.matches);
    compact.addEventListener("change", sync);
    return () => compact.removeEventListener("change", sync);
  });
  // Le posizioni le gestisce l'app (per sezione), non il browser tornando indietro nella cronologia.
  history.scrollRestoration = "manual";

  // Un solo documento che scorre per tutte le sezioni: ognuna ricorda dove eri arrivato.
  // Impostazioni e Amministrazione ripartono sempre dalla cima, come le loro sottopagine.
  const KEEP = new Set(["oggi", "fonti", "interessi", "salvati", "cerca", "profilo"]);
  const positions = {};
  let shownTab = ui.tab;
  let seenHome = ui.homeTick;
  $effect.pre(() => {
    // Prima che il DOM cambi: window.scrollY è ancora quella della sezione che si lascia.
    const tab = ui.tab;
    const home = ui.homeTick;
    untrack(() => {
      const from = shownTab;
      const homed = home !== seenHome;
      shownTab = tab;
      seenHome = home;
      if (tab === from || !docMode) return;
      positions[from] = window.scrollY;
      if (homed) positions.oggi = 0; // il logo riporta Oggi in cima
      const y = KEEP.has(tab) ? (positions[tab] ?? 0) : 0;
      tick().then(() => {
        barsRef = y;
        window.scrollTo(0, y);
      });
    });
  });

  // Con il lettore, una scheda o una conferma aperti la lista sotto non scorre; alla chiusura
  // torna dov'era, anche se il browser l'ha spostata (per esempio per mostrare un campo).
  $effect(() => {
    if (!docMode || !(ui.reader || ui.edition || ui.sheet || confirmation.open)) return;
    const root = document.documentElement;
    const y = window.scrollY;
    root.classList.add("gf-lock");
    return () => {
      root.classList.remove("gf-lock");
      if (Math.abs(window.scrollY - y) > 1) window.scrollTo(0, y);
      barsRef = window.scrollY;
    };
  });

  // Cambiando sezione o pagina, aprendo o chiudendo il lettore o una scheda, toccando il logo:
  // le barre tornano visibili.
  $effect(() => {
    ui.tab;
    ui.reader;
    ui.edition;
    ui.sheet;
    ui.homeTick;
    ui.pageTick;
    barsHidden = false;
  });

  // Barre a scomparsa (#36), su telefono e tablet: sul computer la barra in alto resta ferma.
  function onWindowScroll() {
    if (!docMode || document.documentElement.classList.contains("gf-lock")) return;
    // Con il focus da tastiera su una barra il browser fa scorrere la pagina per mostrarla: quello
    // scorrimento non deve nasconderla di nuovo. (Un tocco lascia il focus sul pulsante, ma non
    // «visibile»: lì le barre continuano a nascondersi.)
    const focused = document.activeElement;
    if (focused?.closest?.(".appbar, .tabbar, .dock") && focused.matches(":focus-visible")) {
      barsRef = window.scrollY;
      barsHidden = false;
      return;
    }
    const max = document.documentElement.scrollHeight - window.innerHeight;
    const next = barsAfterScroll(barsRef, window.scrollY, max);
    barsRef = next.ref;
    if (next.hidden !== null) barsHidden = next.hidden;
  }

  // Un elemento con il focus non deve restare fuori schermo (tastiera, campo di ricerca).
  function showBars() {
    barsHidden = false;
  }
  function onViewFocus(e) {
    if (e.target instanceof HTMLElement && e.target.matches("input, textarea, select")) barsHidden = false;
  }

  $effect(() => {
    if (ui.sheet) scrimVisible = true;
    else {
      const t = setTimeout(() => (scrimVisible = false), 260);
      return () => clearTimeout(t);
    }
  });

  // Il logo è un link a «/»: con un clic normale si resta nell'app; con Ctrl/⌘ si apre una scheda nuova.
  function home(e) {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    goHome();
  }

  // L'Amministrazione è solo per gli amministratori (anche aprendo /amministrazione a mano).
  $effect(() => {
    if (ui.tab === "amministrazione" && session.user && !session.user.is_admin) switchTab("impostazioni");
  });

  function onKey(e) {
    if (e.key === "Escape") {
      if (ui.sheet) closeSheet();
      else if (ui.reader || ui.edition) closeReaderWithMotion();
      return;
    }
    // Scorciatoie da tastiera (#94). Con una finestra aperta valgono solo Esc e «?» per chiudere l'elenco.
    const key = shortcutFor(e);
    if (!key || confirmation.open) return;
    if (ui.sheet) {
      if (key === "?" && ui.sheet === "keys") {
        e.preventDefault();
        closeSheet();
      }
      return;
    }
    if (key === "j" || key === "k") {
      e.preventDefault();
      stepArticle(key === "j" ? 1 : -1).then((moved) => {
        if (moved) tick().then(() => document.querySelector(".card.is-current")?.scrollIntoView({ block: "nearest", behavior: "smooth" }));
      });
    } else if (key === "r") {
      e.preventDefault();
      refreshAll();
    } else if (key === "/") {
      e.preventDefault();
      switchTab("cerca");
      tick().then(() => document.querySelector(".cerca-view input")?.focus({ preventScroll: true }));
    } else if (key === "?") {
      e.preventDefault();
      openSheet("keys");
    }
    // «s», «m» e «o» riguardano l'articolo aperto: li gestisce il lettore.
  }
</script>

<svelte:window onkeydown={onKey} onscroll={onWindowScroll} />

<div class="app" data-tab={ui.tab} data-open={ui.reader || ui.edition ? "yes" : undefined} data-reader={session.user?.prefs?.reader_layout === "pagina" ? "pagina" : "colonne"} data-bars={barsHidden ? "hidden" : undefined} style="--ts:{ts}">
  <main class="views" onfocusin={onViewFocus}>
    <Oggi active={ui.tab === "oggi"} />
    <Cerca active={ui.tab === "cerca"} />
    <Profilo active={ui.tab === "profilo"} />
    <Fonti active={ui.tab === "fonti"} />
    <Interessi active={ui.tab === "interessi"} />
    <Salvati active={ui.tab === "salvati"} />
    <Settings active={ui.tab === "impostazioni"} />
    <Giorno active={ui.tab === "giorno"} />
    {#if session.user?.is_admin}<Admin active={ui.tab === "amministrazione"} />{/if}
  </main>

  <header class="appbar" onfocusin={showBars}>
    <a class="wordmark glass" href="/" aria-label={t("galactic feed: vai a Oggi")} title={t("Vai a Oggi")} onclick={home}><span class="wordmark-ico"><Icon name="orbit" /></span><span>galactic feed</span></a>
    <!-- La data apre il calendario delle notizie salvate (#129). -->
    <button type="button" class="date-pill glass" aria-label={t("{date}: apri il calendario", { date: todayLabel })} onclick={() => openSheet("calendar")}>{todayLabel}</button>
  </header>

  <nav class="dock glass" use:glide aria-label={t("Sezioni")} onfocusin={showBars}>
    {#each dock as [key, icon, label] (key)}
      <button type="button" aria-label={t(label)} title={t(label)} aria-current={dockCurrent(key) ? "page" : undefined} onclick={() => dockTap(key)}><Icon name={icon} /></button>
    {/each}
  </nav>

  <nav class="tabbar" use:glide={".nav-me, .nav-search"} aria-label={t("Sezioni")} onfocusin={showBars}>
    <a class="nav-brand wordmark" href="/" aria-label={t("galactic feed: vai a Oggi")} title={t("Vai a Oggi")} onclick={home}><span class="wordmark-ico"><Icon name="orbit" /></span><span>galactic feed</span></a>
    {#each WIDE_TABS as [key, icon, label]}
      <button type="button" aria-current={ui.tab === key ? "page" : undefined} onclick={() => goTab(key)}>
        <Icon name={icon} /><span>{t(label)}</span>
        {#if key === "salvati" && data.counts.salvati}<b class="tab-badge">{data.counts.salvati}</b>{/if}
      </button>
    {/each}
    <button type="button" class="nav-search glass" aria-current={ui.tab === "cerca" ? "page" : undefined} onclick={() => goTab("cerca")}>
      <Icon name="search" /><span>{t("Cerca notizie e fonti")}</span>
    </button>
    <button type="button" class="nav-date" aria-label={t("{date}: apri il calendario", { date: todayLabel })} onclick={() => openSheet("calendar")}>
      <Icon name="calendar" /><span>{todayLabel}</span>
    </button>
    <button type="button" class="nav-settings" aria-label={t("Impostazioni")} title={t("Impostazioni")} aria-current={ui.tab === "impostazioni" ? "page" : undefined} onclick={() => goPage("impostazioni")}>
      <Icon name="sliders" /><span>{t("Impostazioni")}</span>
    </button>
    {#if session.user?.is_admin}
      <button type="button" class="nav-admin" aria-label={t("Amministrazione")} title={t("Amministrazione")} aria-current={ui.tab === "amministrazione" ? "page" : undefined} onclick={() => goPage("amministrazione")}>
        <Icon name="shield" /><span>{t("Amministrazione")}</span>
      </button>
    {/if}
    <button type="button" class="nav-me" aria-label={t("Il tuo profilo")} title={t("Il tuo profilo")} aria-current={ui.tab === "profilo" ? "page" : undefined} onclick={() => goTab("profilo")}><Avatar user={session.user} size="sm" /></button>
  </nav>

  <Reader />

  <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
  <div class="scrim" class:is-on={!!ui.sheet} hidden={!scrimVisible} onclick={closeSheet}></div>
  <AddSource />
  <SourceSheet />
  <TagsSheet />
  <EditionSheet />
  <CalendarSheet />
  <FolderSheet />
  <FilterSheet />
  <KeysSheet />
  <ProfileSheet />
  <Confirm />

  <!-- Versione nuova dell'app pronta (#41): si attiva con un tocco, oppure da sola alla prossima apertura. -->
  {#if pwa.ready && !pwa.dismissed}
    <div class="update-bar" role="status">
      <span>{t("È disponibile una nuova versione")}</span>
      <button type="button" class="update-go" onclick={applyUpdate}>{t("Aggiorna")}</button>
      <button type="button" class="icon-btn" aria-label={t("Più tardi")} title={t("Più tardi")} onclick={() => (pwa.dismissed = true)}><Icon name="close" /></button>
    </div>
  {/if}

  <div class="toast" class:is-on={ui.toastOn} class:above-update={pwa.ready && !pwa.dismissed} role="status" aria-live="polite">{ui.toast}</div>
</div>
