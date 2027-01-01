<script>
  import { t, tn } from "../lib/i18n.svelte.js";
  import { glide } from "../lib/glide.js";
  // Un'Edizione (#18, #19): nome, quando esce, regole, quante notizie, notifica.
  // Ogni modifica si salva subito; l'anteprima dice quante notizie avrebbe adesso.
  import Icon from "../components/Icon.svelte";
  import Sheet from "../components/Sheet.svelte";
  import { api } from "../lib/api.js";
  import { COUNTRIES, countryName, flag, folderColor, nextRun } from "../lib/format.js";
  import { ask, closeSheet, data, editionConfigs, setEditionConfigs, switchTab, toast, ui, loadToday, openEdition } from "../lib/store.svelte.js";

  let config = $state(null);
  let preview = $state(null);
  let newTime = $state("07:30");
  let busy = $state(false);
  let previewTimer;

  const WEEKDAYS = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"].map((d) => [t(d).charAt(0).toUpperCase(), t(d)]);
  const NTH = [[1, t("Il primo")], [2, t("Il secondo")], [3, t("Il terzo")], [4, t("Il quarto")], [-1, t("L'ultimo")]];
  const PERIODS = [["auto", t("Dall'uscita precedente")], ["day", t("Ultimo giorno")], ["week", t("Ultima settimana")], ["month", t("Ultimo mese")]];
  const SORTS = [["important", t("Le più importanti")], ["recent", t("Le più recenti")]];
  const LAYOUTS = [["list", t("Elenco")], ["paper", t("Giornale")]];
  const SIZES = [5, 10, 20, 30, 50, 80, 100];

  $effect(() => {
    if (ui.sheet === "edition-config" && ui.sheetArg) {
      const copy = JSON.parse(JSON.stringify(ui.sheetArg));
      config = copy;
      loadPreview(copy);
    }
  });

  // Nazioni da proporre: quelle delle proprie fonti, poi le altre più comuni.
  const countries = $derived.by(() => {
    const own = [...new Set(data.sources.map((s) => s.country).filter(Boolean))];
    return [...own, ...COUNTRIES.filter((c) => !own.includes(c))];
  });
  const ai = $derived(data.interests.ai);
  const groups = $derived(data.interests.groups || []);

  async function save(changes, message) {
    busy = true;
    try {
      const r = await api(`/edition-configs/${config.id}`, { method: "PATCH", body: changes });
      await setEditionConfigs(r);
      const fresh = r.configs.find((c) => c.id === config.id);
      if (fresh) config = fresh;
      if (message) toast(message);
      loadPreview(config);
    } catch (err) {
      toast(err.message);
    } finally {
      busy = false;
    }
  }

  function loadPreview(c) {
    clearTimeout(previewTimer);
    previewTimer = setTimeout(async () => {
      try {
        preview = await api("/edition-configs/preview", {
          method: "POST",
          body: { rules: c.rules, schedule: c.schedule, max_items: c.max_items, period: c.period, sort: c.sort },
        });
      } catch {
        preview = null;
      }
    }, 150);
  }

  // ---- Pianificazione ----
  function setKind(kind) {
    if (kind === config.schedule.kind) return;
    const times = config.schedule.times;
    const sched = kind === "weekly" ? { kind, times, days: [0] } : kind === "monthly" ? { kind, times, day: 1 } : { kind, times };
    save({ schedule: sched }, kind === "daily" ? t("Esce ogni giorno") : kind === "weekly" ? t("Esce ogni settimana") : t("Esce ogni mese"));
  }

  function toggleDay(d) {
    const days = config.schedule.days || [];
    const next = days.includes(d) ? days.filter((x) => x !== d) : [...days, d].sort();
    if (!next.length) return toast(t("Serve almeno un giorno"));
    save({ schedule: { ...config.schedule, days: next } });
  }

  function setMonthly(changes) {
    const { kind, times } = config.schedule;
    save({ schedule: { kind, times, ...changes } });
  }

  function addTime() {
    const times = config.schedule.times;
    if (!newTime || times.includes(newTime)) return;
    save({ schedule: { ...config.schedule, times: [...times, newTime] } }, t("Nuovo orario: {time}", { time: newTime }));
  }

  function removeTime(time) {
    const times = config.schedule.times;
    if (times.length === 1) return toast(t("Serve almeno un orario"));
    save({ schedule: { ...config.schedule, times: times.filter((x) => x !== time) } });
  }

  // ---- Regole ----
  function toggleRule(kind, value) {
    const list = config.rules[kind] || [];
    const next = list.includes(value) ? list.filter((x) => x !== value) : [...list, value];
    save({ rules: { ...config.rules, [kind]: next } });
  }

  const ruleCount = $derived(config ? Object.values(config.rules).reduce((n, l) => n + l.length, 0) : 0);

  // ---- Azioni ----
  async function composeNow() {
    busy = true;
    try {
      const r = await api("/editions", { method: "POST", body: { config_id: config.id } });
      closeSheet();
      switchTab("oggi");
      await loadToday();
      openEdition(r.edition.id);
      toast(t("«{name}» composta adesso", { name: config.name }));
    } catch (err) {
      toast(err.message);
    } finally {
      busy = false;
    }
  }

  async function duplicate() {
    try {
      const r = await api(`/edition-configs/${config.id}/duplicate`, { method: "POST" });
      await setEditionConfigs(r);
      const copy = r.configs.at(-1);
      config = copy;
      loadPreview(copy);
      toast(t("Copia creata, spenta: «{name}»", { name: copy.name }));
    } catch (err) {
      toast(err.message);
    }
  }

  async function remove() {
    if (!(await ask(t("Si cancellano anche tutte le sue uscite. Per fermarla e basta, spegnila."), { title: t("Eliminare «{name}»?", { name: config.name }) }))) return;
    try {
      const r = await api(`/edition-configs/${config.id}`, { method: "DELETE" });
      await setEditionConfigs(r);
      toast(t("«{name}» eliminata", { name: config.name }));
      closeSheet();
    } catch (err) {
      toast(err.message);
    }
  }
