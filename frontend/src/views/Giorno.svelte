<script>
  // La giornata del calendario (#129): prima le notizie salvate quel giorno, poi quelle uscite quel giorno.
  import Card from "../components/Card.svelte";
  import Icon from "../components/Icon.svelte";
  import { locale, t } from "../lib/i18n.svelte.js";
  import { closeDay, dayView, loadDay, openSheet, ui } from "../lib/store.svelte.js";

  let { active } = $props();
  let sentinel = $state();

  $effect(() => {
    if (active && ui.day && dayView.day !== ui.day) loadDay(true);
  });

  $effect(() => {
    if (!sentinel) return;
    const io = new IntersectionObserver((e) => {
      if (e.some((x) => x.isIntersecting) && dayView.news.length && !dayView.done) loadDay();
    }, { rootMargin: "600px" });
    io.observe(sentinel);
    return () => io.disconnect();
  });

  const title = $derived(
    ui.day ? new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long", year: "numeric" }).format(new Date(`${ui.day}T12:00:00`)).replace(/^./, (c) => c.toUpperCase()) : "",
  );
</script>

<section class="view giorno-view" class:is-entering={active} hidden={!active} aria-label={t("Giornata")}>
  <button type="button" class="back-btn" onclick={closeDay}><Icon name="back" /><span>{t("Indietro")}</span></button>
  <header class="large-title">
    <div><h2>{title}</h2><p class="subtitle">{t("Le notizie di questo giorno")}</p></div>
    <button type="button" class="pill-btn" onclick={() => openSheet("calendar")}><Icon name="calendar" />{t("Calendario")}</button>
  </header>

  {#if dayView.error}
    <div class="empty"><Icon name="alert" /><h3>{t("Non riesco a caricare questo giorno")}</h3><p>{dayView.error}</p></div>
  {:else}
    <h3 class="sec-title small">{t("Salvate quel giorno")}</h3>
    {#if dayView.saved.length}
      <div class="stack">{#each dayView.saved as article (article.id)}<Card {article} />{/each}</div>
    {:else if !dayView.loading}
      <p class="hint indent">{t("Quel giorno non hai salvato notizie.")}</p>
    {/if}

    <h3 class="sec-title small giorno-news">{t("Uscite quel giorno")}</h3>
    {#if dayView.news.length}
      <div class="stack">{#each dayView.news as article (article.id)}<Card {article} />{/each}</div>
      <div bind:this={sentinel} class="sentinel" aria-hidden="true"></div>
    {:else if !dayView.loading}
      <p class="hint indent">{t("Nessuna notizia di quel giorno: le notizie più vecchie si cancellano dopo il periodo scelto dall'amministratore, tranne le salvate.")}</p>
    {/if}
    {#if dayView.loading}<p class="hint indent" aria-live="polite">{t("Carico…")}</p>{/if}
  {/if}
</section>
