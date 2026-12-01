<script>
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
  const shown = $derived(country ? data.sources.filter((s) => s.country === country) : data.sources);

  const groups = $derived.by(() => {
    const out = data.folders.map((f) => ({ folder: f, sources: shown.filter((s) => s.folder_id === f.id) }));
    if (country) for (let i = out.length - 1; i >= 0; i--) if (!out[i].sources.length) out.splice(i, 1);
    const loose = shown.filter((s) => s.folder_id === null || !foldersById()[s.folder_id]);
    if (loose.length) out.push({ folder: null, sources: loose });
    return out;
  });
  const broken = $derived(data.sources.filter((s) => s.status === "err").length);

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

<section class="view" class:is-entering={active} hidden={!active} aria-label={t("Fonti")}>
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
    <div class="banner" role="status">
      <Icon name="alert" />
      <p><b>{tn(broken, "1 fonte non funziona.", "{n} fonti non funzionano.")}</b> {t("Tocca la fonte per vedere il motivo e cosa puoi fare.")}</p>
    </div>
  {/if}

  {#if countries.length > 1}
    <div class="chips" role="toolbar" aria-label={t("Nazioni delle fonti")}>
      <button type="button" class="chip" aria-pressed={country === null} onclick={() => (country = null)}>{t("Tutte")}<span class="n">{data.sources.length}</span></button>
      {#each countries as [code, n] (code)}
        <button type="button" class="chip" aria-pressed={country === code} onclick={() => (country = country === code ? null : code)}>{flag(code)} {countryName(code)}<span class="n">{n}</span></button>
      {/each}
    </div>
  {/if}

  {#if data.loaded && data.sources.length === 0}
    <div class="empty">
      <Icon name="rss" />
      <h3>{t("Ancora nessuna fonte")}</h3>
      <p>{t("Incolla l'indirizzo di un sito o di un canale YouTube, oppure importa le fonti da un altro lettore.")}</p>
    </div>
  {/if}

  {#each groups as g (g.folder?.id ?? "none")}
    <div class="group-label">
      {#if g.folder}
        <button type="button" class="group-edit" onclick={() => openSheet("folder", g.folder)} aria-label={t("Modifica la cartella {name}", { name: g.folder.name })}>
          <span class="dot" style="--topic-c:var(--c-{g.folder.color})"></span><span class="group-name">{g.folder.name}</span><Icon name="edit" />
        </button>
      {:else}
        <span>{t("Senza cartella")}</span>
      {/if}
      <span>{g.sources.reduce((n, s) => n + s.unread, 0)} non letti</span>
    </div>
    {#if g.sources.length}
      <div class="list">
        {#each g.sources as s (s.id)}
          <div class="src-row" role="button" tabindex="0" aria-label={t("Fonte {name}", { name: s.title })} onclick={() => openSheet("source", s)} onkeydown={(e) => key(e, () => openSheet("source", s))}>
            <SourceIcon source={s} color={sourceColor(s, foldersById())} cls="src-av" />
            <span class="src-text">
              <span class="src-name">{s.title}</span>
              <span class="src-sub"><span class="status-dot {dot(s)}"></span>{subtitle(s)}</span>
              {#if s.tags?.length}
                <span class="src-tags">{#each s.tags as tag (tag.id)}<span class="src-tag" style="--topic-c:{folderColor(tag.color)}">{tag.name}</span>{/each}</span>
              {/if}
            </span>
            <span class="unread">{s.unread}</span>
          </div>
        {/each}
      </div>
    {:else}
      <p class="hint indent">{t("Cartella vuota: scegli questa cartella quando aggiungi una fonte.")}</p>
    {/if}
  {/each}

  <div class="list mt">
    <button type="button" class="link-row" onclick={() => fileInput.click()} disabled={importing}>
      <Icon name="upload" />{importing ? t("Importo le fonti…") : t("Importa da un altro lettore (OPML)")}
    </button>
    {#if data.sources.length}
      <a class="link-row" href="/api/opml/export" download><Icon name="download" />{t("Esporta le fonti (OPML)")}</a>
    {/if}
    <button type="button" class="link-row" onclick={() => openSheet("folder", null)}><Icon name="folder" />{t("Nuova cartella")}</button>
    <button type="button" class="link-row" onclick={() => openSheet("tags")}><span class="link-hash">#</span>Tag delle fonti{#if data.tags.length}<span class="val">{data.tags.length}</span>{/if}</button>
  </div>
  <input bind:this={fileInput} type="file" accept=".opml,.xml,text/xml,text/x-opml,application/xml" hidden onchange={importOpml} />
</section>
