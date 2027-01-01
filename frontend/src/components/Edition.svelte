<script>
  // Un'uscita dell'Edizione, aperta da Oggi (#64): testata con il cielo stellato, notizia in primo
  // piano e sezioni per cartella. Si legge nel lettore: sopra Oggi sul telefono, a destra sul computer.
  import { paintStars } from "../lib/art.js";
  import { folderColor, nextRun } from "../lib/format.js";
  import { locale, t, tk, tn } from "../lib/i18n.svelte.js";
  import { deleteEditionIssue, editEditionConfig, edition, foldersById, loadEditionIssue, openArticle, session, ui } from "../lib/store.svelte.js";
  import Icon from "./Icon.svelte";
  import Newspaper from "./Newspaper.svelte";
  import SourceMeta from "./SourceMeta.svelte";
  import Thumb from "./Thumb.svelte";

  let stars = $state();
  const ed = $derived(edition.data);
  const schedule = $derived(edition.schedule);
  const MODES = { parole: tk("parole chiave"), ai: tk("AI"), entrambi: tk("parole chiave e AI") };

  $effect(() => {
    if (stars && ed) paintStars(stars, ed.number + 200);
  });

  // Mentre l'AI scrive i pezzi del giornale (#92) l'uscita si aggiorna da sola.
  const waiting = $derived(ed?.paper?.writing ? ed.id : null);
  $effect(() => {
    if (!waiting) return;
    const id = waiting;
    const timer = setInterval(() => !document.hidden && loadEditionIssue(id), 10_000);
    return () => clearInterval(timer);
  });

  function greeting(iso) {
    const h = new Date(iso).getHours();
    if (h < 13) return t("Buongiorno.");
    if (h < 18) return t("Buon pomeriggio.");
    return t("Buonasera.");
  }

  function longDate(iso) {
    return new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long" }).format(new Date(iso));
  }

  function key(e, id) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openArticle(id);
    }
  }

  // Perché la notizia c'è (#91): su quante fonti era quando l'uscita è stata composta, e se è per te.
  const why = (a) => [a.sources_count > 1 ? t("su {n} fonti", { n: a.sources_count }) : "", a.match ? t("per te") : ""].filter(Boolean).join(" · ");
  const color = (a) => foldersById()[a.source.folder_id]?.color || "indaco";
  const total = $derived(ed ? (ed.hero ? 1 : 0) + ed.sections.reduce((n, s) => n + s.items.length, 0) : 0);
  const mode = $derived(t(MODES[session.user?.prefs?.ai_mode || "parole"]));
  const kicker = $derived(ed ? `${ed.name} · ${tn(total, "1 notizia", "{n} notizie")}` : "");
</script>

{#if ed}
  {#if ed.paper}
    <Newspaper {ed} />
  {:else}
  <section class="masthead" aria-label={t("Edizione")}>
    <canvas class="stars" bind:this={stars} aria-hidden="true"></canvas>
    <p class="mast-kicker">{kicker}</p>
    <h2 class="mast-title">{greeting(ed.created_at)}<br />{t("Ecco cosa conta oggi.")}</h2>
    <p class="mast-date">{longDate(ed.created_at)}</p>
    <div class="mast-stats">
      <div><b>{ed.stats.sources}</b><span>{t("fonti")}</span></div>
      <div><b>{ed.stats.new}</b><span>{t("nuovi")}</span></div>
      <div class="is-star"><b>{ed.stats.selected}</b><span>{t("scelti")}</span></div>
      <div><b>{ed.stats.hidden}</b><span>{t("nascosti")}</span></div>
    </div>
    <p class="mast-foot">{schedule?.next_at ? t("Prossima {when}", { when: nextRun(schedule.next_at, schedule.timezone) }) : t("Nessuna uscita in programma")} · {t("filtri: {mode}", { mode })}</p>
  </section>

  {#if ed.hero}
    {@const a = ed.hero}
    <article class="hero tap" class:is-read={a.read} class:is-current={ui.reader === a.id} role="button" tabindex="0"
      aria-label={a.title} onclick={() => openArticle(a.id)} onkeydown={(e) => key(e, a.id)}>
      <Thumb article={a} color={color(a)} wide />
      <div class="hero-body">
        <div class="hero-label"><span class="count">{t("In primo piano")}</span>{#if why(a)}<span class="ed-why">{why(a)}</span>{/if}</div>
        <h3 class="hero-title">{a.title}</h3>
        {#if a.excerpt}<p class="excerpt clamp-2">{a.excerpt}</p>{/if}
        <SourceMeta article={a} />
      </div>
    </article>
  {/if}

  {#each ed.sections as section (section.key)}
    <div class="section-h">
      <h3><span class="dot" style="--topic-c:{folderColor(section.color)}"></span>{section.title}</h3>
      <span class="count">{section.items.length}</span>
    </div>
    <div class="list">
      {#each section.items as a (a.id)}
        <article class="row tap" class:is-read={a.read} class:is-current={ui.reader === a.id} role="button" tabindex="0"
          aria-label={a.title} onclick={() => openArticle(a.id)} onkeydown={(e) => key(e, a.id)}>
          <div class="row-text">
            <h4 class="row-title clamp-3">{a.title}</h4>
            <div class="row-foot"><SourceMeta article={a} />{#if why(a)}<span class="ed-why">{why(a)}</span>{/if}</div>
          </div>
          <Thumb article={a} color={color(a)} />
        </article>
      {/each}
    </div>
  {/each}
  {/if}

  <div class="edition-end">
    <Icon name="check" />
    {#if total}
      <b>{t("Sei in pari")}</b><span>{t("{selected} notizie scelte tra {total}. Il resto è nel Notiziario.", { selected: ed.stats.selected, total: ed.stats.new })}</span>
    {:else}
      <b>{t("Niente di nuovo")}</b><span>{t("Dall'edizione precedente non sono arrivate notizie.")}</span>
    {/if}
  </div>
  <div class="edition-actions">
    {#if ed.config_id}<button type="button" class="btn-secondary small" onclick={() => editEditionConfig(ed.config_id)}><Icon name="sliders" />{t("Modifica l'Edizione")}</button>{/if}
    <button type="button" class="btn-secondary small danger" onclick={() => deleteEditionIssue(ed)}><Icon name="trash" />{t("Elimina questa uscita")}</button>
  </div>
{:else if edition.error}
  <div class="empty"><Icon name="alert" /><h3>{t("Non riesco a caricare l'Edizione")}</h3><p>{edition.error}</p></div>
{:else}
  <p class="loading">{t("Apro l'Edizione…")}</p>
{/if}
