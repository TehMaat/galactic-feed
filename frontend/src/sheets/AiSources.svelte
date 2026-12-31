<script>
  // «Chiedi all'AI» (#47), dentro «Aggiungi una fonte»: si sceglie una categoria o si scrive un argomento,
  // l'AI cerca siti e canali e il server li controlla. La ricerca può durare un minuto: il server la porta
  // avanti da solo e qui si chiede ogni tanto a che punto è.
  import { onDestroy, onMount } from "svelte";
  import Icon from "../components/Icon.svelte";
  import SourceIcon from "../components/SourceIcon.svelte";
  import { api } from "../lib/api.js";
  import { frequency } from "../lib/format.js";
  import { i18n, t, tn } from "../lib/i18n.svelte.js";
  import { data, loadAll, savePrefs, session, toast } from "../lib/store.svelte.js";
  import { progressLabel, topics } from "../lib/suggestions.js";

  let { start = null } = $props(); // la categoria scelta in Interessi: si cerca subito

  const web = $derived(!!data.interests.ai?.web_search);
  const cloud = $derived(data.interests.ai?.kind === "cloud");
  const list = $derived(topics(data.interests));

  let picked = $state(null); // la categoria scelta
  let text = $state("");
  let job = $state(null);
  let asked = $state(""); // il nome dell'argomento cercato
  let tag = ""; // il tag per le fonti seguite: solo con una categoria
  let error = $state("");
  let adding = $state(null);
  let timer;
  let gone = false;

  const running = $derived(job?.status === "searching" || job?.status === "checking");

  onDestroy(() => {
    gone = true;
    clearTimeout(timer);
  });

  onMount(() => {
    const topic = start && list.find((x) => x.key === start);
    if (topic) ask(topic);
  });

  async function ask(topic) {
    clearTimeout(timer);
    picked = topic?.key || null;
    asked = topic?.name || text.trim();
    tag = topic?.name || "";
    error = "";
    job = { status: "searching" };
    try {
      job = await api("/suggestions", { method: "POST", body: topic?.body || { text: text.trim() } });
      follow(0);
    } catch (err) {
      job = null;
      error = err.message;
    }
  }

  function follow(misses) {
    if (gone || !running) return;
    timer = setTimeout(async () => {
      try {
        const next = await api(`/suggestions/${job.id}`);
        if (gone) return;
        job = next;
        if (job.status === "error") error = job.error;
        follow(0);
      } catch (err) {
        // Un momento senza rete non ferma la ricerca, che va avanti sul server.
        if (!err.status && misses < 10) return follow(misses + 1);
        job = null;
        error = err.message;
      }
    }, 1200);
  }

  const drop = (s) => (job.suggestions = job.suggestions.filter((x) => x !== s));

  async function add(s) {
    adding = s.url;
    try {
      const r = await api("/sources", { method: "POST", body: { url: s.url, tag } });
      drop(s);
      toast(t("{title} aggiunta alle tue fonti", { title: r.source.title }));
      await loadAll();
    } catch (err) {
      toast(err.message);
    } finally {
      adding = null;
    }
  }

  async function dismiss(s) {
    try {
      await api("/suggestions/dismiss", { method: "POST", body: { url: s.url } });
      drop(s);
    } catch (err) {
      toast(err.message);
    }
  }

  const sub = (s) =>
    [s.kind === "youtube" ? "YouTube" : s.domain, frequency(s.per_week), s.kind === "youtube" ? "" : s.full_text ? t("testo completo") : t("solo estratto")]
      .filter(Boolean).join(" · ");
</script>

<div class="form-stack ai-sources">
  <div class="field">
    <span class="label" id="ai-topics">{t("Di cosa vuoi leggere?")}</span>
    <div class="tags" role="group" aria-labelledby="ai-topics">
      {#each list as topic (topic.key)}
        <button type="button" class="tag" aria-pressed={picked === topic.key} disabled={running} onclick={() => ask(topic)}>{topic.name}</button>
      {/each}
    </div>
  </div>
  <form class="add-inline" onsubmit={(e) => { e.preventDefault(); ask(null); }}>
    <input bind:value={text} maxlength="200" autocomplete="off" aria-label={t("Un altro argomento")} placeholder={t("per esempio: astronomia per dilettanti")} />
    <button type="submit" disabled={running || text.trim().length < 2}>{t("Cerca")}</button>
  </form>
  {#if i18n.lang !== "en"}
    <div class="rule">
      <div class="rule-title">{t("Anche fonti in inglese")}</div>
      <button type="button" class="switch" role="switch" aria-checked={!!session.user?.prefs?.ai_sources_english} aria-label={t("Anche fonti in inglese")} disabled={running}
        onclick={() => savePrefs({ ai_sources_english: !session.user.prefs.ai_sources_english })}></button>
    </div>
  {/if}
  <p class="hint">
    {web
      ? t("L'AI cerca sul web, poi il server controlla che ogni sito esista, sia attivo e parli dell'argomento.")
      : t("Senza ricerca web: il modello locale propone i siti che conosce, quindi i consigli possono essere meno aggiornati. Il server li controlla tutti.")}
    {#if cloud}{t("L'argomento viene inviato a {label}; le fonti che segui no.", { label: data.interests.ai.label })}{/if}
  </p>

  {#if error}<p class="form-error" role="alert">{error}</p>{/if}

  <div aria-live="polite">
    {#if running}
      <p class="ai-progress"><Icon name="spark" />{progressLabel(job, web)}</p>
      {#if job.status === "checking" && job.total}<progress max={job.total} value={job.checked} aria-label={t("Siti controllati")}></progress>{/if}
    {:else if job?.status === "done"}
      <p class="label">{job.suggestions.length ? tn(job.suggestions.length, "1 fonte su {topic}", "{n} fonti su {topic}", { topic: asked }) : t("Nessuna fonte nuova su {topic}: prova con un altro argomento o con parole diverse.", { topic: asked })}</p>
    {/if}
  </div>

  {#if job?.status === "done"}
    <div class="ai-found" role="list" aria-label={t("Fonti consigliate")}>
      {#each job.suggestions as s (s.url)}
        <div class="ai-tip" role="listitem">
          <SourceIcon source={s} color="var(--accent)" />
          <div class="ai-tip-text">
            <b>{s.title}</b>
            <span class="found-sub">{sub(s)}</span>
            {#if s.reason}<p>{s.reason}</p>{/if}
            <div class="ai-tip-actions">
              <button type="button" class="btn-secondary small" disabled={adding !== null} aria-label={t("Segui {name}", { name: s.title })} onclick={() => add(s)}><Icon name="plus" />{adding === s.url ? t("Aggiungo…") : t("Segui")}</button>
              <button type="button" class="ai-no" aria-label={t("{name}: non mi interessa", { name: s.title })} onclick={() => dismiss(s)}>{t("Non mi interessa")}</button>
            </div>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>
