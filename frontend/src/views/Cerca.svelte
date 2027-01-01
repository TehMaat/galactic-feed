<script>
  // Cerca (#64): negli articoli e nei nomi delle fonti, con «X notizie · X da leggere» (#66).
  import Card from "../components/Card.svelte";
  import { t } from "../lib/i18n.svelte.js";
  import Icon from "../components/Icon.svelte";
  import SourceIcon from "../components/SourceIcon.svelte";
  import { tallyText } from "../lib/filters.js";
  import { isWide } from "../lib/scroll.js";
  import { sourceColor } from "../lib/format.js";
  import { addOutlet, changeFilter, data, foldersById, loadSearch, search, switchTab, toast } from "../lib/store.svelte.js";

  let { active } = $props();
  let input = $state();
  let sentinel = $state();
  let timer;

  // Aprendo Cerca il cursore va nel campo (non sul telefono, dove aprirebbe subito la tastiera).
  $effect(() => {
    if (active && input && isWide()) input.focus({ preventScroll: true });
  });

  function onInput(e) {
    search.q = e.target.value;
    clearTimeout(timer);
    timer = setTimeout(() => loadSearch(true), 250);
  }
  function quick(q) {
    search.q = q;
    loadSearch(true);
  }
  let adding = $state(null);
  async function add(o) {
    adding = o;
    try {
      await addOutlet(o);
    } catch (err) {
      toast(err.message);
    } finally {
      adding = null;
    }
  }
  // Una lista sola: non si dice se la testata è già su questo server o nel catalogo (#93).
  const outletSub = (o) => o.domain;

  // «Fonti da aggiungere» (#133): chiusa mostra 3 fonti e mezza la 4ª, sfumata; toccandola si apre.
  const SHOWN = 3;
  let outletsOpen = $state(false);
  let outletsList = $state();
  let closedHeight = $state(0);
  let openHeight = $state(0);
  const clipped = $derived(search.outlets.length > SHOWN);
  $effect(() => {
    search.q;
    outletsOpen = false;
  });
  $effect(() => {
    search.outlets;
    if (!outletsList) return;
    const rows = outletsList.querySelectorAll(".outlet-row");
    if (rows.length > SHOWN) closedHeight = rows[SHOWN].offsetTop + rows[SHOWN].offsetHeight / 2;
    openHeight = outletsList.scrollHeight;
  });
  function openOutlets() {
    openHeight = outletsList?.scrollHeight || openHeight;
    outletsOpen = true;
  }

  function showSourceNews(s) {
    changeFilter({ scope: "tutte", unread: false, inc: [`s:${s.id}`], exc: [] });
    switchTab("oggi");
  }

  $effect(() => {
    if (!sentinel) return;
    const io = new IntersectionObserver((e) => {
      if (e.some((x) => x.isIntersecting) && search.items.length && !search.done) loadSearch();
    }, { rootMargin: "600px" });
    io.observe(sentinel);
    return () => io.disconnect();
  });

  const matchingSources = $derived(
    search.q.trim().length > 1 ? data.sources.filter((s) => s.title.toLowerCase().includes(search.q.trim().toLowerCase())).slice(0, 6) : [],
  );
  // Un tag e un gruppo possono avere lo stesso nome: due chiavi uguali nell'elenco bloccano tutta l'app (#169).
  const suggestions = $derived([
    ...new Set([...data.tags.slice(0, 4).map((t) => t.name), ...(data.interests.groups || []).filter((g) => g.mode === "interest").slice(0, 3).map((g) => g.name)]),
  ]);
</script>

<section class="view cerca-view" class:is-entering={active} hidden={!active} aria-label={t("Cerca")}>
  <div class="sec-head"><div><p class="eyebrow">{t("Cerca")}</p><h1 class="sec-title">{t("Notizie e fonti")}</h1></div></div>
  <label class="search-field glass">
    <Icon name="search" />
    <input bind:this={input} type="search" placeholder={t("Cerca negli articoli e nelle fonti")} autocomplete="off" aria-label={t("Cerca negli articoli e nelle fonti")} value={search.q} oninput={onInput} />
    {#if search.q}<button type="button" class="clear-btn" aria-label={t("Cancella")} onclick={() => quick("")}><Icon name="close" /></button>{/if}
  </label>

  {#if !search.q.trim()}
    {#if suggestions.length}
      <p class="lbl">{t("Prova con")}</p>
      <div class="opt-chips">
        {#each suggestions as s (s)}<button type="button" class="chip glass" onclick={() => quick(s)}>{s}</button>{/each}
      </div>
    {/if}
  {:else}
    {#if matchingSources.length}
      <p class="lbl">{t("Fonti")}</p>
      <div class="opt-chips">
        {#each matchingSources as s (s.id)}
          <button type="button" class="chip glass" onclick={() => showSourceNews(s)}><SourceIcon source={s} color={sourceColor(s, foldersById())} />{s.title}</button>
        {/each}
      </div>
    {/if}
    {#if search.outlets.length}
      <p class="lbl">{t("Fonti da aggiungere")}</p>
      <div class="outlets-wrap" class:is-clipped={clipped && !outletsOpen}
        style={clipped && closedHeight ? `--outlets-h:${outletsOpen ? openHeight : closedHeight}px` : undefined}>
      <div bind:this={outletsList} class="set-group glass-group outlets" role="list" aria-label={t("Fonti da aggiungere")}>
        {#each search.outlets as o, i (o.feed || o.site)}
          <div class="set-row outlet-row" role="listitem" inert={clipped && !outletsOpen && i >= SHOWN}>
            <SourceIcon source={{ title: o.name, icon: o.icon }} color="var(--accent)" />
            <span class="outlet-t"><b>{o.name}</b><small>{outletSub(o)}</small></span>
            <button type="button" class="icon-btn outlet-add" aria-label={t("Aggiungi {name}", { name: o.name })} title={t("Aggiungi")} disabled={adding === o} onclick={() => add(o)}><Icon name="plus" /></button>
          </div>
        {/each}
      </div>
        {#if clipped && !outletsOpen}
          <button type="button" class="outlets-more" onclick={openOutlets} aria-label={t("Mostra tutte le {n} fonti da aggiungere", { n: search.outlets.length })}></button>
        {/if}
      </div>
      {#if clipped && outletsOpen}
        <button type="button" class="link-row outlets-less" onclick={() => (outletsOpen = false)}><Icon name="chev-down" />{t("Mostra meno")}</button>
      {/if}
    {/if}
    <p class="sec-sub" aria-live="polite">{search.tally ? tallyText(search.tally) : ""}</p>
    <div class="stack">
      {#each search.items as article (article.id)}<Card {article} />{/each}
    </div>
    {#if search.error}
      <div class="empty"><Icon name="alert" /><h3>{t("Non riesco a cercare")}</h3><p>{search.error}</p></div>
    {:else if !search.loading && !search.items.length}
      <div class="empty"><Icon name="search" /><h3>{t("Nessun risultato")}</h3><p>{t("Prova un'altra parola, o l'inizio di una parola: «galass» trova anche «galassie».")}</p></div>
    {/if}
    <div bind:this={sentinel} class="sentinel" aria-hidden="true"></div>
    {#if search.loading}<p class="loading">{t("Cerco…")}</p>{/if}
  {/if}
</section>
