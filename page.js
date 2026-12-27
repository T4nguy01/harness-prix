const PAGE = 30;
const STORE = "prix.filters.v1";
const DEFAULTS = { rel: true, min: true, ship: false, uniq: false, sort: "total", cond: "neuf" };

export function mount(el, ctx) {
  const fr = ctx.lang !== "en";
  const t = (f, e) => (fr ? f : e);
  const locale = fr ? "fr-FR" : "en-GB";
  const eur = (n) => Number(n).toLocaleString(locale, { style: "currency", currency: "EUR" });
  const FLAGS = {
    "marketplace-bas-de-gamme": t("place de marché peu fiable", "low-quality marketplace"),
    "forfait-ou-accessoire": t("accessoire ou forfait", "accessory or plan"),
    "lot": t("lot", "bundle"),
    "prix-anormal": t("prix anormal", "abnormal price"),
  };
  const COND = { neuf: t("Neuf", "New"), occasion: t("Occasion", "Used"), "reconditionné": t("Reconditionné", "Refurbished") };
  const condName = (c) => COND[c] || t("Tous les états", "Any condition");
  const ERRORS = {
    bad_query: t("Requête trop courte.", "Search text is too short."),
    busy: t("Une recherche est déjà en cours, patiente quelques secondes.", "A search is already running, wait a few seconds."),
    cooldown: t("Trop de recherches rapprochées, réessaie dans quelques secondes.", "Too many searches in a row, try again in a few seconds."),
    scrapling_missing: t("Scrapling ou la commande scrapling-python est introuvable. Installez Scrapling dans l'environnement de scrapling-python avec : pip install \"scrapling[fetchers]\"", "Scrapling or the scrapling-python command is missing. Install Scrapling in the scrapling-python environment with: pip install \"scrapling[fetchers]\""),
    bad_watch: t("Un produit et un seuil supérieur à 0 € sont requis.", "A product and a threshold above €0 are required."),
    too_many: t("10 produits suivis au maximum.", "10 tracked products at most."),
    unknown_watch: t("Surveillance introuvable.", "Tracked product not found."),
    no_source: t("Garde au moins une source activée.", "Keep at least one source enabled."),
    gone: t("Recherche introuvable (supprimée ou expirée).", "Search not found (deleted or expired)."),
    unreadable: t("Résultat illisible.", "Unreadable result."),
    timeout: t("La recherche a dépassé le délai maximal.", "The search exceeded the maximum duration."),
  };
  const errText = (r) => ERRORS[r.error] || ERRORS[r.code] || r.message || r.error || t("Erreur inconnue.", "Unknown error.");

  el.innerHTML = `
    <style>
      .px,.px *{box-sizing:border-box;min-width:0}
      .px{overflow-wrap:anywhere}
      .px [hidden]{display:none!important}
      .px .ui-btn,.px .ui-input,.px .ui-select{min-height:44px;max-width:100%}
      .px .ui-btn{min-width:44px;white-space:normal;height:auto}
      .px .ui-input,.px .ui-select{width:100%}
      .px .ui-badge{white-space:normal;height:auto}
      .px :focus-visible{outline:2px solid var(--primary);outline-offset:2px}
      .px-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
      .px-box{padding:14px;margin-bottom:14px}
      .px-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:10px}
      .px-chk{display:flex;gap:8px;align-items:center;min-height:44px;cursor:pointer}
      .px-chk input{width:20px;height:20px;min-width:20px;flex:none}
      .px summary{min-height:44px;display:flex;align-items:center;gap:8px;cursor:pointer;font-weight:600}
      .px summary::before{content:"▸";flex:none}
      .px details[open]>summary::before{content:"▾"}
      .px-offer{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 16px;padding:12px 14px;text-decoration:none;color:inherit}
      .px-offer .px-price{text-align:right;font-weight:700;font-size:1.15em}
      .px-offer>.px-row{grid-column:1/-1;gap:6px}
      a.px-offer:hover{border-color:var(--primary)}
      .px-best{border-color:var(--primary);margin-bottom:14px}
      @media (max-width:420px){.px-offer{grid-template-columns:minmax(0,1fr)}.px-offer .px-price{text-align:left}}
      .px-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
      .px-hlist{max-height:220px;overflow:auto;margin:0;padding-left:18px}
      @media (prefers-reduced-motion:no-preference){.px-bar{transition:width .4s}}
    </style>
    <div class="ui-page px">
      <div class="px-row" style="flex-wrap:nowrap;gap:12px">
        <div class="ui-icon-box ui-lg" data-ic aria-hidden="true"></div>
        <div><h1 class="ui-h1" style="margin:0">${t("Meilleur prix", "Best price")}</h1>
          <p class="ui-muted" style="margin:0">${t("Compare les revendeurs, avec le port quand il est connu.", "Compares retailers, with shipping when it is known.")}</p></div>
      </div>

      <form class="ui-card px-box" data-form role="search" style="margin-top:16px">
        <div class="px-row">
          <label class="px-sr" for="px-q">${t("Produit à chercher", "Product to search")}</label>
          <input class="ui-input" id="px-q" name="q" autocomplete="off" enterkeyhint="search" maxlength="120" placeholder="${t("Exemple : Nintendo Switch 2", "Example: Nintendo Switch 2")}" style="flex:1 1 200px;width:auto">
          <button type="submit" class="ui-btn" data-go>${t("Chercher", "Search")}</button>
        </div>
        <div class="px-row" data-hist role="group" aria-label="${t("Recherches récentes", "Recent searches")}" style="margin-top:10px" hidden></div>
      </form>

      <p data-err role="alert" style="margin:0 0 8px"></p>
      <div data-live class="px-sr" role="status" aria-live="polite"></div>

      <div data-progress class="ui-card px-box" hidden>
        <b>${t("Recherche en cours…", "Search in progress…")}</b>
        <div class="px-row" data-src style="margin-top:10px"></div>
        <div class="ui-progress" role="progressbar" aria-label="${t("Avancement de la recherche", "Search progress")}" aria-valuemin="0" aria-valuemax="100" style="margin-top:12px"><span class="px-bar" data-bar style="width:5%"></span></div>
      </div>

      <div data-empty class="ui-empty" style="margin:24px 0">
        <h2 class="ui-h2" data-etitle></h2>
        <p class="ui-muted" data-etext></p>
        <div class="px-row" data-ex style="justify-content:center"></div>
      </div>

      <div data-results hidden>
        <a class="ui-card px-offer px-best" data-best target="_blank" rel="noopener noreferrer"></a>

        <details class="ui-card px-box" data-fpanel style="padding-top:4px;padding-bottom:4px">
          <summary data-fsum></summary>
          <div class="px-grid" style="margin-top:6px">
            <label class="ui-field"><span class="ui-label">${t("Filtrer par mot du titre ou du revendeur", "Filter by title or seller word")}</span>
              <input class="ui-input" name="f" autocomplete="off"></label>
            <label class="ui-field"><span class="ui-label">${t("État du produit", "Product condition")}</span>
              <select class="ui-select" name="cond"></select></label>
            <label class="ui-field"><span class="ui-label">${t("Trier par", "Sort by")}</span>
              <select class="ui-select" name="sort">
                <option value="total">${t("Total le plus bas", "Lowest total")}</option>
                <option value="price">${t("Prix hors port", "Price without shipping")}</option>
                <option value="seller">${t("Revendeur (de A à Z)", "Seller (A to Z)")}</option>
              </select></label>
          </div>
          <div class="px-grid" style="gap:0 16px">
            <label class="px-chk"><input type="checkbox" name="rel"> ${t("Titre avec tous les mots cherchés", "Title contains every searched word")}</label>
            <label class="px-chk"><input type="checkbox" name="min"> ${t("Masquer les offres suspectes (accessoires, forfaits, lots, prix anormal)", "Hide suspicious offers (accessories, plans, bundles, abnormal price)")}</label>
            <label class="px-chk"><input type="checkbox" name="ship"> ${t("Port connu uniquement", "Known shipping only")}</label>
            <label class="px-chk"><input type="checkbox" name="uniq"> ${t("Une seule offre par revendeur", "One offer per seller")}</label>
          </div>
          <div class="px-row" data-chips role="group" aria-label="${t("Sources affichées", "Displayed sources")}" style="margin:6px 0"></div>
          <button type="button" class="ui-btn ui-ghost" data-reset style="margin-bottom:8px">${t("Réinitialiser les filtres", "Reset filters")}</button>
        </details>

        <p class="ui-small ui-muted" data-count></p>
        <div class="ui-stack" data-list style="gap:8px"></div>
        <form class="ui-card px-box" data-wform hidden style="margin-top:12px">
          <div class="px-row" style="align-items:end">
            <label class="ui-field" style="flex:1 1 220px"><span class="ui-label" data-wlabel></span>
              <input class="ui-input" name="thr" type="number" inputmode="decimal" min="0.01" step="0.01" required></label>
            <button type="submit" class="ui-btn">${t("Suivre", "Track")}</button>
            <button type="button" class="ui-btn ui-ghost" data-wcancel>${t("Annuler", "Cancel")}</button>
          </div>
          <p class="ui-small ui-muted" data-wmsg role="status" style="margin:6px 0 0"></p>
        </form>
        <div class="px-row" style="margin:12px 0">
          <button type="button" class="ui-btn" data-follow>${t("Suivre le prix", "Track price")}</button>
          <button type="button" class="ui-btn ui-outline" data-more hidden></button>
          <button type="button" class="ui-btn ui-outline" data-rerun>${t("Relancer la recherche", "Search again")}</button>
        </div>
      </div>

      <section data-watches hidden style="margin-top:20px">
        <h2 class="ui-h2">${t("Produits suivis", "Tracked products")}</h2>
        <p class="ui-small ui-muted">${t("Vérifiés toutes les 6 heures. Une alerte arrive dans les notifications quand le meilleur total passe sous ton seuil.", "Checked every 6 hours. An alert is sent to the notifications feed when the best total drops below your threshold.")}</p>
        <p class="ui-small" data-wlmsg role="status"></p>
        <div class="ui-stack" data-wlist style="gap:8px"></div>
      </section>

      <details class="ui-card px-box" style="margin-top:20px;padding-top:4px;padding-bottom:4px">
        <summary>${t("Réglages", "Settings")}</summary>
        <fieldset style="border:0;padding:0;margin:0 0 8px">
          <legend class="ui-small ui-muted">${t("Boutiques interrogées à chaque recherche et à chaque vérification", "Shops queried by every search and every check")}</legend>
          <div class="px-grid" data-sources style="gap:0 16px"></div>
        </fieldset>
        <p class="ui-small" data-smsg role="status"></p>
      </details>
    </div>`;

  const $ = (s) => el.querySelector(s);
  const form = $("[data-form]"), wform = $("[data-wform]");
  $("[data-ic]").append(ctx.icon("search"));
  $("[data-go]").prepend(ctx.icon("search"));
  const F = {
    rel: $("[name=rel]"), min: $("[name=min]"), ship: $("[name=ship]"), uniq: $("[name=uniq]"),
    q: $("[name=f]"), sort: $("[name=sort]"), cond: $("[name=cond]"),
  };
  let alive = true, data = null, timer = null, query = "", gen = 0, off = new Set(), shown = PAGE, enabled = [], notice = "", want = "neuf";

  const apply = (d) => { for (const k of ["rel", "min", "ship", "uniq"]) F[k].checked = !!d[k]; F.sort.value = d.sort; want = d.cond; F.q.value = ""; off = new Set(); };
  const save = () => { try { localStorage.setItem(STORE, JSON.stringify({ rel: F.rel.checked, min: F.min.checked, ship: F.ship.checked, uniq: F.uniq.checked, sort: F.sort.value, cond: want })); } catch (_) {} };
  let stored = {};
  try { stored = JSON.parse(localStorage.getItem(STORE) || "{}") || {}; } catch (_) {}
  apply({ ...DEFAULTS, ...stored });

  const mk = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const button = (cls, text, onclick) => { const b = mk("button", "ui-btn " + cls, text); b.type = "button"; b.onclick = onclick; return b; };
  const badge = (text, cls = "ui-outline") => mk("span", "ui-badge " + cls, text);
  const safeUrl = (u) => (u && u.startsWith("https://") ? u : "");
  const live = (text) => { if ($("[data-live]").textContent !== text) $("[data-live]").textContent = text; };
  const esc = (w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const words = () => query.toLowerCase().split(/\s+/).filter(Boolean).map((w) => new RegExp("(^|[^a-z0-9à-ÿ])" + esc(w) + "([^a-z0-9à-ÿ]|$)", "i"));
  const known = (x) => x.shipping != null;
  const median = (a) => { const s = [...a].sort((x, y) => x - y); return s.length ? s[Math.floor(s.length / 2)] : 0; };
  // Garde le focus clavier quand une liste est reconstruite
  const keepFocus = (fn) => {
    const key = el.contains(document.activeElement) ? document.activeElement.dataset.key : null;
    fn();
    if (key) [...el.querySelectorAll("[data-key]")].find((n) => n.dataset.key === key)?.focus({ preventScroll: true });
  };

  const pipeline = () => {
    const all = data?.offers || [];
    let o = all;
    if (F.rel.checked) { const w = words(); o = o.filter((x) => w.every((r) => r.test(x.title))); }
    const offTopic = all.length - o.length;
    const suspect = o.filter((x) => (x.flags || []).length).length;
    if (F.min.checked) o = o.filter((x) => !(x.flags || []).length);
    if (F.ship.checked) o = o.filter(known);
    o = o.filter((x) => !off.has(x.source));
    const f = F.q.value.trim().toLowerCase();
    if (f) o = o.filter((x) => (x.title + " " + x.seller).toLowerCase().includes(f));
    const conds = {};
    o.forEach((x) => { const k = x.condition || "neuf"; conds[k] = (conds[k] || 0) + 1; });
    const total = o.length;
    if (want !== "tous") o = o.filter((x) => (x.condition || "neuf") === want);
    const key = F.sort.value;
    let c = [...o].sort((a, b) => key === "seller" ? (a.seller || "~").localeCompare(b.seller || "~") : key === "price" ? a.price - b.price : a.total - b.total || !known(a) - !known(b));
    if (F.uniq.checked) { const seen = new Set(); c = c.filter((x) => { const k = (x.seller || x.source).toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; }); }
    // meilleur total « certifié » : seulement une offre dont le port est connu ; une offre signalée ne gagne jamais, même affichée
    const byTotal = o.filter((x) => !(x.flags || []).length).sort((a, b) => a.total - b.total);
    return { all, c, conds, total, suspect, offTopic, best: byTotal.find(known) || null, low: byTotal[0] || null };
  };

  const offerNode = (x, label) => {
    const url = safeUrl(x.url);
    const a = mk(url ? "a" : "div", "ui-card px-offer");
    if (url) { a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.dataset.key = "o:" + url + x.title + x.price; }
    fillOffer(a, x, label);
    return a;
  };
  const fillOffer = (a, x, label) => {
    const head = mk("div");
    if (label) head.append(mk("div", "ui-small ui-muted", label));
    head.append(mk("b", null, x.title), mk("div", "ui-small ui-muted", [x.seller || t("revendeur inconnu", "unknown seller"), x.source].join(" · ")));
    const price = mk("div", "px-price", eur(x.total));
    price.append(mk("div", "ui-small ui-muted", x.shipping === 0 ? t("livraison gratuite", "free delivery")
      : known(x) ? t(`dont port ${eur(x.shipping)}`, `including shipping ${eur(x.shipping)}`) : t("port inconnu", "shipping unknown")));
    const tags = mk("div", "px-row");
    if ((x.condition || "neuf") !== "neuf") tags.append(badge(COND[x.condition] || x.condition, "ui-warning"));
    (x.flags || []).forEach((k) => tags.append(badge(FLAGS[k] || k, "ui-warning")));
    if (x.duplicates) tags.append(badge(t(`${x.duplicates} en double`, x.duplicates > 1 ? `${x.duplicates} duplicates` : "1 duplicate")));
    a.replaceChildren(head, price, tags);
  };

  const setEmpty = (title, text, examples) => {
    $("[data-empty]").hidden = false;
    $("[data-etitle]").textContent = title;
    $("[data-etext]").textContent = text;
    $("[data-ex]").replaceChildren(...(examples ? ["Nintendo Switch 2", t("iPhone 16 128 Go", "iPhone 16 128 GB"), t("Aspirateur Dyson V15", "Dyson V15 vacuum")].map((s) => button("ui-outline", s, () => start(s))) : []));
  };

  const srcLabel = (name, s) => {
    if (!s) return `${name} : ${t("en attente", "waiting")}`;
    if (s.ok) return `${name} : ${s.count}`;
    if (s.state === "empty") return `${name} : ${t("aucune offre trouvée", "no offer found")}`;
    return `${name} : ${s.state === "failed" ? t("échec", "failed") : t("bloquée", "blocked")}`;
  };

  const renderProgress = () => {
    const running = data ? data.status === "running" : !!query;
    $("[data-progress]").hidden = !running;
    if (!running) return;
    const names = data?.enabled || enabled;
    $("[data-src]").replaceChildren(...names.map((n) => { const s = data?.sources?.[n]; return badge(srcLabel(n, s), s && s.state !== "empty" ? (s.ok ? "ui-success" : "ui-error") : "ui-outline"); }));
    const done = Object.keys(data?.sources || {}).length;
    const pct = Math.max(8, Math.round((done / (names.length || 1)) * 100));
    $("[data-bar]").style.width = pct + "%";
    $("[role=progressbar]").setAttribute("aria-valuenow", String(pct));
  };

  const fresh = () => {
    if (!data?.finished) return "";
    const m = Math.round((Date.now() / 1000 - data.finished) / 60);
    if (m < 1) return t("Mis à jour à l'instant.", "Updated just now.");
    const date = new Date(data.finished * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" });
    return m < 60 ? t(`Mis à jour il y a ${m} minutes.`, `Updated ${m} minutes ago.`) : t(`Mis à jour le ${date}.`, `Updated on ${date}.`);
  };

  const render = () => keepFocus(() => {
    renderProgress();
    const running = data ? data.status === "running" : !!query;
    const P = pipeline();
    const { all, c, best, low } = P;
    $("[data-results]").hidden = !all.length;
    $("[data-empty]").hidden = true;
    if (!query) return setEmpty(t("Cherche un produit", "Search for a product"), t("Écris le nom du produit puis appuie sur Entrée. Les offres de plusieurs boutiques sont classées par prix, et tu peux suivre un produit pour être alerté d'une baisse. Essaie :", "Type a product name and press Enter. Offers from several shops are ranked by price, and you can track a product to be alerted when it drops. Try:"), true);
    if (!all.length) {
      if (running) return;
      if (data.status === "error") return setEmpty(t("La recherche a échoué", "The search failed"), errText(data));
      const down = Object.entries(data.sources || {}).filter(([, s]) => !s.ok).map(([n, s]) => srcLabel(n, s));
      return setEmpty(t("Aucune offre trouvée", "No offer found"), t("Vérifie l'orthographe ou utilise moins de mots.", "Check the spelling or use fewer words.") + (down.length ? " " + down.join(", ") + "." : ""));
    }

    const opts = [["tous", `${t("Tous les états", "Any condition")} (${P.total})`], ...Object.keys(COND).map((k) => [k, `${COND[k]} (${P.conds[k] || 0})`])];
    const sig = JSON.stringify(opts);
    if (F.cond.dataset.sig !== sig) {
      F.cond.dataset.sig = sig;
      F.cond.replaceChildren(...opts.map(([v, label]) => { const o = mk("option", null, label); o.value = v; return o; }));
    }
    F.cond.value = want;

    const bc = $("[data-best]");
    const top = best || low;
    bc.hidden = !top;
    if (top) {
      const url = safeUrl(top.url);
      if (url) bc.href = url; else bc.removeAttribute("href");
      bc.dataset.key = "best";
      fillOffer(bc, top, best ? t("Meilleur total", "Best total") : t("Prix le plus bas, total non certifié car le port est inconnu", "Lowest price, total not certified because shipping is unknown"));
      const extra = bc.lastChild;
      const med = median(c.map((x) => x.total));
      const gain = med && top.total < med ? Math.round((1 - top.total / med) * 100) : 0;
      if (gain >= 5) extra.append(badge(t(`${gain} % sous la médiane`, `${gain}% below median`), "ui-success"));
      if (best && low && !known(low) && low.total < best.total)
        extra.append(mk("span", "ui-small ui-muted", t(`Moins cher, mais port inconnu : ${eur(low.total)} chez ${low.seller || low.source} (voir la liste).`, `Cheaper, but shipping unknown: ${eur(low.total)} at ${low.seller || low.source} (see the list).`)));
    }

    const changed = [!F.rel.checked, !F.min.checked, F.ship.checked, F.uniq.checked, !!F.q.value.trim(), off.size > 0, want !== "neuf"].filter(Boolean).length;
    $("[data-fsum]").textContent = t("Filtres et tri", "Filters and sorting") + (changed ? t(` (changements : ${changed})`, ` (changes: ${changed})`) : "");
    const counts = {};
    all.forEach((x) => { counts[x.source] = (counts[x.source] || 0) + 1; });
    $("[data-chips]").replaceChildren(...Object.keys(counts).map((s) => {
      const b = button(off.has(s) ? "ui-ghost" : "ui-outline", `${off.has(s) ? "" : "✓ "}${s} (${counts[s]})`, () => { off.has(s) ? off.delete(s) : off.add(s); shown = PAGE; render(); });
      b.dataset.key = "chip:" + s;
      b.setAttribute("aria-pressed", String(!off.has(s)));
      return b;
    }));

    let msg = running ? t("Les résultats s'ajoutent au fur et à mesure. ", "Results are being added. ")
      : t(`Offres affichées : ${c.length} sur ${all.length}. `, `Offers shown: ${c.length} of ${all.length}. `);
    if (c.length) msg += t(`Total médian : ${eur(median(c.map((x) => x.total)))}. `, `Median total: ${eur(median(c.map((x) => x.total)))}. `);
    if (P.offTopic) msg += t(`Écartées car il manque un mot cherché : ${P.offTopic}. `, `Dropped because a searched word is missing: ${P.offTopic}. `);
    if (F.min.checked && P.suspect) msg += t(`Suspectes masquées : ${P.suspect}. `, `Suspicious hidden: ${P.suspect}. `);
    const down = Object.entries(data.sources || {}).filter(([, s]) => !s.ok).map(([n, s]) => srcLabel(n, s));
    if (down.length) msg += down.join(", ") + ". ";
    if (data.status === "error") msg += errText(data) + " ";
    msg += fresh();
    if (notice) msg += " " + notice;
    $("[data-count]").textContent = msg;
    if (!running) live(t(`Recherche terminée. Offres affichées : ${c.length}.`, `Search finished. Offers shown: ${c.length}.`));

    const list = $("[data-list]");
    if (!c.length) list.replaceChildren(mk("p", "ui-muted", t("Aucune offre avec ces filtres. Choisis « Tous les états » ou décoche un filtre.", "No offer matches these filters. Pick “Any condition” or untick a filter.")));
    else list.replaceChildren(...c.slice(0, shown).map((x) => offerNode(x)));
    const more = $("[data-more]");
    more.hidden = c.length <= shown;
    more.textContent = t(`Voir plus d'offres (${c.length - shown} restantes)`, `Show more offers (${c.length - shown} left)`);
    $("[data-rerun]").hidden = running;
  });

  // Interrogation du résultat : 2 s, 6 s si l'onglet est caché, 3 échecs réseau tolérés
  const poll = async (id, g = ++gen, fails = 0) => {
    if (!alive) return;
    try {
      const r = await ctx.api("result?id=" + id);
      if (g !== gen || !alive) return;
      data = r; render();
      if (data.status === "running") timer = setTimeout(() => poll(id, g), document.hidden ? 6000 : 2000);
    } catch (e) {
      if (g !== gen || !alive) return;
      console.error("[prix]", e);
      if (fails < 3) timer = setTimeout(() => poll(id, g, fails + 1), 3000);
      else { $("[data-progress]").hidden = true; setEmpty(t("Erreur de connexion", "Connection error"), String(e?.message || e)); }
    }
  };
  const show = (q) => { clearTimeout(timer); gen++; query = q; data = null; off = new Set(); shown = PAGE; notice = ""; form.q.value = q; wform.hidden = true; live(""); $("[data-err]").textContent = ""; render(); };
  // La vue ne change que si la recherche est acceptée : un refus laisse la précédente se poursuivre
  const start = async (q, force = false) => {
    const g = gen, err = $("[data-err]");
    err.textContent = "";
    let r;
    try { r = await ctx.api("search", { method: "POST", body: { query: q, force } }); }
    catch (e) { r = { error: String(e?.message || e) }; }
    if (!alive || g !== gen) return;
    if (r.error) { err.textContent = errText(r); return; }
    show(q);
    if (r.cached) notice = t("Résultat de moins de 10 minutes réutilisé.", "Reusing a result less than 10 minutes old.");
    poll(r.id);
    loadHist();
  };
  const loadHist = async () => {
    let history;
    try { ({ history } = await ctx.api("history")); } catch (e) { return; }
    if (!alive) return;
    const h = $("[data-hist]");
    h.hidden = !history.length;
    keepFocus(() => h.replaceChildren(...history.slice(0, 8).map((x) => {
      const b = button("ui-ghost", null, () => { show(x.query); poll(x.id); });
      b.dataset.key = "h:" + x.query;
      b.append(ctx.icon("clock"), " " + x.query);
      return b;
    })));
  };

  const watchRequest = async (body) => {
    let r;
    try { r = await ctx.api("watches", { method: "POST", body }); }
    catch (e) { r = { error: String(e?.message || e) }; }
    return r;
  };
  const openWatches = new Set();  // blocs dépliés, gardés quand la liste est reconstruite
  const foldout = (key, title) => {
    const d = mk("details"), s = mk("summary", null, title);
    s.dataset.key = key;
    d.open = openWatches.has(key);
    d.addEventListener("toggle", () => { d.open ? openWatches.add(key) : openWatches.delete(key); });
    d.append(s);
    return d;
  };
  const watchNode = (w) => {
    const card = mk("div", "ui-card"); card.style.padding = "12px 14px";
    const send = async (body, done) => {
      const r = await watchRequest(body);
      if (!alive) return;
      $("[data-wlmsg]").textContent = r.error ? errText(r) : done;
      if (!r.error) renderWatches(r.watches);
    };
    const head = mk("div", "px-row");
    const b = button("ui-ghost", w.query, () => { start(w.query); form.scrollIntoView({ block: "nearest" }); });
    b.style.cssText = "flex:1 1 160px;justify-content:flex-start;text-align:left";
    b.dataset.key = "wq:" + w.id;
    b.setAttribute("aria-label", t("Chercher maintenant : ", "Search now: ") + w.query);
    const pause = button("ui-outline", w.paused ? t("Reprendre", "Resume") : t("Mettre en pause", "Pause"),
      () => send({ id: w.id, paused: !w.paused }, w.paused ? t("Surveillance reprise.", "Tracking resumed.") : t("Surveillance en pause.", "Tracking paused.")));
    pause.dataset.key = "wp:" + w.id;
    pause.setAttribute("aria-label", `${pause.textContent} : ${w.query}`);
    const del = button("ui-outline", t("Supprimer", "Delete"), () => {
      if (window.confirm(t(`Supprimer la surveillance de « ${w.query} » et son historique ?`, `Delete tracking of “${w.query}” and its history?`))) send({ delete: w.id }, t("Surveillance supprimée.", "Tracking deleted."));
    });
    del.setAttribute("aria-label", t("Supprimer la surveillance : ", "Delete tracking: ") + w.query);
    head.append(b, ...(w.paused ? [badge(t("En pause", "Paused"), "ui-warning")] : []), pause, del);

    const lb = w.last_best;
    const last = lb ? t(`Dernier relevé : ${eur(lb.total)} chez ${lb.seller || lb.source}`, `Last check: ${eur(lb.total)} at ${lb.seller || lb.source}`) + (lb.shipping_known === false ? t(" (port inconnu)", " (shipping unknown)") : "") : t("Pas encore vérifié", "Not checked yet");
    const info = mk("div", "ui-small ui-muted", `${t("Seuil", "Threshold")} ${eur(w.threshold)} · ${condName(w.condition)} · ${last}`);
    const link = safeUrl(lb?.url);
    if (link) { const a = mk("a", "ui-link", t("Voir l'offre", "View offer")); a.href = link; a.target = "_blank"; a.rel = "noopener noreferrer"; a.style.cssText = "display:inline-flex;align-items:center;min-height:44px;margin-left:8px"; info.append(a); }

    const edit = foldout("we:" + w.id, t("Modifier", "Edit"));
    const ef = mk("form", "px-row"); ef.style.alignItems = "end";
    const field = (label, input) => { const l = mk("label", "ui-field"); l.style.flex = "1 1 140px"; l.append(mk("span", "ui-label", label), input); return l; };
    const thr = mk("input", "ui-input"); Object.assign(thr, { type: "number", min: "0.01", step: "0.01", required: true, value: w.threshold }); thr.dataset.key = "wt:" + w.id;
    const sel = mk("select", "ui-select"); sel.dataset.key = "wc:" + w.id;
    ["tous", ...Object.keys(COND)].forEach((k) => { const o = mk("option", null, condName(k)); o.value = k; sel.append(o); });
    sel.value = w.condition || "neuf";
    const ok = mk("button", "ui-btn", t("Enregistrer", "Save")); ok.type = "submit"; ok.dataset.key = "ws:" + w.id;
    ef.append(field(t("Seuil en euros", "Threshold in euros"), thr), field(t("État du produit", "Product condition"), sel), ok);
    ef.addEventListener("submit", (e) => { e.preventDefault(); send({ id: w.id, threshold: thr.value, condition: sel.value }, t("Surveillance modifiée.", "Tracking updated.")); });
    edit.append(ef);

    const points = (w.history || []).slice(-60).reverse();
    const hist = foldout("wh:" + w.id, t(`Historique (relevés : ${points.length})`, `History (checks: ${points.length})`));
    if (points.length) {
      const ul = mk("ul", "px-hlist ui-small"); ul.tabIndex = 0; ul.setAttribute("aria-label", t("Historique des prix", "Price history"));
      points.forEach(([at, total]) => ul.append(mk("li", null, `${new Date(at * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" })} : ${eur(total)}`)));
      hist.append(ul);
    } else hist.append(mk("p", "ui-small ui-muted", t("Aucun relevé pour le moment.", "No check yet.")));

    card.append(head, info, edit, hist);
    return card;
  };
  const renderWatches = (ws) => {
    $("[data-watches]").hidden = !ws.length && !$("[data-wlmsg]").textContent;
    keepFocus(() => $("[data-wlist]").replaceChildren(...ws.map(watchNode)));
  };
  const loadWatches = async () => {
    let r;
    try { r = await ctx.api("watches"); } catch (e) { return; }
    if (alive) renderWatches(r.watches || []);
  };

  const renderSources = (list) => {
    enabled = list.filter((s) => s.enabled).map((s) => s.name);
    keepFocus(() => $("[data-sources]").replaceChildren(...list.map((s) => {
      const l = mk("label", "px-chk"), i = mk("input");
      i.type = "checkbox"; i.checked = s.enabled; i.value = s.id; i.dataset.key = "src:" + s.id;
      i.addEventListener("change", async () => {
        const ids = [...el.querySelectorAll("[data-sources] input:checked")].map((n) => n.value);
        let r;
        try { r = await ctx.api("settings", { method: "POST", body: { sources: ids } }); }
        catch (e) { r = { error: String(e?.message || e) }; }
        if (!alive) return;
        $("[data-smsg]").textContent = r.error ? errText(r) : t("Réglages enregistrés.", "Settings saved.");
        if (r.error) loadSources(); else renderSources(r.sources);
      });
      l.append(i, " " + s.name);
      return l;
    })));
  };
  const loadSources = async () => {
    let r;
    try { r = await ctx.api("settings"); } catch (e) { return; }
    if (alive) renderSources(r.sources || []);
  };

  $("[data-follow]").addEventListener("click", () => {
    const P = pipeline();
    const top = P.best || P.low;
    wform.hidden = false;
    wform.thr.value = top ? String(Math.max(1, Math.floor(top.total * 0.9))) : "";
    $("[data-wlabel]").textContent = t(`M'alerter quand « ${query} » (${condName(want)}) passe sous ce prix en euros`, `Alert me when “${query}” (${condName(want)}) drops below this price in euros`);
    $("[data-wmsg]").textContent = top ? t(`Total actuel le plus bas : ${eur(top.total)}${known(top) ? "" : " (port inconnu)"}. Seuil proposé : 10 % en dessous.`, `Current lowest total: ${eur(top.total)}${known(top) ? "" : " (shipping unknown)"}. Suggested threshold: 10% below.`) : "";
    wform.scrollIntoView({ block: "nearest" });
    wform.thr.focus({ preventScroll: true });
  });
  $("[data-wcancel]").addEventListener("click", () => { wform.hidden = true; $("[data-follow]").focus(); });
  wform.addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await watchRequest({ query, threshold: wform.thr.value, condition: want });
    if (!alive) return;
    if (r.error) { $("[data-wmsg]").textContent = errText(r); return; }
    wform.hidden = true;
    $("[data-wlmsg]").textContent = t("Produit suivi.", "Product tracked.");
    renderWatches(r.watches);
    live(t("Produit suivi.", "Product tracked."));
    $("[data-follow]").focus();
  });
  form.addEventListener("submit", (e) => { e.preventDefault(); const q = form.q.value.trim(); if (q) start(q); });
  const onKey = (e) => {
    const typing = /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName || "") || document.activeElement?.isContentEditable;
    if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey) { e.preventDefault(); form.q.focus(); }
    else if (e.key === "Escape" && document.activeElement === form.q) form.q.value = "";
  };
  document.addEventListener("keydown", onKey);
  $("[data-more]").addEventListener("click", () => { shown += PAGE; render(); });
  $("[data-rerun]").addEventListener("click", () => query && start(query, true));
  $("[data-reset]").addEventListener("click", () => { apply(DEFAULTS); shown = PAGE; save(); render(); });
  for (const i of Object.values(F)) {
    i.addEventListener(i === F.q ? "input" : "change", () => { if (i === F.cond) want = i.value; shown = PAGE; save(); render(); });
  }
  render(); loadSources(); loadHist(); loadWatches();
  return () => { alive = false; clearTimeout(timer); gen++; document.removeEventListener("keydown", onKey); };
}
