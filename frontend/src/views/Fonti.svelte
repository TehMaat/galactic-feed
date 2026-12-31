<script>
  import { slide } from "svelte/transition";
  import { flip } from "svelte/animate";
  import Icon from "../components/Icon.svelte";
  import { api } from "../lib/api.js";
  import { t, tn } from "../lib/i18n.svelte.js";
  import SourceIcon from "../components/SourceIcon.svelte";
  import { KIND_LABEL, countryName, flag, folderColor, intervalLabel, since, sourceColor } from "../lib/format.js";
  import { data, foldersById, goTab, loadAll, openPage, openSheet, switchTab, toast } from "../lib/store.svelte.js";

  let { active } = $props();
  let fileInput = $state();
  let importing = $state(false);

  // Filtro per nazione (#20), quando le fonti sono di più nazioni.
  let country = $state(null);
  const countries = $derived.by(() => {
    const n = {};
    for (const s of data.sources) if (s.country) n[s.country] = (n[s.country] || 0) + 1;
    return Object.entries(n).sort((a, b) => b[1] - a[1]);
  });
  // Solo le fonti che non funzionano (#123): si accende toccando l'avviso in alto.
  let onlyBroken = $state(false);
  const isBroken = (s) => s.status === "err";
  const shown = $derived(data.sources.filter((s) => (!country || s.country === country) && (!onlyBroken || isBroken(s))));

  const groups = $derived.by(() => {
    const out = data.folders.map((f) => ({ key: String(f.id), folder: f, sources: shown.filter((s) => s.folder_id === f.id) }));
    if (country || onlyBroken) for (let i = out.length - 1; i >= 0; i--) if (!out[i].sources.length) out.splice(i, 1);
    const loose = shown.filter((s) => s.folder_id === null || !foldersById()[s.folder_id]);
    if (loose.length) out.push({ key: "none", folder: null, sources: loose });
    return out;
  });
  const broken = $derived(data.sources.filter(isBroken).length);
  $effect(() => {
    if (!broken) onlyBroken = false;
  });

  // Cartelle aperte o chiuse (#124), ricordate su questo dispositivo.
  const CLOSED_KEY = "gf-closed-folders";
  let closed = $state(readClosed());
  function readClosed() {
    try {
      return new Set(JSON.parse(localStorage.getItem(CLOSED_KEY) || "[]"));
    } catch {
      return new Set();
    }
  }
  function toggleFolder(key) {
    const next = new Set(closed);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    closed = next;
    try {
      localStorage.setItem(CLOSED_KEY, JSON.stringify([...next]));
    } catch {}
  }
  // Con un filtro acceso (nazione o fonti guaste) le cartelle si mostrano aperte: si cerca qualcosa.
  const isOpen = (key) => country !== null || onlyBroken || !closed.has(key);
  const still = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Cambiando filtro (fonti guaste, nazione) le fonti che escono si stringono e le altre scorrono al
  // loro posto (#127). Solo dopo un tocco su un filtro: al caricamento della pagina niente movimento.
  let moving = $state(false);
  let movingTimer;
  function setFilterMoving(apply) {
    moving = !still;
    apply();
    clearTimeout(movingTimer);
    movingTimer = setTimeout(() => (moving = false), 500);
  }
  const rowMotion = $derived(moving ? 260 : 0);

  function subtitle(s) {
    if (s.status === "pending") return t("In attesa del primo controllo");
    if (s.error) return `${s.error.replace(/\.$/, "")} · ${since(s.error_since)}`;
    return `${s.country ? flag(s.country) + " " : ""}${KIND_LABEL[s.kind]} · ${t("ogni {interval}", { interval: intervalLabel(s.interval_min) })}`;
  }

  function dot(s) {
    return s.status === "err" ? "err" : s.status === "warn" || s.status === "pending" ? "warn" : "";
  }

  async function importOpml(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    importing = true;
    const form = new FormData();
    form.append("file", file);
    try {
      const r = await api("/opml/import", { method: "POST", form });
      const parts = [tn(r.added, "1 fonte aggiunta", "{n} fonti aggiunte")];
      if (r.existing) parts.push(t("{n} già presenti", { n: r.existing }));
      if (r.invalid) parts.push(t("{n} non valide", { n: r.invalid }));
      toast(parts.join(" · ") + (r.added ? t(". Gli articoli arrivano tra poco.") : ""));
      await loadAll();
    } catch (err) {
      toast(err.message);
    } finally {
      importing = false;
    }
  }

  function key(e, fn) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      fn();
    }
  }
</script>

