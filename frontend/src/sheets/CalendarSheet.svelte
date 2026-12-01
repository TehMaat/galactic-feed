<script>
  // Calendario (#129): si apre toccando la data in alto. Un puntino segna i giorni in cui hai salvato
  // notizie; toccando un giorno si apre la sua giornata (salvate, poi uscite quel giorno).
  // Swipe a sinistra o a destra per cambiare mese (#131). Il titolo sale di livello (#132):
  // giorni → mesi dell'anno → anni; toccando un anno o un mese si torna giù.
  import Icon from "../components/Icon.svelte";
  import Sheet from "../components/Sheet.svelte";
  import { locale, t } from "../lib/i18n.svelte.js";
  import { calendar, loadCalendar, loadCalendarYear, loadCalendarYears, openDay, ui } from "../lib/store.svelte.js";

  const pad = (n) => String(n).padStart(2, "0");
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const monthKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}`;
  const still = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let shown = $state(new Date(new Date().getFullYear(), new Date().getMonth(), 1));
  let level = $state("days"); // days · months · years
  let zoom = $state(""); // in · out: verso del passaggio fra livelli
  let pane = $state();

  // Ogni apertura parte dal mese del giorno aperto (o da oggi), con i giorni.
  $effect(() => {
    if (ui.sheet === "calendar") {
      const base = ui.tab === "giorno" && ui.day ? new Date(`${ui.day}T12:00:00`) : new Date();
      shown = new Date(base.getFullYear(), base.getMonth(), 1);
      level = "days";
      zoom = "";
    }
  });
  $effect(() => {
    if (ui.sheet !== "calendar") return;
    if (level === "days") loadCalendar(monthKey(shown));
    else if (level === "months") loadCalendarYear(String(shown.getFullYear()));
    else loadCalendarYears();
  });

  const today = $derived(calendar.today || iso(new Date()));
  const thisYear = $derived(Number(today.slice(0, 4)));
  const thisMonth = $derived(today.slice(0, 7));

  const monthTitle = $derived(new Intl.DateTimeFormat(locale(), { month: "long", year: "numeric" }).format(shown).replace(/^./, (c) => c.toUpperCase()));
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
  const months = $derived(
    Array.from({ length: 12 }, (_, m) => {
      const d = new Date(shown.getFullYear(), m, 1);
      const key = monthKey(d);
      return { m, key, name: new Intl.DateTimeFormat(locale(), { month: "short" }).format(d).replace(".", ""), saved: calendar.months?.[key] || 0, future: key > thisMonth };
    }),
  );
  // Gli anni: dal primo con notizie salvate (o da 5 anni fa) fino a quest'anno, in righe da 4.
  const years = $derived.by(() => {
    const withSaved = Object.keys(calendar.years || {}).map(Number);
    const from = Math.min(thisYear - 5, ...withSaved);
    const start = from - ((thisYear - from + 1) % 4 ? 4 - ((thisYear - from + 1) % 4) : 0);
    return Array.from({ length: thisYear - start + 1 }, (_, i) => start + i).map((y) => ({ y, saved: calendar.years?.[String(y)] || 0 }));
  });

  const title = $derived(level === "days" ? monthTitle : level === "months" ? String(shown.getFullYear()) : `${years[0]?.y}–${thisYear}`);
  const savedLabel = (n) => (n === 1 ? t("1 notizia salvata") : t("{n} notizie salvate", { n }));
  const dayLabel = (d) => new Intl.DateTimeFormat(locale(), { weekday: "long", day: "numeric", month: "long" }).format(new Date(`${d.key}T12:00:00`)) + (d.saved ? ", " + savedLabel(d.saved) : "");

  // ---- Livelli (#132): il titolo sale, un mese o un anno scende. ----
  function goUp() {
    if (level === "years") return;
    zoom = "out";
    level = level === "days" ? "months" : "years";
  }
  function pickMonth(m) {
    zoom = "in";
    shown = new Date(shown.getFullYear(), m, 1);
    level = "days";
  }
  function pickYear(y) {
    zoom = "in";
    shown = new Date(y, shown.getMonth(), 1);
    level = "months";
  }

  // ---- Mese (o anno) prima e dopo, con le frecce o con lo swipe (#131). ----
  let dragX = $state(0);
  let dragging = $state(false);
  let sliding = $state(false);
  let start = null;

  function step(n) {
    if (level === "days") shown = new Date(shown.getFullYear(), shown.getMonth() + n, 1);
    else if (level === "months") shown = new Date(shown.getFullYear() + n, shown.getMonth(), 1);
  }
  // Esce dal lato opposto, cambia e rientra dall'altro.
  async function slide(n) {
    if (level === "years") return;
    // Un tocco mentre scorre ancora: cambia subito, senza aspettare la fine.
    if (still || !pane || sliding) {
      step(n);
      dragX = 0;
      return;
    }
    const w = pane.clientWidth;
    sliding = true;
    dragX = -n * w;
    await wait(170);
    dragging = true; // senza transizione: si riparte dall'altro lato
    step(n);
    dragX = n * w * 0.6;
    await frame();
    await frame();
    dragging = false;
    dragX = 0;
    await wait(220);
    sliding = false;
  }
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const frame = () => new Promise((r) => requestAnimationFrame(r));

  function onDown(e) {
    if (level === "years" || sliding || e.pointerType === "mouse") return;
    start = { x: e.clientX, y: e.clientY, t: performance.now(), horizontal: null };
  }
  function onMove(e) {
    if (!start) return;
    const dx = e.clientX - start.x;
    const dy = e.clientY - start.y;
    if (start.horizontal === null && Math.hypot(dx, dy) > 8) start.horizontal = Math.abs(dx) > Math.abs(dy);
    if (!start.horizontal) return;
    dragging = true;
    dragX = dx;
  }
  function onUp(e) {
    if (!start) return;
    const s = start;
    start = null;
    if (!s.horizontal) return;
    dragging = false;
    const dx = e.clientX - s.x;
    const fast = Math.abs(dx) / Math.max(1, performance.now() - s.t) > 0.5;
    if (Math.abs(dx) > (pane?.clientWidth || 300) * 0.25 || (fast && Math.abs(dx) > 30)) slide(dx < 0 ? 1 : -1);
    else dragX = 0;
  }

  // Frecce della tastiera fra i giorni (come nei calendari del sistema).
  function onKey(e) {
    const steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    if (!(e.key in steps) || level !== "days") return;
    const buttons = [...pane.querySelectorAll(".cal-day:not(:disabled)")];
    const i = buttons.indexOf(document.activeElement);
    if (i < 0) return;
    e.preventDefault();
    buttons[Math.max(0, Math.min(buttons.length - 1, i + steps[e.key]))]?.focus();
  }
</script>

<Sheet name="calendar" title={t("Calendario")}>
  <div class="cal">
    <div class="cal-head">
      <button type="button" class="icon-btn" aria-label={level === "months" ? t("Anno precedente") : t("Mese precedente")} class:is-off={level === "years"} aria-hidden={level === "years" ? "true" : undefined} tabindex={level === "years" ? -1 : undefined} onclick={() => slide(-1)}><Icon name="back" /></button>
      <button type="button" class="cal-title" disabled={level === "years"} aria-label={level === "days" ? t("{title}: vedi i mesi", { title }) : level === "months" ? t("{title}: vedi gli anni", { title }) : title} onclick={goUp}>
        <h4 aria-live="polite">{title}</h4>{#if level !== "years"}<Icon name="chev-down" />{/if}
      </button>
      <button type="button" class="icon-btn cal-next" aria-label={level === "months" ? t("Anno successivo") : t("Mese successivo")} class:is-off={level === "years"} aria-hidden={level === "years" ? "true" : undefined} tabindex={level === "years" ? -1 : undefined} onclick={() => slide(1)}><Icon name="back" /></button>
    </div>

    <!-- svelte-ignore a11y_no_static_element_interactions -->
    <div class="cal-pane" bind:this={pane} onkeydown={onKey} onpointerdown={onDown} onpointermove={onMove} onpointerup={onUp} onpointercancel={onUp}>
      {#key level}
        <div class="cal-level" data-zoom={zoom || undefined} class:is-dragging={dragging} style="transform: translate3d({dragX}px, 0, 0)">
          {#if level === "days"}
            <div class="cal-week" aria-hidden="true">
              {#each weekdays as w (w)}<span>{w}</span>{/each}
            </div>
            <div class="cal-grid" role="group" aria-label={title}>
              {#each days as d (d.key)}
                <button type="button" class="cal-day" class:is-out={!d.inMonth} class:is-today={d.key === today} class:has-saved={d.saved > 0}
                  aria-current={d.key === today ? "date" : undefined} aria-label={dayLabel(d)} disabled={d.future} onclick={() => openDay(d.key)}>
                  <span>{d.n}</span>
                  {#if d.saved}<i class="cal-dot" aria-hidden="true"></i>{/if}
                </button>
              {/each}
            </div>
          {:else if level === "months"}
            <div class="cal-months" role="group" aria-label={title}>
              {#each months as mo (mo.key)}
                <button type="button" class="cal-cell" class:is-today={mo.key === thisMonth} class:has-saved={mo.saved > 0} disabled={mo.future}
                  aria-label={`${mo.name} ${shown.getFullYear()}` + (mo.saved ? ", " + savedLabel(mo.saved) : "")} onclick={() => pickMonth(mo.m)}>
                  <span>{mo.name}</span>
                  {#if mo.saved}<i class="cal-dot" aria-hidden="true"></i>{/if}
                </button>
              {/each}
            </div>
          {:else}
            <div class="cal-years" role="group" aria-label={title}>
              {#each years as yr (yr.y)}
                <button type="button" class="cal-cell" class:is-today={yr.y === thisYear} class:has-saved={yr.saved > 0}
                  aria-label={String(yr.y) + (yr.saved ? ", " + savedLabel(yr.saved) : "")} onclick={() => pickYear(yr.y)}>
                  <span>{yr.y}</span>
                  {#if yr.saved}<i class="cal-dot" aria-hidden="true"></i>{/if}
                </button>
              {/each}
            </div>
          {/if}
        </div>
      {/key}
    </div>
    <p class="cal-hint"><i class="cal-dot" aria-hidden="true"></i>{level === "days" ? t("Giorni con notizie salvate") : level === "months" ? t("Mesi con notizie salvate") : t("Anni con notizie salvate")}</p>
  </div>
</Sheet>
