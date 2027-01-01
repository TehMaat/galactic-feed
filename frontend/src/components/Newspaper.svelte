<script>
  // L'Edizione come giornale (#92): testata, apertura con la spalla, sezioni per cartella e «in breve».
  // Ogni pezzo unisce le fonti della notizia; senza AI ha il sommario dell'articolo principale.
  import { folderColor } from "../lib/format.js";
  import { locale, t, tn } from "../lib/i18n.svelte.js";
  import { layout } from "../lib/newspaper.js";
  import { data, openArticle } from "../lib/store.svelte.js";
  import Icon from "./Icon.svelte";

  let { ed } = $props();
  const paper = $derived(ed.paper);
  const page = $derived(layout(paper.stories));
  let broken = $state({}); // immagini che non si sono caricate

  const longDate = (iso) => new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long" }).format(new Date(iso));
</script>

{#snippet story(s, cls, Tag = "h3")}
  <article class="np-story {cls}">
    {#if s.section && cls !== "np-item"}<p class="np-kicker" style="--topic-c:{folderColor(s.section.color)}">{s.section.title}</p>{/if}
    {#if s.image && !broken[s.article_id]}
      <img class="np-img" src={s.image} alt="" decoding="async" loading={cls === "np-lead" ? "eager" : "lazy"} onerror={() => (broken[s.article_id] = true)} />
    {/if}
    <svelte:element this={Tag} class="np-title"><button type="button" onclick={() => openArticle(s.article_id)}>{s.title}</button></svelte:element>
    <div class="np-body">{#each s.body as p, i (i)}<p>{p}</p>{/each}</div>
    {#if s.differs}<p class="np-differs"><b>{t("Le fonti non concordano:")}</b> {s.differs}</p>{/if}
    {@render sources(s)}
  </article>
{/snippet}

{#snippet sources(s)}
  <p class="np-sources">{tn(s.sources.length, "Fonte:", "Fonti:")}
    {#each s.sources as x, i (x.article_id)}<button type="button" onclick={() => openArticle(x.article_id)}>{x.title}</button>{i < s.sources.length - 1 ? ", " : ""}{/each}
  </p>
{/snippet}

<div class="np">
  <header class="np-head">
    <h2>{ed.name}</h2>
    <p><span>{t("n. {n}", { n: ed.number })}</span><span>{longDate(ed.created_at)}</span></p>
  </header>

  {#if paper.writing}
    <p class="np-note" role="status"><Icon name="spark" />{tn(paper.writing, "L'AI sta scrivendo: manca 1 pezzo. Intanto qui c'è il sommario della fonte.", "L'AI sta scrivendo: mancano {n} pezzi. Intanto qui ci sono i sommari delle fonti.")}</p>
  {:else if !paper.ai && paper.stories.length}
    <p class="np-note">{t("I testi sono i sommari delle fonti. Con l'AI configurata ogni pezzo unisce quello che scrivono tutte.")}</p>
  {/if}

  {#if page.lead}
    <div class="np-top" class:is-single={!page.side}>
      {@render story(page.lead, "np-lead")}
      {#if page.side}{@render story(page.side, "np-side")}{/if}
    </div>
  {/if}

  {#each page.sections as section (section.title)}
    <section class="np-section" aria-label={section.title || t("Senza cartella")}>
      <h3 class="np-section-h" style="--topic-c:{folderColor(section.color)}">{section.title || t("Senza cartella")}</h3>
      <div class="np-cols">{#each section.stories as s (s.article_id)}{@render story(s, "np-item", "h4")}{/each}</div>
    </section>
  {/each}

  {#if page.briefs.length}
    <section class="np-section" aria-label={t("In breve")}>
      <h3 class="np-section-h">{t("In breve")}</h3>
      <div class="np-briefs">
        {#each page.briefs as s (s.article_id)}
          <article class="np-brief">
            <h4><button type="button" onclick={() => openArticle(s.article_id)}>{s.title}</button></h4>
            {#each s.body as p, i (i)}<p class:clamp-3={!s.written}>{p}</p>{/each}
            {@render sources(s)}
          </article>
        {/each}
      </div>
    </section>
  {/if}
</div>