<section class="view fonti-view" class:is-entering={active} hidden={!active} aria-label={t("Fonti")}>
  <!-- Su telefono e tablet Fonti si apre dalle Impostazioni: si torna lì. -->
  <button type="button" class="back-btn compact-only fonti-back" title={t("Torna al Profilo")} onclick={() => goTab("profilo")}><Icon name="back" /><span>{t("Indietro")}</span></button>
  <header class="large-title">
    <div>
      <h2>{t("Fonti")}</h2>
      <p class="subtitle">
        {tn(data.sources.length, "1 fonte", "{n} fonti")}{data.folders.length ? " " + t("in {folders}", { folders: tn(data.folders.length, "1 cartella", "{n} cartelle") }) : ""} · {t("solo tue")}
      </p>
    </div>
    <button type="button" class="pill-btn" onclick={() => openSheet("add")}><Icon name="plus" />{t("Aggiungi")}</button>
  </header>

  {#if broken}
    <button type="button" class="banner fonti-banner" aria-pressed={onlyBroken} onclick={() => setFilterMoving(() => (onlyBroken = !onlyBroken))}>
      <Icon name="alert" />
      <span>
        <b>{tn(broken, "1 fonte non funziona.", "{n} fonti non funzionano.")}</b>
        {onlyBroken ? t("Vedi solo queste: tocca qui per vedere tutte le fonti.") : t("Tocca qui per vedere solo quelle, poi tocca la fonte per il motivo e cosa puoi fare.")}
      </span>
    </button>
  {/if}

  {#if countries.length > 1}
    <div class="chips fonti-countries" role="toolbar" aria-label={t("Nazioni delle fonti")}>
      <button type="button" class="chip" aria-pressed={country === null} onclick={() => setFilterMoving(() => (country = null))}>{t("Tutte")}<span class="n">{data.sources.length}</span></button>
      {#each countries as [code, n] (code)}
        <button type="button" class="chip" aria-pressed={country === code} onclick={() => setFilterMoving(() => (country = country === code ? null : code))}><span class="chip-flag">{flag(code)}</span>{countryName(code)}<span class="n">{n}</span></button>
      {/each}
    </div>
  {/if}

  {#if data.loaded && data.sources.length === 0}
    <div class="empty">
      <Icon name="rss" />
      <h3>{t("Ancora nessuna fonte")}</h3>
      <p>{t("Incolla l'indirizzo di un sito o di un canale YouTube, oppure importa le fonti da un altro lettore.")}</p>
      {#if data.interests.ai?.sources}
        <button type="button" class="btn-secondary" onclick={() => openSheet("add", { ai: true })}><Icon name="spark" />{t("Da dove cominciare? Chiedi all'AI")}</button>
      {/if}
    </div>
  {/if}

  {#each groups as g (g.key)}
    {@const open = isOpen(g.key)}
    <div class="folder-group" transition:slide={{ duration: rowMotion }} animate:flip={{ duration: rowMotion }}>
    <div class="group-label folder-head">
      <button type="button" class="group-toggle" aria-expanded={open} onclick={() => toggleFolder(g.key)}
        aria-label={open ? t("Chiudi la cartella {name}", { name: g.folder?.name ?? t("Senza cartella") }) : t("Apri la cartella {name}", { name: g.folder?.name ?? t("Senza cartella") })}>
        <Icon name="chevron" />
        {#if g.folder}<span class="dot" style="--topic-c:var(--c-{g.folder.color})"></span>{/if}
        <span class="group-name">{g.folder ? g.folder.name : t("Senza cartella")}</span>
      </button>
      {#if g.folder}
        <button type="button" class="group-edit icon-only" onclick={() => openSheet("folder", g.folder)} aria-label={t("Modifica la cartella {name}", { name: g.folder.name })} title={t("Modifica")}><Icon name="edit" /></button>
      {/if}
      <!-- Solo il numero delle fonti, così il nome della cartella ha spazio. -->
      <span class="group-count" title={tn(g.sources.length, "1 fonte", "{n} fonti")} aria-label={tn(g.sources.length, "1 fonte", "{n} fonti")}>{g.sources.length}</span>
    </div>
    {#if open}
      <div class="folder-body" transition:slide={{ duration: still ? 0 : 200 }}>
        {#if g.sources.length}
          <div class="list">
            {#each g.sources as s (s.id)}
              <div class="src-row" class:is-broken={isBroken(s)} transition:slide={{ duration: rowMotion }} animate:flip={{ duration: rowMotion }} role="button" tabindex="0" aria-label={isBroken(s) ? t("Fonte {name}, non funziona", { name: s.title }) : t("Fonte {name}", { name: s.title })} onclick={() => openSheet("source", s)} onkeydown={(e) => key(e, () => openSheet("source", s))}>
                <SourceIcon source={s} color={sourceColor(s, foldersById())} cls="src-av" />
                <span class="src-text">
                  <span class="src-name">{s.title}</span>
                  <span class="src-sub"><span class="status-dot {dot(s)}"></span>{subtitle(s)}</span>
                  {#if s.tags?.length}
                    <span class="src-tags">{#each s.tags as tag (tag.id)}<span class="src-tag" style="--topic-c:{folderColor(tag.color)}">{tag.name}</span>{/each}</span>
                  {/if}
                </span>
                {#if isBroken(s)}<span class="src-alert" title={t("Non funziona")}><Icon name="alert" /></span>{:else}<span class="unread">{s.unread}</span>{/if}
              </div>
            {/each}
          </div>
        {:else}
          <p class="hint indent">{t("Cartella vuota: scegli questa cartella quando aggiungi una fonte.")}</p>
        {/if}
      </div>
    {/if}
    </div>
  {/each}

  <div class="list mt">
    <button type="button" class="link-row" onclick={() => fileInput.click()} disabled={importing}>
      <Icon name="upload" />{importing ? t("Importo le fonti…") : t("Importa da un altro lettore (OPML)")}
    </button>
    {#if data.sources.length}
      <a class="link-row" href="/api/opml/export" download><Icon name="download" />{t("Esporta le fonti (OPML)")}</a>
    {/if}
    <button type="button" class="link-row" onclick={() => openSheet("folder", null)}><Icon name="folder" />{t("Nuova cartella")}</button>
    <button type="button" class="link-row" onclick={() => openSheet("tags")}><span class="link-hash">#</span>{t("Tag delle fonti")}{#if data.tags.length}<span class="val">{data.tags.length}</span>{/if}</button>
  </div>
  <input bind:this={fileInput} type="file" accept=".opml,.xml,text/xml,text/x-opml,application/xml" hidden onchange={importOpml} />
</section>
