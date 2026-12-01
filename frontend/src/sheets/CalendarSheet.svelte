<script>
  // Calendario (#129): si apre toccando la data in alto. Un puntino segna i giorni in cui hai salvato
  // notizie; toccando un giorno si apre la sua giornata (salvate, poi uscite quel giorno).
  import Icon from "../components/Icon.svelte";
  import Sheet from "../components/Sheet.svelte";
  import { locale, t } from "../lib/i18n.svelte.js";
  import { calendar, loadCalendar, openDay, ui } from "../lib/store.svelte.js";

  const pad = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const monthKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;

  let shown = $state(new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  let grid = $state();

  // Ogni apertura parte dal mese del giorno aperto (o da oggi).
  $effect(() => {
    if (ui.sheet === "calendar") {
      const base = ui.tab === "giorno" && ui.day ? new Date(`${ui.day}T12:00:00`) : new Date();
      shown = new Date(base.getFullYear(), base.getMonth(), 1);
    }
  });
  $effect(() => {
    if (ui.sheet === "calendar") loadCalendar(monthKey(shown));
  });

  const today = $derived(calendar.today || iso(new Date()));
  const title = $derived(new Intl.DateTimeFormat(locale(), { month: "long", year: "numeric" }).format(shown).replace(/^./, (c) => c.toUpperCase()));
  // I giorni della settimana da lunedì, nella lingua dell'app.
  const weekdays = $derived(
    Array.from({ length: 7 }, (_, i) => new Intl.DateTimeFormat(locale(), { weekday: "short" }).format(new Date(2024, 0, 1 + i)).replace(".", "")),
  );
  // Sei settimane, da lunedì: i giorni del mese prima e dopo sono più chiari.
  const days = $derived.by(() => {
    const first = new Date(shown);
    const lead = (first.getDay() + 6) % 7;
    return Array.from({ length: 42 }, (_, i) => {
      const d = new Date(first.getFullYear(), first.getMonth(), 1 - lead + i);
      const key = iso(d);
      return { key, n: d.getDate(), inMonth: d.getMonth() === first.getMonth(), saved: calendar.saved?.[key] || 0, future: key > today };
    });
  });
  const label = (d) =>
    new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long" }).format(new Date(`${d.key}T12:00:00`)) +
    (d.saved ? ", " + (d.saved === 1 ? t("1 notizia salvata") : t("{n} notizie salvate", { n: d.saved })) : "");

  function move(step) {
    shown = new Date(shown.getFullYear(), shown.getMonth() + step, 1);
  }

  // Frecce della tastiera fra i giorni (come nei calendari del sistema).
  function onKey(e) {
    const steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    if (!(e.key in steps)) return;
    const buttons = [...grid.querySelectorAll("button:not(:disabled)")];
    const i = buttons.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    buttons[Math.max(0, Math.min(buttons.length - 1, i + steps[e.key]))]?.focus();
  }
</script>

<Sheet name="calendar" title={t("Calendario")}>
  <div class="cal">
    <div class="cal-head">
      <button type="button" class="icon-btn" aria-label={t("Mese precedente")} onclick={() => move(-1)}><Icon name="back" /></button>
      <h4 aria-live="polite">{title}</h4>
      <button type="button" class="icon-btn cal-next" aria-label={t("Mese successivo")} onclick={() => move(1)}><Icon name="back" /></button>
    </div>
    <div class="cal-week" aria-hidden="true">
      {#each weekdays as w (w)}<span>{w}</span>{/each}
    </div>
    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <div class="cal-grid" bind:this={grid} role="group" aria-label={title} onkeydown={onKey}>
      {#each days as d (d.key)}
        <button type="button" class="cal-day" class:is-out={!d.inMonth} class:is-today={d.key === today} class:has-saved={d.saved > 0}
          aria-current={d.key === today ? "date" : undefined} aria-label={label(d)} disabled={d.future} onclick={() => openDay(d.key)}>
          <span>{d.n}</span>
          {#if d.saved}<i class="cal-dot" aria-hidden="true"></i>{/if}
        </button>
      {/each}
    </div>
    <p class="cal-hint"><i class="cal-dot" aria-hidden="true"></i>{t("Giorni con notizie salvate")}</p>
  </div>
</Sheet>
