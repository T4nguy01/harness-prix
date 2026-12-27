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
    bad_watch: t("Un produit ou un mot-clé et un montant supérieur à 0 € sont requis.", "A product or keyword and an amount above €0 are required."),
    too_many: t("10 suivis au maximum.", "10 tracked items at most."),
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
      .px-tabs{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
      .px-tabs .ui-btn{flex:1 1 120px}
      .px-cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:10px}
      .px-deal{display:flex;flex-direction:column;gap:6px;padding:12px}
      .px-deal img{width:100%;height:140px;object-fit:contain;border-radius:8px}
      .px-deal a{display:inline-flex;align-items:center;min-height:44px;margin-top:auto}
      .px-tbl{width:100%;border-collapse:collapse;table-layout:fixed}
      .px-tbl th,.px-tbl td{text-align:left;vertical-align:top;padding:10px 8px;border-bottom:1px solid var(--border)}
      .px-tbl th:first-child{width:22%}
      .px-tbl th:last-child,.px-tbl td:last-child{width:28%;text-align:right}
      .px-tbl a{display:inline-flex;align-items:center;min-height:44px}
      @media (max-width:520px){.px-tbl thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}.px-tbl,.px-tbl tbody,.px-tbl tr,.px-tbl td{display:block;width:100%}.px-tbl tr{border-bottom:1px solid var(--border);padding:8px 0}.px-tbl td,.px-tbl td:last-child{border:0;padding:2px 4px;width:100%;text-align:left}}
      .px-chart{display:block;width:100%;height:auto;color:var(--primary)}
      .px-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
      .px-hlist{max-height:220px;overflow:auto;margin:0;padding-left:18px}
      @media (prefers-reduced-motion:no-preference){.px-bar{transition:width .4s}}
    </style>
    <div class="ui-page px">
      <div class="px-row" style="flex-wrap:nowrap;gap:12px">
        <div class="ui-icon-box ui-lg" data-ic aria-hidden="true"></div>
        <div><h1 class="ui-h1" style="margin:0">${t("Meilleur prix", "Best price")}</h1>
          <p class="ui-muted" style="margin:0">${t("Les bons plans du moment et le prix d'un produit, relevé après relevé.", "Current deals, and the price of a product over time.")}</p></div>
      </div>

      <div class="px-tabs" role="tablist" aria-label="${t("Sections", "Sections")}">
        <button type="button" class="ui-btn" role="tab" id="px-tab-deals" aria-controls="px-pan-deals" data-tab="deals">${t("Bons plans", "Deals")}</button>
        <button type="button" class="ui-btn" role="tab" id="px-tab-compare" aria-controls="px-pan-compare" data-tab="compare">${t("Comparer", "Compare")}</button>
      </div>

      <section id="px-pan-deals" role="tabpanel" aria-labelledby="px-tab-deals" data-pan="deals" style="margin-top:12px">
        <form class="ui-card px-box" data-dform>
          <div class="px-grid">
            <label class="ui-field"><span class="ui-label">${t("Boutique", "Shop")}</span><select class="ui-select" name="shop"></select></label>
            <label class="ui-field"><span class="ui-label">${t("Catégorie", "Category")}</span><select class="ui-select" name="category"></select></label>
            <label class="ui-field"><span class="ui-label">${t("Prix maximum en euros", "Maximum price in euros")}</span><input class="ui-input" name="max" type="number" inputmode="decimal" min="0.01" step="0.01"></label>
            <label class="ui-field"><span class="ui-label">${t("Trier par", "Sort by")}</span>
              <select class="ui-select" name="dsort">
                <option value="date">${t("Les plus récents", "Newest")}</option>
                <option value="price">${t("Prix croissant", "Lowest price")}</option>
              </select></label>
          </div>
        </form>
        <p class="ui-small ui-muted" data-dmsg role="status"></p>
        <div class="px-cards" data-dlist></div>
        <p class="ui-small ui-muted">${t("Source :", "Source:")} <a class="ui-link" href="https://www.dealabs.com" target="_blank" rel="noopener noreferrer">Dealabs</a>. ${t("Le flux ne donne ni ancien prix ni remise.", "The feed gives no former price or discount.")}</p>
        <form class="ui-card px-box" data-aform>
          <b>${t("Alerte par mot-clé", "Keyword alert")}</b>
          <div class="px-row" style="align-items:end;margin-top:8px">
            <label class="ui-field" style="flex:1 1 180px"><span class="ui-label">${t("Mot-clé du titre", "Keyword in the title")}</span><input class="ui-input" name="kw" maxlength="120" required autocomplete="off"></label>
            <label class="ui-field" style="flex:1 1 140px"><span class="ui-label">${t("Prix maximum en euros", "Maximum price in euros")}</span><input class="ui-input" name="amax" type="number" inputmode="decimal" min="0.01" step="0.01" required></label>
            <button type="submit" class="ui-btn">${t("Créer l'alerte", "Create alert")}</button>
          </div>
          <p class="ui-small ui-muted" data-amsg role="status" style="margin:6px 0 0"></p>
        </form>
      </section>

      <div id="px-pan-compare" role="tabpanel" aria-labelledby="px-tab-compare" data-pan="compare">
      <form class="ui-card px-box" data-form role="search" style="margin-top:12px">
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
        <div data-list></div>
        <section class="ui-card px-box" data-product hidden style="margin-top:12px" aria-label="${t("Historique des relevés", "Recorded price history")}"></section>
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

      </div>

      <section data-watches hidden style="margin-top:20px">
        <h2 class="ui-h2">${t("Suivis et alertes", "Tracking and alerts")}</h2>
        <p class="ui-small ui-muted">${t("Vérifiés par la tâche planifiée. Une alerte arrive dans les notifications quand un produit passe sous ton seuil, ou quand un bon plan correspond à ton mot-clé.", "Checked by the scheduled task. An alert is sent to the notifications feed when a product drops below your threshold, or when a deal matches your keyword.")}</p>
        <p class="ui-small" data-wlmsg role="status"></p>
        <div class="ui-stack" data-wlist style="gap:8px"></div>
      </section>

      <details class="ui-card px-box" data-settings style="margin-top:20px;padding-top:4px;padding-bottom:4px">
        <summary>${t("Réglages", "Settings")}</summary>
        <fieldset style="border:0;padding:0;margin:0 0 8px">
          <legend class="ui-small ui-muted">${t("Boutiques interrogées à chaque recherche et à chaque vérification", "Shops queried by every search and every check")}</legend>
          <div class="px-grid" data-sources style="gap:0 16px"></div>
          <p class="ui-small ui-muted">${t("Les autres boutiques et les moteurs de recherche sont écartés : accès bloqué, interdit par le site ou non retenu.", "Other shops and search engines are left out: access blocked, forbidden by the site or not selected.")}</p>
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

  const offerTable = (rows) => {
    const table = mk("table", "ui-card px-tbl"), head = mk("thead"), hr = mk("tr"), body = mk("tbody");
    table.append(mk("caption", "px-sr", t("Offres triées", "Sorted offers")));
    [t("Boutique", "Shop"), t("Offre", "Offer"), t("Prix total", "Total price")].forEach((h) => { const th = mk("th", "ui-small", h); th.scope = "col"; hr.append(th); });
    head.append(hr);
    rows.forEach((x) => {
      const tr = mk("tr"), offer = mk("td"), price = mk("td");
      const url = safeUrl(x.url);
      if (url) { const a = mk("a", "ui-link", x.title); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.dataset.key = "o:" + url + x.title + x.price; offer.append(a); }
      else offer.append(mk("div", null, x.title));
      offer.append(tagRow(x));
      price.append(mk("b", null, eur(x.total)), mk("div", "ui-small ui-muted", shipText(x)));
      tr.append(mk("td", null, x.seller || x.source), offer, price);
      body.append(tr);
    });
    table.append(head, body);
    return table;
  };
  const shipText = (x) => x.shipping === 0 ? t("livraison gratuite", "free delivery")
    : known(x) ? t(`dont port ${eur(x.shipping)}`, `including shipping ${eur(x.shipping)}`) : t("port inconnu", "shipping unknown");
  const tagRow = (x) => {
    const tags = mk("div", "px-row");
    if ((x.condition || "neuf") !== "neuf") tags.append(badge(COND[x.condition] || x.condition, "ui-warning"));
    (x.flags || []).forEach((k) => tags.append(badge(FLAGS[k] || k, "ui-warning")));
    if (x.duplicates) tags.append(badge(t(`${x.duplicates} en double`, x.duplicates > 1 ? `${x.duplicates} duplicates` : "1 duplicate")));
    return tags;
  };
  const fillOffer = (a, x, label) => {
    const head = mk("div");
    if (label) head.append(mk("div", "ui-small ui-muted", label));
    head.append(mk("b", null, x.title), mk("div", "ui-small ui-muted", [x.seller || t("revendeur inconnu", "unknown seller"), x.source].join(" · ")));
    const price = mk("div", "px-price", eur(x.total));
    price.append(mk("div", "ui-small ui-muted", shipText(x)));
    const tags = tagRow(x);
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
    if (!query) return setEmpty(t("Cherche un produit", "Search for a product"), t("Écris le nom du produit puis appuie sur Entrée. Les offres sont classées par prix total, et tu peux suivre un produit pour être alerté d'une baisse. Essaie :", "Type a product name and press Enter. Offers are ranked by total price, and you can track a product to be alerted when it drops. Try:"), true);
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
    else list.replaceChildren(offerTable(c.slice(0, shown)));
    const more = $("[data-more]");
    more.hidden = c.length <= shown;
    more.textContent = t(`Voir plus d'offres (${c.length - shown} restantes)`, `Show more offers (${c.length - shown} left)`);
    $("[data-rerun]").hidden = running;
  });

  const day = (at) => new Date(at * 1000).toLocaleDateString(locale, { day: "2-digit", month: "2-digit", year: "numeric" });
  const svg = (tag, attrs) => { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); return e; };
  const chart = (points) => {
    const prices = points.map((p) => p[1]), min = Math.min(...prices), max = Math.max(...prices);
    const t0 = points[0][0], span = points[points.length - 1][0] - t0;
    const xy = points.map(([at, v]) => [span ? 6 + ((at - t0) / span) * 288 : 150, max > min ? 94 - ((v - min) / (max - min)) * 88 : 50]);
    const g = svg("svg", { viewBox: "0 0 300 100", class: "px-chart", role: "img", "aria-label": t(`Courbe des prix relevés, de ${eur(min)} à ${eur(max)}`, `Recorded prices, from ${eur(min)} to ${eur(max)}`) });
    g.append(svg("polyline", { points: xy.map((p) => p.join(",")).join(" "), fill: "none", stroke: "currentColor", "stroke-width": "2" }),
      ...xy.map(([cx, cy]) => svg("circle", { cx, cy, r: "2.5", fill: "currentColor" })));
    const axis = mk("div", "ui-small ui-muted", t(`Du ${day(t0)} au ${day(t0 + span)}, entre ${eur(min)} et ${eur(max)}.`, `From ${day(t0)} to ${day(t0 + span)}, between ${eur(min)} and ${eur(max)}.`));
    return [g, axis];
  };
  const loadProduct = async (g = gen) => {
    let p;
    try { p = await ctx.api("product?q=" + encodeURIComponent(query)); } catch (e) { return; }
    if (!alive || g !== gen || p.error) return;
    const box = $("[data-product]");
    box.hidden = false;
    const nodes = [mk("b", null, t("Historique des relevés (offres neuves)", "Recorded history (new offers)"))];
    if (!p.count) nodes.push(mk("p", "ui-small ui-muted", t("Aucun relevé enregistré pour ce produit.", "No recorded price for this product.")));
    else nodes.push(
      mk("p", null, t(`Plus bas relevé depuis le ${day(p.first_at)} : ${eur(p.low.total)}`, `Lowest recorded since ${day(p.first_at)}: ${eur(p.low.total)}`)),
      mk("p", "ui-small ui-muted", t(`Relevés depuis le ${day(p.first_at)} : ${p.count}`, `Records since ${day(p.first_at)}: ${p.count}`)),
      ...chart(p.history));
    box.replaceChildren(...nodes);
  };

  // Interrogation du résultat : 2 s, 6 s si l'onglet est caché, 3 échecs réseau tolérés
  const poll = async (id, g = ++gen, fails = 0) => {
    if (!alive) return;
    try {
      const r = await ctx.api("result?id=" + id);
      if (g !== gen || !alive) return;
      data = r; render();
      if (data.status === "running") timer = setTimeout(() => poll(id, g), document.hidden ? 6000 : 2000);
      else loadProduct(g);
    } catch (e) {
      if (g !== gen || !alive) return;
      console.error("[prix]", e);
      if (fails < 3) timer = setTimeout(() => poll(id, g, fails + 1), 3000);
      else { $("[data-progress]").hidden = true; setEmpty(t("Erreur de connexion", "Connection error"), String(e?.message || e)); }
    }
  };
  const show = (q) => { clearTimeout(timer); gen++; query = q; data = null; off = new Set(); shown = PAGE; notice = ""; form.q.value = q; wform.hidden = true; live(""); $("[data-err]").textContent = ""; $("[data-product]").hidden = true; render(); };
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
    const deal = w.kind === "deal";
    const b = button("ui-ghost", w.query, () => { if (deal) { showTab("deals"); return; } showTab("compare"); start(w.query); form.scrollIntoView({ block: "nearest" }); });
    b.style.cssText = "flex:1 1 160px;justify-content:flex-start;text-align:left";
    b.dataset.key = "wq:" + w.id;
    b.setAttribute("aria-label", (deal ? t("Voir les bons plans : ", "See deals: ") : t("Chercher maintenant : ", "Search now: ")) + w.query);
    const pause = button("ui-outline", w.paused ? t("Reprendre", "Resume") : t("Mettre en pause", "Pause"),
      () => send({ id: w.id, paused: !w.paused }, w.paused ? t("Surveillance reprise.", "Tracking resumed.") : t("Surveillance en pause.", "Tracking paused.")));
    pause.dataset.key = "wp:" + w.id;
    pause.setAttribute("aria-label", `${pause.textContent} : ${w.query}`);
    const del = button("ui-outline", t("Supprimer", "Delete"), () => {
      if (window.confirm(t(`Supprimer la surveillance de « ${w.query} » et son historique ?`, `Delete tracking of “${w.query}” and its history?`))) send({ delete: w.id }, t("Surveillance supprimée.", "Tracking deleted."));
    });
    del.setAttribute("aria-label", t("Supprimer la surveillance : ", "Delete tracking: ") + w.query);
    head.append(badge(deal ? t("Bon plan", "Deal") : t("Prix", "Price")), b, ...(w.paused ? [badge(t("En pause", "Paused"), "ui-warning")] : []), pause, del);

    const lb = w.last_best;
    const last = lb ? t(`Dernier relevé : ${eur(lb.total)} chez ${lb.seller || lb.source}`, `Last check: ${eur(lb.total)} at ${lb.seller || lb.source}`) + (!deal && lb.shipping_known === false ? t(" (port inconnu)", " (shipping unknown)") : "") : deal && w.last_check ? t("Aucune offre correspondante au dernier passage", "No matching deal at the last check") : t("Pas encore vérifié", "Not checked yet");
    const info = mk("div", "ui-small ui-muted", deal ? `${t("Prix maximum", "Maximum price")} ${eur(w.threshold)} · ${last}` : `${t("Seuil", "Threshold")} ${eur(w.threshold)} · ${condName(w.condition)} · ${last}`);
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
    ef.append(field(t("Seuil en euros", "Threshold in euros"), thr), ...(deal ? [] : [field(t("État du produit", "Product condition"), sel)]), ok);
    ef.addEventListener("submit", (e) => { e.preventDefault(); send({ id: w.id, threshold: thr.value, condition: sel.value }, t("Surveillance modifiée.", "Tracking updated.")); });
    edit.append(ef);

    const points = (w.history || []).slice(-60).reverse();
    const hist = foldout("wh:" + w.id, t(`Historique (relevés : ${points.length})`, `History (checks: ${points.length})`));
    if (points.length) {
      const ul = mk("ul", "px-hlist ui-small"); ul.tabIndex = 0; ul.setAttribute("aria-label", t("Historique des prix", "Price history"));
      points.forEach(([at, total]) => ul.append(mk("li", null, `${new Date(at * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" })} : ${eur(total)}`)));
      hist.append(ul);
    } else hist.append(mk("p", "ui-small ui-muted", t("Aucun relevé pour le moment.", "No check yet.")));

    card.append(head, info, edit, ...(deal ? [] : [hist]));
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

  const dform = $("[data-dform]"), aform = $("[data-aform]");
  let dseq = 0;
  const fill = (select, all, values) => {
    const cur = select.value;
    select.replaceChildren(...[["", all], ...values.map((v) => [v, v])].map(([v, label]) => { const o = mk("option", null, label); o.value = v; return o; }));
    select.value = values.includes(cur) ? cur : "";
  };
  const dealCard = (x) => {
    const card = mk("article", "ui-card px-deal");
    const img = safeUrl(x.image);
    if (img) { const i = mk("img"); Object.assign(i, { src: img, alt: "", loading: "lazy", referrerPolicy: "no-referrer" }); i.onerror = () => i.remove(); card.append(i); }
    card.append(mk("b", null, x.title),
      mk("div", "px-price", x.price == null ? t("prix non indiqué", "price not given") : eur(x.price)),
      mk("div", "ui-small ui-muted", [x.shop || t("boutique non indiquée", "shop not given"), x.date ? new Date(x.date * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" }) : ""].filter(Boolean).join(" · ")));
    const url = safeUrl(x.link);
    if (url) { const a = mk("a", "ui-link", t("Voir l'offre sur Dealabs", "View the deal on Dealabs")); a.href = url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.setAttribute("aria-label", `${a.textContent} : ${x.title}`); card.append(a); }
    return card;
  };
  const loadDeals = async () => {
    const n = ++dseq, msg = $("[data-dmsg]");
    if (!$("[data-dlist]").childElementCount) msg.textContent = t("Chargement des bons plans…", "Loading deals…");
    const q = new URLSearchParams({ shop: dform.shop.value, category: dform.category.value, max_price: dform.max.value, sort: dform.dsort.value });
    let r;
    try { r = await ctx.api("deals?" + q); } catch (e) { r = { error: "network" }; }
    if (!alive || n !== dseq) return;
    if (!r.deals) { msg.textContent = t("Impossible de charger les bons plans.", "Could not load the deals."); return; }
    fill(dform.shop, t("Toutes les boutiques", "All shops"), r.shops);
    fill(dform.category, t("Toutes les catégories", "All categories"), r.categories);
    $("[data-dlist]").replaceChildren(...r.deals.map(dealCard));
    const when = r.fetched ? new Date(r.fetched * 1000).toLocaleString(locale, { dateStyle: "short", timeStyle: "short" }) : "";
    let text = !r.total ? t("Aucun bon plan disponible pour le moment.", "No deal available for now.")
      : t(`Offres affichées : ${r.deals.length} sur ${r.total}. Flux lu le ${when}.`, `Deals shown: ${r.deals.length} of ${r.total}. Feed read on ${when}.`);
    if (r.error) text += " " + t("Dealabs ne répond pas, nouvel essai dans 30 minutes au plus tôt.", "Dealabs is not answering, next attempt in 30 minutes at the earliest.");
    msg.textContent = text;
  };
  const showTab = (name) => {
    el.querySelectorAll("[data-tab]").forEach((b) => {
      const on = b.dataset.tab === name;
      b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1;
      b.classList.toggle("ui-outline", !on);
    });
    el.querySelectorAll("[data-pan]").forEach((p) => { p.hidden = p.dataset.pan !== name; });
    try { localStorage.setItem("prix.tab", name); } catch (_) {}
    if (name === "deals") loadDeals();
  };
  el.querySelectorAll("[data-tab]").forEach((b) => {
    b.addEventListener("click", () => showTab(b.dataset.tab));
    b.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      const name = b.dataset.tab === "deals" ? "compare" : "deals";
      showTab(name); $(`[data-tab=${name}]`).focus();
    });
  });
  dform.addEventListener("change", loadDeals);
  dform.addEventListener("submit", (e) => { e.preventDefault(); loadDeals(); });
  aform.addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await watchRequest({ kind: "deal", query: aform.kw.value, threshold: aform.amax.value });
    if (!alive) return;
    $("[data-amsg]").textContent = r.error ? errText(r) : t("Alerte enregistrée.", "Alert saved.");
    if (!r.error) { aform.reset(); renderWatches(r.watches); }
  });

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
    if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !$("[data-pan=compare]").hidden) { e.preventDefault(); form.q.focus(); }
    else if (e.key === "Escape" && document.activeElement === form.q) form.q.value = "";
  };
  document.addEventListener("keydown", onKey);
  $("[data-more]").addEventListener("click", () => { shown += PAGE; render(); });
  $("[data-rerun]").addEventListener("click", () => query && start(query, true));
  $("[data-reset]").addEventListener("click", () => { apply(DEFAULTS); shown = PAGE; save(); render(); });
  for (const i of Object.values(F)) {
    i.addEventListener(i === F.q ? "input" : "change", () => { if (i === F.cond) want = i.value; shown = PAGE; save(); render(); });
  }
  let tab = "deals";
  try { if (localStorage.getItem("prix.tab") === "compare") tab = "compare"; } catch (_) {}
  render(); loadSources(); loadHist(); loadWatches(); showTab(tab);
  return () => { alive = false; clearTimeout(timer); gen++; document.removeEventListener("keydown", onKey); };
}
