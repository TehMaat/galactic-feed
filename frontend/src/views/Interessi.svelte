<script>
  import Icon from "../components/Icon.svelte";
  import { glide } from "../lib/glide.js";
  import { api } from "../lib/api.js";
  import { explainDedupe } from "../lib/help.js";
  import { t, tk, tn } from "../lib/i18n.svelte.js";
  import { ask, data, loadCounts, loadStream, openSheet, savePrefs, session, toast } from "../lib/store.svelte.js";

  let { active } = $props();
  let newKeyword = $state("");
  let newMuted = $state("");
  const LEVEL = { alta: tk("alta"), media: tk("media"), spento: tk("spento") };
  const NEXT = { alta: "media", media: "spento", spento: "alta" };

  async function apply(promise, message) {
    try {
      data.interests = await promise;
      if (message) toast(message);
      // Le regole cambiano cosa compare nel Notiziario: si ricarica tutto.
      const [p] = await Promise.all([api("/interests/preview"), loadStream(true), loadCounts()]);
      data.preview = p;
    } catch (err) {
      toast(err.message);
    }
  }

  function cycle(k) {
    const level = NEXT[k.level];
    k.level = level;
    apply(api(`/interests/keywords/${k.id}`, { method: "PATCH", body: { level } }), t("{word}: priorità {level}", { word: k.keyword, level: t(LEVEL[level]) }));
  }

  function removeKeyword(k) {
    apply(api(`/interests/keywords/${k.id}`, { method: "DELETE" }), t("«{word}» tolto dagli interessi", { word: k.keyword }));
  }

  function addKeyword(e) {
    e.preventDefault();
    const value = newKeyword.trim();
    if (!value) return;
    newKeyword = "";
    apply(api("/interests/keywords", { method: "POST", body: { keyword: value } }), t("{word}: aggiunto agli interessi", { word: value }));
  }

  function addMuted(e) {
    e.preventDefault();
    const value = newMuted.trim();
    if (!value) return;
    newMuted = "";
    apply(api("/interests/muted", { method: "POST", body: { word: value } }), t("«{word}» silenziata", { word: value }));
  }

  function unmute(w) {
    apply(api(`/interests/muted/${w.id}`, { method: "DELETE" }), t("«{word}» non è più silenziata", { word: w.word }));
  }

  // ---- Gruppi di parole (#16): i propri e quelli pronti, accesi come interesse o per silenziare ----
  const GROUP_MODES = [["off", tk("Spento")], ["interest", tk("Interesse")], ["mute", tk("Silenzia")]];
  let openGroup = $state(null); // chiave del gruppo aperto: «g12» (proprio) o «p3» (pronto)
  let newWord = $state("");
  let newGroup = $state("");
  const groupRows = $derived([
    ...(data.interests.groups || []).map((g) => ({ ...g, key: "g" + g.id, preset: false })),
    ...(data.interests.presets || []).map((p) => ({ ...p, key: "p" + p.id, preset: true, mode: "off", level: "media" })),
  ]);
  const activeGroups = $derived((data.interests.groups || []).filter((g) => g.mode !== "off").length);

  function preview(words) {
    const shown = words.slice(0, 5).join(", ");
    return words.length > 5 ? `${shown}…` : shown || t("nessuna parola");
  }

  async function groupChange(g, changes, message) {
    // Un gruppo pronto si prende (copia personale) alla prima modifica.
    const promise = g.preset
      ? api("/groups", { method: "POST", body: { preset_id: g.id, ...changes } })
      : api(`/groups/${g.id}`, { method: "PATCH", body: changes });
    try {
      const r = await promise;
      data.interests.groups = r.groups;
      data.interests.presets = r.presets;
      if (g.preset) {
        const taken = r.groups.find((x) => x.preset_id === g.id);
        if (taken && openGroup === g.key) openGroup = "g" + taken.id;
      }
      if (message) toast(message);
      if ("mode" in changes || g.mode !== "off") await refreshLists();
    } catch (err) {
      toast(err.message);
    }
  }

  function setGroupMode(g, mode) {
    if (mode === g.mode) return;
    const label = mode === "interest" ? t("acceso come interesse") : mode === "mute" ? t("silenzia i suoi articoli") : t("spento");
    groupChange(g, { mode }, `${g.name}: ${label}`);
  }

  function addGroupWord(e, g) {
    e.preventDefault();
    const word = newWord.trim();
    if (!word) return;
    newWord = "";
    groupChange(g, { words: [...g.words, word] }, t("«{word}» aggiunta a {group}", { word, group: g.name }));
  }

  function removeGroupWord(g, word) {
    groupChange(g, { words: g.words.filter((w) => w !== word) }, t("«{word}» tolta da {group}", { word, group: g.name }));
  }

  async function deleteGroup(g) {
    if (!(await ask(g.preset_id ? t("Tornerà tra i gruppi pronti con le parole originali.") : t("Le sue parole non varranno più come interessi o per silenziare."), { title: g.preset_id ? t("Togliere «{name}»?", { name: g.name }) : t("Eliminare il gruppo «{name}»?", { name: g.name }), action: g.preset_id ? t("Togli") : t("Elimina") }))) return;
    try {
      const r = await api(`/groups/${g.id}`, { method: "DELETE" });
      data.interests.groups = r.groups;
      data.interests.presets = r.presets;
      openGroup = null;
      toast(t("{name} tolto", { name: g.name }));
      await refreshLists();
    } catch (err) {
      toast(err.message);
    }
  }

  async function createGroup(e) {
    e.preventDefault();
    const name = newGroup.trim();
    if (!name) return;
    try {
      const r = await api("/groups", { method: "POST", body: { name, words: [] } });
      data.interests.groups = r.groups;
      data.interests.presets = r.presets;
      newGroup = "";
      const created = r.groups.find((x) => x.name.toLowerCase() === name.toLowerCase());
      if (created) openGroup = "g" + created.id;
      toast(t("Gruppo «{name}» creato: aggiungi le sue parole", { name }));
    } catch (err) {
      toast(err.message);
    }
  }

  const MODES = [["parole", tk("Parole chiave")], ["ai", tk("AI")], ["entrambi", tk("Entrambi")]];
  const HINTS = {
    parole: tk("Un articolo è «per te» se il titolo, l'estratto o le categorie contengono un tuo interesse."),
    ai: tk("Un modello AI legge titolo e inizio di ogni articolo e lo confronta con la tua descrizione."),
    entrambi: tk("Prima le parole chiave, poi l'AI recupera gli articoli pertinenti che non le contengono."),
  };
  const aiOn = $derived(!!data.interests.ai?.enabled);
  const mode = $derived(session.user?.prefs?.ai_mode || "parole");
  let aiText = $state(session.user?.prefs?.ai_text || "");

  async function refreshLists() {
    const [p] = await Promise.all([api("/interests/preview"), loadStream(true), loadCounts()]);
    data.preview = p;
  }

  async function setMode(k) {
    if (k === mode) return;
    if (await savePrefs({ ai_mode: k })) {
      toast(k === "parole" ? t("Solo parole chiave") : k === "ai" ? t("Notizie scelte dall'AI") : t("Parole chiave e AI"));
      refreshLists();
      if (k !== "parole") setTimeout(refreshLists, 8000);
    }
  }

  async function saveText() {
    if (await savePrefs({ ai_text: aiText.trim() })) {
      toast(t("Descrizione salvata: l'AI rivaluta le notizie recenti"));
      refreshLists();
      // L'AI lavora sul server in sottofondo: gli elenchi si aggiornano di nuovo tra poco.
      setTimeout(refreshLists, 8000);
      setTimeout(refreshLists, 25000);
    }
  }

  async function toggleDedupe() {
    await savePrefs({ dedupe: !session.user.prefs.dedupe });
    await Promise.all([loadStream(true), loadCounts()]);
  }