</script>

<Sheet name="edition-config" title={config?.name || t("Edizione")}>
  {#if config}
    {@const s = config.schedule}
    <div class="form-stack">
      <div class="field">
        <label for="ed-name">{t("Nome")}</label>
        <input class="input" id="ed-name" value={config.name} maxlength="40" onchange={(e) => e.target.value.trim() && save({ name: e.target.value.trim() }, t("Nome aggiornato"))} />
      </div>

      <div class="set-group">
        <div class="set-row"><span>{t("Attiva")}</span>
          <button type="button" class="switch" role="switch" aria-checked={config.active} aria-label={t("Edizione attiva")} disabled={busy}
            onclick={() => save({ active: !config.active }, config.active ? t("Edizione spenta") : t("Edizione accesa"))}></button>
        </div>
        <div class="set-row"><span>{t("Notifica quando è pronta")}</span>
          <button type="button" class="switch" role="switch" aria-checked={config.notify} aria-label={t("Notifica quando è pronta")} disabled={busy}
            onclick={() => save({ notify: !config.notify })}></button>
        </div>
      </div>

      <div class="field">
        <span class="label">{t("Come si legge")}</span>
        <div use:glide class="segmented" style="--cols:2" role="group" aria-label={t("Come si legge")}>
          {#each LAYOUTS as [k, l]}
            <button type="button" aria-pressed={config.layout === k} disabled={busy} onclick={() => config.layout !== k && save({ layout: k })}>{l}</button>
          {/each}
        </div>
        <p class="hint">{#if config.layout === "list"}{t("Una card per notizia: si apre l'articolo della fonte.")}{:else}{ai?.enabled
            ? t("Una pagina di giornale: l'AI racconta ogni notizia unendo quello che scrivono le tue fonti.")
            : t("Una pagina di giornale con i sommari delle fonti. Se l'amministratore configura l'AI, ogni pezzo unisce quello che scrivono tutte.")}
          {#if ai?.enabled && ai.kind === "cloud"}{t("I testi degli articoli vengono inviati a {label}.", { label: ai.label })}{/if}{/if}</p>
      </div>

      <div class="field">
        <span class="label">{t("Quando esce")}</span>
        <div use:glide class="segmented" style="--cols:3" role="group" aria-label={t("Ricorrenza")}>
          {#each [["daily", t("Ogni giorno")], ["weekly", t("Ogni settimana")], ["monthly", t("Ogni mese")]] as [k, l]}
            <button type="button" aria-pressed={s.kind === k} onclick={() => setKind(k)}>{l}</button>
          {/each}
        </div>
        {#if s.kind === "weekly"}
          <div class="weekdays" role="group" aria-label={t("Giorni della settimana")}>
            {#each WEEKDAYS as [short, long], d}
              <button type="button" class="day" aria-pressed={s.days.includes(d)} aria-label={long} title={long} onclick={() => toggleDay(d)}>{short}</button>
            {/each}
          </div>
        {:else if s.kind === "monthly"}
          <div use:glide class="segmented" style="--cols:2" role="group" aria-label={t("Tipo di giorno del mese")}>
            <button type="button" aria-pressed={s.nth === undefined} onclick={() => s.nth !== undefined && setMonthly({ day: 1 })}>{t("Un giorno del mese")}</button>
            <button type="button" aria-pressed={s.nth !== undefined} onclick={() => s.nth === undefined && setMonthly({ nth: 1, weekday: 0 })}>{t("Un giorno della settimana")}</button>
          </div>
          {#if s.nth === undefined}
            <select class="input" aria-label={t("Giorno del mese")} value={s.day} onchange={(e) => setMonthly({ day: Number(e.target.value) })}>
              {#each Array.from({ length: 31 }, (_, i) => i + 1) as n}<option value={n}>{n > 28 ? t("Il giorno {n} (o l'ultimo, nei mesi più corti)", { n }) : t("Il giorno {n}", { n })}</option>{/each}
              <option value={-1}>{t("L'ultimo giorno del mese")}</option>
            </select>
          {:else}
            <div class="two-selects">
              <select class="input" aria-label={t("Quale")} value={s.nth} onchange={(e) => setMonthly({ nth: Number(e.target.value), weekday: s.weekday })}>
                {#each NTH as [n, l]}<option value={n}>{l}</option>{/each}
              </select>
              <select class="input" aria-label={t("Giorno della settimana")} value={s.weekday} onchange={(e) => setMonthly({ nth: s.nth, weekday: Number(e.target.value) })}>
                {#each WEEKDAYS as [, long], d}<option value={d}>{long}</option>{/each}
              </select>
            </div>
          {/if}
        {/if}
        <div class="tags">
          {#each s.times as time (time)}
            <button type="button" class="tag mono" aria-label={t("Togli l'orario {time}", { time })} onclick={() => removeTime(time)}>{time}<Icon name="close" /></button>
          {/each}
          {#if s.times.length < 6}
            <span class="time-add">
              <input type="time" class="input time-input" aria-label={t("Nuovo orario")} bind:value={newTime} />
              <button type="button" class="tag" onclick={addTime}><Icon name="plus" />{t("Orario")}</button>
            </span>
          {/if}
        </div>
        <p class="hint">{config.description}{config.next?.length ? `. ${t("Prossime: {when}.", { when: config.next.map((n) => nextRun(n.at, editionConfigs.timezone)).join("; ") })}` : config.active ? "" : `. ${t("Spenta: non esce finché non la riaccendi.")}`}</p>
      </div>

      <div class="field">
        <span class="label">{ruleCount ? t("Regole") : config.sort === "recent" ? t("Regole · nessuna: le notizie per te") : t("Regole · nessuna: le notizie per te e quelle su più fonti")}</span>
        {#if data.tags.length}
          <span class="sublabel">{t("Tag delle fonti")}</span>
          <div class="tags">
            {#each data.tags as tag (tag.id)}
              <button type="button" class="tag" aria-pressed={config.rules.tags.includes(tag.id)} onclick={() => toggleRule("tags", tag.id)}>
                <span class="hash-c" style="--topic-c:{folderColor(tag.color)}">#</span>{tag.name}
              </button>
            {/each}
          </div>
        {/if}
        <span class="sublabel">{t("Cartelle")}</span>
        <div class="tags">
          {#each data.folders as f (f.id)}
            <button type="button" class="tag" aria-pressed={config.rules.folders.includes(String(f.id))} onclick={() => toggleRule("folders", String(f.id))}>
              <span class="dot" style="--topic-c:{folderColor(f.color)}"></span>{f.name}
            </button>
          {/each}
          <button type="button" class="tag" aria-pressed={config.rules.folders.includes("none")} onclick={() => toggleRule("folders", "none")}>{t("Senza cartella")}</button>
        </div>
        <span class="sublabel">{t("Nazioni delle fonti")}</span>
        <div class="tags">
          {#each countries.slice(0, 12) as c (c)}
            <button type="button" class="tag" aria-pressed={config.rules.countries.includes(c)} onclick={() => toggleRule("countries", c)}>{flag(c)} {countryName(c)}</button>
          {/each}
          {#each config.rules.countries.filter((c) => !countries.slice(0, 12).includes(c)) as c (c)}
            <button type="button" class="tag" aria-pressed="true" onclick={() => toggleRule("countries", c)}>{flag(c)} {countryName(c)}</button>
          {/each}
        </div>
        {#if groups.length}
          <span class="sublabel">{t("Gruppi di parole")}</span>
          <div class="tags">
            {#each groups as g (g.id)}
              <button type="button" class="tag" aria-pressed={config.rules.groups.includes(g.id)} onclick={() => toggleRule("groups", g.id)}>{g.name}</button>
            {/each}
          </div>
        {:else}
          <p class="hint">{t("Per scegliere le notizie con un gruppo di parole (per esempio «Videogiochi»), prendilo prima negli Interessi.")}</p>
        {/if}
        <p class="hint">{t("Tra regole di tipo diverso valgono tutte; dentro lo stesso tipo ne basta una. Per esempio #Politica e Italia: solo la politica delle fonti italiane.")}</p>
      </div>

      <div class="set-group">
        <div class="set-row"><label for="ed-sort">{t("Scegli prima")}</label>
          <select class="input" id="ed-sort" value={config.sort} onchange={(e) => save({ sort: e.target.value })}>
            {#each SORTS as [k, l]}<option value={k}>{l}</option>{/each}
          </select>
        </div>
        <div class="set-row"><label for="ed-max">{t("Al massimo")}</label>
          <select class="input" id="ed-max" value={config.max_items} onchange={(e) => save({ max_items: Number(e.target.value) })}>
            {#each SIZES as n}<option value={n}>{n} {t("notizie")}</option>{/each}
          </select>
        </div>
        <div class="set-row"><label for="ed-period">{t("Notizie da")}</label>
          <select class="input" id="ed-period" value={config.period} onchange={(e) => save({ period: e.target.value })}>
            {#each PERIODS as [k, l]}<option value={k}>{l}</option>{/each}
          </select>
        </div>
      </div>

      <p class="hint">{config.sort === "recent"
        ? t("Prima le notizie per te, poi le ultime arrivate.")
        : t("Conta soprattutto quante delle tue fonti ne parlano, poi se è per te e se se ne parla a lungo. Dalla stessa fonte ne entra al massimo una su cinque, finché ce ne sono di altre.")}</p>

      {#if preview}
        <div class="preview" role="status">
          <b>{preview.selected}</b>
          <span>{tn(preview.selected, "notizia con queste regole, adesso", "notizie con queste regole, adesso")}{preview.available > preview.selected ? t(", su {n} adatte", { n: preview.available }) : ""} ({preview.hours >= 48 ? t("ultimi {n} giorni", { n: Math.round(preview.hours / 24) }) : t("ultime {n} ore", { n: preview.hours })}).</span>
        </div>
      {/if}

      <button type="button" class="btn-primary" onclick={composeNow} disabled={busy}><Icon name="spark" />{t("Componi adesso")}</button>
      <button type="button" class="btn-secondary" onclick={duplicate}><Icon name="copy" />{t("Duplica")}</button>
      <button type="button" class="btn-secondary danger" onclick={remove}><Icon name="trash" />{t("Elimina l'Edizione")}</button>
      {#if editionConfigs.timezone}<p class="hint center">{t("Orari nel fuso {zone} (si cambia nelle Impostazioni).", { zone: editionConfigs.timezone })}</p>{/if}
    </div>
  {/if}
</Sheet>
