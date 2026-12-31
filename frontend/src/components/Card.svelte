<script>
  // Notizia nel Notiziario, nei Salvati e in Cerca (#70): sopra la foto a tutta larghezza con il
  // titolo sovrapposto e la fonte in alto a destra, sotto l'estratto e «salva». Niente tempo di
  // lettura, etichette o ora: l'ora di pubblicazione è nell'articolo aperto.
  import { cover } from "../lib/art.js";
  import { sourceColor } from "../lib/format.js";
  import { t } from "../lib/i18n.svelte.js";
  import { foldersById, openArticle, session, setSaved, ui } from "../lib/store.svelte.js";
  import { storyIn, storySources } from "../lib/stories.js";
  import Icon from "./Icon.svelte";
  import SourceIcon from "./SourceIcon.svelte";

  let { article } = $props();
  let failed = $state(false);
  const folderColor = $derived(foldersById()[article.source.folder_id]?.color || "indaco");
  const src = $derived(article.image && !failed ? article.image : cover(article.id, article.video ? "video" : folderColor, 640, 360));

  // Stessa notizia da più fonti (#71): al posto di icona e nome, le icone di tutte, senza nomi.
  const MAX_ICONS = 5;
  const sources = $derived(session.user?.prefs?.card_sources === false ? [] : storySources(article));
  const many = $derived(sources.length > 1);
  const shown = $derived(sources.length > MAX_ICONS ? sources.slice(0, MAX_ICONS - 1) : sources);
  const names = $derived(sources.map((s) => s.title).join(", "));
  const label = $derived([article.read ? article.title : t("{title}, da leggere", { title: article.title }), many ? t("su {n} fonti", { n: sources.length }) : ""].filter(Boolean).join(", "));

  function open() {
    openArticle(article.id);
  }
  function key(e) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      open();
    }
  }
  function toggleSave(e) {
    e.stopPropagation();
    setSaved(article, !article.saved);
  }
</script>

<div
  class="card glass tap"
  class:is-read={article.read}
  class:is-current={ui.reader !== null && !!storyIn([article], ui.reader)}
  role="button"
  tabindex="0"
  onclick={open}
  onkeydown={key}
  aria-label={label}
>
  <div class="card-media">
    <img class="card-img" {src} alt="" decoding="async" loading="lazy" onerror={() => (failed = true)} />
    {#if !article.read}<span class="unread-dot" title={t("Da leggere")}></span>{/if}
    {#if many}
      <span class="src-pill is-many" title={names}>
        {#each shown as s (s.id)}<SourceIcon source={s} color={sourceColor(s, foldersById())} />{/each}
        {#if sources.length > shown.length}<span class="src-more">+{sources.length - shown.length}</span>{/if}
      </span>
    {:else}
      <span class="src-pill">
        <SourceIcon source={article.source} color={sourceColor(article.source, foldersById())} />
        <span>{article.source.title}</span>
      </span>
    {/if}
    {#if article.video}<span class="card-play"><span><Icon name="play" /></span></span>{/if}
    <h3 class="card-title">{article.title}</h3>
  </div>
  <div class="card-body">
    {#if article.excerpt}<p class="excerpt clamp-3">{article.excerpt}</p>{:else}<span></span>{/if}
    <button
      type="button"
      class="save-btn"
      class:is-on={article.saved}
      aria-pressed={article.saved}
      aria-label={article.saved ? t("Rimuovi dai salvati") : t("Salva")}
      onclick={toggleSave}
      onkeydown={(e) => e.stopPropagation()}
    >
      <Icon name="bookmark" />
    </button>
  </div>
</div>
