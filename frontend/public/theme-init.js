  // Tema e aspetto scelti, applicati prima di disegnare la pagina per evitare un lampo di
  // colori o font sbagliati. Li salva applyPrefs (src/lib/store.svelte.js).
  try {
    var d = document.documentElement.dataset, s = localStorage;
    var t = s.getItem("gf-theme"), a = s.getItem("gf-accent"), f = s.getItem("gf-font");
    var dk = s.getItem("gf-dark"), lt = s.getItem("gf-light");
    if (dk === "grigio" || dk === "nero" || dk === "solarized") d.dark = dk;
    if (lt === "carta" || lt === "solarized") d.light = lt;
    // Stessi colori di BAR_COLORS in store.svelte.js.
    var bars = { dark: { grigio: "#18181B", nero: "#000000", solarized: "#002B36" }[dk] || "#0C0F1C", light: { carta: "#F8F5EE", solarized: "#FDF6E3" }[lt] || "#F4F5F9" };
    document.querySelectorAll('meta[name="theme-color"]').forEach(function (m) {
      m.content = t === "light" || t === "dark" ? bars[t] : bars[m.media.indexOf("dark") >= 0 ? "dark" : "light"];
    });
    if (t === "light" || t === "dark") d.theme = t;
    if (a && a !== "galassia") d.accent = a;
    // App Android (#99): il colore di Material You salvato da lib/native.js.
    var sa = window.Capacitor && JSON.parse(s.getItem("gf-sys-accent") || "null");
    if (sa && sa.light && sa.dark) {
      document.documentElement.style.setProperty("--sys-acc-l", "oklch(from " + sa.light + " min(l, 0.45) min(c, 0.15) h)");
      document.documentElement.style.setProperty("--sys-acc-d", "oklch(from " + sa.dark + " max(l, 0.78) min(c, 0.15) h)");
    }
    // Colore personalizzato (#74): le varianti calcolate da lib/color.js.
    if (a === "custom") {
      var v = JSON.parse(s.getItem("gf-accent-vars") || "{}");
      for (var k in v) document.documentElement.style.setProperty(k, v[k]);
    }
    if (f && f !== "galactic") d.font = f;
    // Font caricato dall'utente (#98), come in lib/userfont.js.
    var uf = JSON.parse(s.getItem("gf-user-font") || "null");
    if (uf && uf.url) {
      document.fonts.add(new FontFace("Galactic User", 'url("' + uf.url + '")', { weight: uf.variable ? "100 900" : "normal", display: "swap" }));
      if (uf.ui) document.documentElement.setAttribute("data-user-ui", "");
      if (uf.read) document.documentElement.setAttribute("data-user-read", "");
    }
  } catch (e) {}