</script>

<section class="view" class:is-entering={active} hidden={!active} aria-label={t("Interessi")}>
  <header class="large-title">
    <div><h2>{t("Interessi")}</h2><p class="subtitle">{t("Quello che corrisponde finisce in «Per te». Il resto resta nel Notiziario.")}</p></div>
  </header>

  {#if data.preview}
    <div class="preview">
      <b>{data.preview.matching}</b>
      <span>{tn(data.preview.matching, "notizia delle ultime 24 ore è per te con queste regole, su {total} arrivate.", "notizie delle ultime 24 ore sono per te con queste regole, su {total} arrivate.", { total: data.preview.total })}</span>
    </div>
  {/if}

  <section class="panel">
    <h3>{t("Come scegliere le notizie")}</h3>
    <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Metodo di selezione")}>
      {#each MODES as [k, label]}
        <button type="button" aria-pressed={mode === k} disabled={k !== "parole" && !aiOn && mode === "parole"} onclick={() => setMode(k)}>{t(label)}</button>
      {/each}
    </div>
    <p class="hint">{t(HINTS[mode])}{#if !aiOn} {session.user?.is_admin ? t("Per usare l'AI, configurala in Impostazioni → AI.") : t("Per usare l'AI serve che l'amministratore la configuri.")}{/if}</p>
  </section>

  {#if mode !== "parole"}
    <section class="panel">
      <h3>{t("Descrivi cosa ti interessa")} <span class="count">{t("per l'AI")}</span></h3>
      <textarea class="textarea" rows="4" maxlength="1500" aria-label={t("Descrizione degli interessi per l'AI")} bind:value={aiText}
        placeholder={t("Per esempio: esplorazione spaziale e astronomia, soprattutto le missioni europee; self-hosting e Raspberry Pi. Niente gossip né calcio.")}></textarea>
      <p class="hint">{t("Scrivi come lo diresti a un amico. L'AI valuta gli articoli delle ultime 48 ore e poi quelli nuovi, man mano che arrivano.")}</p>
      {#if aiText.trim() !== (session.user?.prefs?.ai_text || "").trim()}
        <button type="button" class="btn-secondary small" onclick={saveText}><Icon name="check" />{t("Salva la descrizione")}</button>
      {/if}
    </section>
  {/if}

  <section class="panel">
    <h3>{t("Parole chiave")} <span class="count">{t("tocca per la priorità")}</span></h3>
    {#if data.interests.keywords.length}
      <div class="tags">
        {#each data.interests.keywords as k (k.id)}
          <span class="tag-pair" data-level={k.level === "spento" ? "off" : k.level}>
            <button type="button" class="tag" data-level={k.level === "spento" ? "off" : k.level} onclick={() => cycle(k)} aria-label={t("{word}, priorità {level}: tocca per cambiarla", { word: k.keyword, level: t(LEVEL[k.level]) })}>
              {k.keyword}<span class="lvl">{t(LEVEL[k.level])}</span>
            </button>
            <button type="button" class="tag-x" aria-label={t("Togli {word}", { word: k.keyword })} onclick={() => removeKeyword(k)}><Icon name="close" /></button>
          </span>
        {/each}
      </div>
    {:else}
      <p class="hint">{t("Aggiungi le parole e gli argomenti che ti interessano. Si riconoscono anche singolare e plurale: «razzo» trova «razzi».")}</p>
    {/if}
    <form class="add-inline" onsubmit={addKeyword}>
      <input bind:value={newKeyword} placeholder={t("Parola o argomento")} autocomplete="off" aria-label={t("Nuovo interesse")} maxlength="60" />
      <button type="submit">{t("Aggiungi")}</button>
    </form>
  </section>

  <section class="panel">
    <h3>{t("Gruppi di parole")} <span class="count">{activeGroups ? t("{n} accesi", { n: activeGroups }) : t("pronti da accendere")}</span></h3>
    <p class="hint">{t("Un gruppo raccoglie le parole di un argomento. Accendilo come interesse o per silenziare i suoi articoli; tocca il nome per vederne e cambiarne le parole.")}</p>
    <div class="wgroups">
      {#each groupRows as g (g.key)}
        <div class="wg" data-mode={g.mode}>
          <div class="wg-row">
            <button type="button" class="wg-name" aria-expanded={openGroup === g.key} onclick={() => (openGroup = openGroup === g.key ? null : g.key)}>
              <b>{g.name}</b><small>{preview(g.words)}</small>
            </button>
            <div class="segmented wg-mode" style="--cols:3" role="group" aria-label={t("Gruppo {name}", { name: g.name })}>
              {#each GROUP_MODES as [k, label]}
                <button type="button" aria-pressed={g.mode === k} onclick={() => setGroupMode(g, k)}>{t(label)}</button>
              {/each}
            </div>
          </div>
          {#if data.interests.ai?.sources && g.mode === "interest" && g.words.length}
            <button type="button" class="wg-ai" onclick={() => openSheet("add", { ai: true, topic: `g${g.id}` })}><Icon name="spark" />{t("Trova fonti su {name} con l'AI", { name: g.name })}</button>
          {/if}
          {#if openGroup === g.key}
            <div class="wg-body">
              <div class="tags">
                {#each g.words as w (w)}
                  <button type="button" class="tag" aria-label={t("Togli {word} da {group}", { word: w, group: g.name })} onclick={() => removeGroupWord(g, w)}>{w}<Icon name="close" /></button>
                {/each}
              </div>
              <form class="add-inline" onsubmit={(e) => addGroupWord(e, g)}>
                <input bind:value={newWord} placeholder={t("Parola da aggiungere")} autocomplete="off" aria-label={t("Nuova parola per {group}", { group: g.name })} maxlength="60" />
                <button type="submit">{t("Aggiungi")}</button>
              </form>
              {#if g.mode === "interest"}
                <div class="wg-level"><span>{t("Priorità")}</span>
                  <div use:glide class="segmented" style="--cols:2" role="group" aria-label={t("Priorità di {group}", { group: g.name })}>
                    <button type="button" aria-pressed={g.level === "alta"} onclick={() => groupChange(g, { level: "alta" }, t("{word}: priorità {level}", { word: g.name, level: t("alta") }))}>{t("Alta")}</button>
                    <button type="button" aria-pressed={g.level === "media"} onclick={() => groupChange(g, { level: "media" }, t("{word}: priorità {level}", { word: g.name, level: t("media") }))}>{t("Media")}</button>
                  </div>
                </div>
              {/if}
              {#if !g.preset}
                <button type="button" class="link-row danger" onclick={() => deleteGroup(g)}><Icon name="trash" />{g.preset_id ? t("Togli e torna al gruppo pronto") : t("Elimina il gruppo")}</button>
              {/if}
            </div>
          {/if}
        </div>
      {/each}
    </div>
    <form class="add-inline" onsubmit={createGroup}>
      <input bind:value={newGroup} placeholder={t("Nome di un gruppo nuovo")} autocomplete="off" aria-label={t("Nome del nuovo gruppo")} maxlength="40" />
      <button type="submit">{t("Crea")}</button>
    </form>
  </section>

  <section class="panel">
    <h3>{t("Silenzia")}</h3>
    <p class="hint">{t("Gli articoli che contengono queste parole spariscono dal Notiziario. Puoi sempre mostrarli con un tocco.")}</p>
    {#if data.interests.muted.length}
      <div class="tags">
        {#each data.interests.muted as w (w.id)}
          <button type="button" class="tag" onclick={() => unmute(w)} aria-label={t("Smetti di silenziare {word}", { word: w.word })}>{w.word}<Icon name="close" /></button>
        {/each}
      </div>
    {/if}
    <form class="add-inline" onsubmit={addMuted}>
      <input bind:value={newMuted} placeholder={t("Parola da silenziare")} autocomplete="off" aria-label={t("Nuova parola da silenziare")} maxlength="60" />
      <button type="submit">{t("Aggiungi")}</button>
    </form>
  </section>

  <section class="panel">
    <h3>{t("Regole")}</h3>
    <div class="rule">
      <div><div class="rule-title">{t("Unisci i doppioni")} <button type="button" class="info-btn" aria-label={t("Come funzionano i doppioni")} onclick={explainDedupe}><Icon name="info" /></button></div><div class="rule-sub">{t("La stessa notizia da più fonti compare una volta sola.")}</div></div>
      <button type="button" class="switch" role="switch" aria-checked={!!session.user?.prefs?.dedupe} aria-label={t("Unisci i doppioni")} onclick={toggleDedupe}></button>
    </div>
    <div class="rule">
      <div><div class="rule-title">{t("Tutte le fonti nella card")}</div><div class="rule-sub">{t("Con i doppioni uniti, la card mostra le icone di tutte le fonti e nell'articolo scegli quale leggere.")}</div></div>
      <button type="button" class="switch" role="switch" aria-checked={!!session.user?.prefs?.dedupe && !!session.user?.prefs?.card_sources} aria-label={t("Tutte le fonti nella card")} disabled={!session.user?.prefs?.dedupe}
        onclick={() => savePrefs({ card_sources: !session.user.prefs.card_sources })}></button>
    </div>
    <div class="rule" class:is-later={!aiOn}>
      <div><div class="rule-title">{t("Riassunto automatico")}</div><div class="rule-sub">{t("Tre punti in cima agli articoli lunghi, scritti dall'AI.")}{#if !aiOn} {t("Serve l'AI configurata.")}{/if}</div></div>
      <button type="button" class="switch" role="switch" aria-checked={aiOn && !!session.user?.prefs?.summaries} aria-label={t("Riassunto automatico")} disabled={!aiOn}
        onclick={() => savePrefs({ summaries: !session.user.prefs.summaries })}></button>
    </div>
  </section>
</section>
