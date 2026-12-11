/* SHOPPING-YUK Interactive Storefront Client */

const state = {
  visitorid: null,
  model: "hybrid",
  alpha: 0.3,
  weight_scheme: "W1",
  root_categoryid: null,
  query: "",
  available_only: true,
  sort_by: "popular",
  page: 1,
  total_pages: 1,
  session_events: [],
  cart: [], // [{ item, qty }]
  rec_clicks: 0,
  total_clicks: 0,
  departments: [],
  demo_visitors: [],
};

const fmtIDR = (n) =>
  "Rp " + Number(n || 0).toLocaleString("id-ID");

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.remove("show"), 2600);
}

function buildProductCard(item, { isRec = false, featured = false } = {}) {
  const card = document.createElement("article");
  card.className = `product-card${featured ? " featured-aloe" : ""}`;

  const topLeftBadge = isRec
    ? item.is_fallback
      ? `<span class="pill-tag pill-tag-shade visual-badge-top">Popularity #${item.rank}</span>`
      : `<span class="pill-tag pill-tag-mint visual-badge-top">${featured ? "Top Match · " : ""}#${item.rank} · ${item.score.toFixed(2)}</span>`
    : item.pop_rank !== null && item.pop_rank < 50
      ? `<span class="pill-tag pill-tag-shade visual-badge-top">Popular</span>`
      : "";

  const stockBadge = item.available
    ? `<span class="pill-tag pill-tag-mint visual-badge-right">In stock</span>`
    : `<span class="pill-tag pill-tag-shade visual-badge-right">Out of stock</span>`;

  const scoreHtml = isRec
    ? `<div class="score-breakdown mono">
         <span>CF ${item.cf_score.toFixed(2)}</span>
         <span>·</span>
         <span>CBF ${item.cbf_score.toFixed(2)}</span>
         <span>·</span>
         <span>${item.is_fallback ? "Fallback" : item.source.toUpperCase()}</span>
       </div>`
    : "";

  card.innerHTML = `
    <div>
      <div class="product-visual" data-action="detail">
        ${topLeftBadge}
        ${stockBadge}
        ${window.renderProductVisual(item)}
        <span class="visual-series-tag mono">${item.series}</span>
      </div>
      <div style="margin-top: 12px;">
        <div class="product-dept">${item.department}</div>
        <div class="product-title" data-action="detail">${item.title}</div>
        <div class="product-meta-line mono">
          <span>ID #${item.itemid}</span>
          <span>Cat ${item.categoryid ?? "—"}</span>
        </div>
        <div class="product-price">${fmtIDR(item.price_idr)}</div>
      </div>
    </div>
    <div>
      ${scoreHtml}
      <div class="card-actions" style="margin-top: 12px;">
        <button type="button" class="btn btn-outline-on-light btn-sm" data-action="view">View</button>
        <button type="button" class="btn btn-primary-pill btn-sm" data-action="cart">Add to Cart</button>
        ${!isRec ? `<button type="button" class="btn btn-aloe-pill btn-sm" data-action="buy">Buy</button>` : ""}
      </div>
    </div>
  `;

  const source = isRec ? "recommendation" : "catalog";
  card.querySelectorAll('[data-action="detail"]').forEach((el) => {
    el.addEventListener("click", () => {
      logInteraction(item, "view", source);
      openItemModal(item.item_idx);
    });
  });
  card.querySelector('[data-action="view"]').addEventListener("click", () => {
    logInteraction(item, "view", source);
    openItemModal(item.item_idx);
  });
  card.querySelector('[data-action="cart"]').addEventListener("click", () => {
    addToCart(item);
    logInteraction(item, "addtocart", source);
  });
  const buyBtn = card.querySelector('[data-action="buy"]');
  if (buyBtn) {
    buyBtn.addEventListener("click", () => {
      logInteraction(item, "transaction", source);
      showToast(`Purchased ${item.title} (#${item.itemid}) — recommendations updated!`);
    });
  }

  return card;
}

/* ============================================================
   API CALLS
   ============================================================ */
async function bootstrap() {
  const res = await fetch("/api/bootstrap");
  const data = await res.json();

  state.departments = data.departments || [];
  state.demo_visitors = data.demo_visitors || [];

  document.getElementById("heroCatalogCount").textContent =
    Number(data.stats.catalog_items).toLocaleString("en-US");

  // Populate Persona dropdown
  const pSelect = document.getElementById("personaSelect");
  state.demo_visitors.forEach((v) => {
    const opt = document.createElement("option");
    opt.value = String(v.visitorid);
    opt.textContent = `Visitor #${v.visitorid} (${v.items} items · ${v.txs} tx · ${v.carts} cart)`;
    pSelect.appendChild(opt);
  });

  // Populate Department pills
  const deptStrip = document.getElementById("deptStrip");
  deptStrip.innerHTML = "";
  const allBtn = document.createElement("button");
  allBtn.type = "button";
  allBtn.className = "dept-pill active";
  allBtn.textContent = "All Departments";
  allBtn.addEventListener("click", () => selectDepartment(null, allBtn));
  deptStrip.appendChild(allBtn);

  state.departments.forEach((d) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "dept-pill";
    btn.textContent = `${d.name} (${d.item_count.toLocaleString("en-US")})`;
    btn.addEventListener("click", () => selectDepartment(d.root_categoryid, btn));
    deptStrip.appendChild(btn);
  });

  await Promise.all([loadCatalog(), loadRecommendations()]);
}

function selectDepartment(rootId, btnEl) {
  state.root_categoryid = rootId;
  state.page = 1;
  document.querySelectorAll(".dept-pill").forEach((b) => b.classList.remove("active"));
  btnEl.classList.add("active");
  loadCatalog();
}

async function loadCatalog() {
  const params = new URLSearchParams({
    q: state.query,
    available_only: String(state.available_only),
    sort_by: state.sort_by,
    page: String(state.page),
    page_size: "12",
  });
  if (state.root_categoryid !== null) {
    params.set("root_categoryid", String(state.root_categoryid));
  }

  const res = await fetch(`/api/catalog?${params.toString()}`);
  const data = await res.json();
  state.total_pages = data.total_pages;

  document.getElementById("catalogCountLabel").textContent =
    `${data.total.toLocaleString("en-US")} items matching filters · Page ${data.page} of ${data.total_pages}`;
  document.getElementById("pageIndicator").textContent = `Page ${data.page} / ${data.total_pages}`;
  document.getElementById("prevPageBtn").disabled = data.page <= 1;
  document.getElementById("nextPageBtn").disabled = data.page >= data.total_pages;

  const grid = document.getElementById("catalogGrid");
  grid.innerHTML = "";
  if (!data.items.length) {
    grid.innerHTML = `<div class="empty-state" style="grid-column: 1 / -1;">Tidak ada item yang cocok dengan filter ini.</div>`;
    return;
  }
  data.items.forEach((item) => grid.appendChild(buildProductCard(item, { isRec: false })));
}

async function loadRecommendations() {
  const payload = {
    visitorid: state.visitorid,
    session_events: state.session_events.map((e) => ({
      item_idx: e.item_idx,
      itemid: e.itemid,
      event: e.event,
    })),
    model: state.model,
    alpha: state.alpha,
    weight_scheme: state.weight_scheme,
    top_k: 8,
  };

  const res = await fetch("/api/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  const meta = data.meta;

  // Update telemetry & hero
  document.getElementById("latencyTag").textContent = `${meta.latency_ms} ms`;
  document.getElementById("heroLatency").textContent = `${meta.latency_ms} ms`;
  document.getElementById("recProfileTag").textContent = `Profile: ${meta.active_profile_items} items`;
  document.getElementById("heroModelLabel").textContent =
    `${meta.model.toUpperCase()} · ${meta.weight_scheme}`;

  const stateTag = document.getElementById("stateTag");
  const heroStatus = document.getElementById("heroStatusTag");
  const recSub = document.getElementById("recSubtitle");

  if (meta.is_cold_start) {
    stateTag.textContent = "Cold-Start (Popularity Fallback)";
    stateTag.className = "pill-tag pill-tag-shade";
    heroStatus.textContent = "COLD-START";
    recSub.textContent =
      "Belum ada interaksi sesi — menampilkan item paling populer sebagai fallback. Klik View, Add to Cart, atau Buy di katalog untuk melihat personalisasi real-time.";
  } else {
    stateTag.textContent = `Warm-Start · ${meta.model.toUpperCase()} (α=${meta.alpha.toFixed(2)})`;
    stateTag.className = "pill-tag pill-tag-mint";
    heroStatus.textContent = "PERSONALIZED LIVE";
    recSub.textContent =
      `Dihitung real-time dalam ${meta.latency_ms} ms berdasarkan ${meta.active_profile_items} item interaksi (${meta.fallback_count} fallback).`;
  }

  // Animate hero signal bars subtly from top scores
  const bars = document.querySelectorAll("#heroBars .cinematic-bar");
  data.recommendations.slice(0, bars.length).forEach((rec, i) => {
    const h = rec.is_fallback ? 28 + ((i * 17) % 45) : Math.max(22, Math.round(rec.score * 96));
    bars[i].style.height = `${h}%`;
    bars[i].classList.toggle("active", i === 0 && !rec.is_fallback);
  });

  // Render Recommendation Cards
  const grid = document.getElementById("recGrid");
  grid.innerHTML = "";
  data.recommendations.forEach((item, idx) => {
    grid.appendChild(
      buildProductCard(item, {
        isRec: true,
        featured: idx === 0 && !item.is_fallback,
      })
    );
  });
}

async function loadVisitorHistory(vid) {
  const container = document.getElementById("visitorHistoryList");
  const sub = document.getElementById("historySubtitle");

  if (vid === null) {
    sub.textContent = "Pilih Existing Visitor di Engine Lab untuk melihat riwayat training Retailrocket miliknya.";
    container.innerHTML = `<div class="empty-state">Mode Guest aktif (0 riwayat training).</div>`;
    return;
  }

  const res = await fetch(`/api/visitor/${vid}/history`);
  const data = await res.json();
  sub.textContent = `Visitor #${vid} memiliki ${data.total_history_items} item unik pada periode training (menampilkan Top 12 teraktif).`;

  if (!data.items.length) {
    container.innerHTML = `<div class="empty-state">Tidak ada riwayat item.</div>`;
    return;
  }

  container.className = "";
  container.innerHTML = `
    <div style="display:flex; flex-direction:column; gap:8px;">
      ${data.items
        .map(
          (it) => `
        <div class="cart-item-row" style="padding:10px 12px;">
          <div>
            <div style="font-weight:500; font-size:14px;">${it.title}</div>
            <div class="mono" style="font-size:12px; color:#71717a;">ID #${it.itemid} · ${it.department}</div>
          </div>
          <span class="pill-tag pill-tag-shade mono">V:${it.view_count} C:${it.addtocart_count} T:${it.transaction_count}</span>
        </div>`
        )
        .join("")}
    </div>
  `;
}

async function openItemModal(itemIdx) {
  const overlay = document.getElementById("itemModalOverlay");
  const content = document.getElementById("modalContent");
  content.innerHTML = `<div class="empty-state">Memuat detail &amp; item serupa...</div>`;
  overlay.classList.add("open");

  const res = await fetch(`/api/item/${itemIdx}?weight_scheme=${encodeURIComponent(state.weight_scheme)}`);
  const data = await res.json();
  const it = data.item;

  document.getElementById("modalDept").textContent = it.department;
  document.getElementById("modalTitle").textContent = it.title;

  content.innerHTML = `
    <div style="display:grid; grid-template-columns: 0.9fr 1.1fr; gap:24px; align-items:center; margin-bottom:28px;">
      <div class="product-visual" style="height:220px; cursor:default;">
        ${window.renderProductVisual(it)}
      </div>
      <div>
        <div style="font-size:28px; font-weight:500; margin-bottom:10px;">${fmtIDR(it.price_idr)}</div>
        <div class="mono" style="font-size:13px; color:#52525b; display:grid; gap:6px; margin-bottom:20px;">
          <div>Retailrocket Item ID: <strong>#${it.itemid}</strong></div>
          <div>Category ID: <strong>${it.categoryid ?? "N/A"}</strong> · Root: <strong>${it.root_categoryid ?? "N/A"}</strong></div>
          <div>Availability: <strong>${it.available ? "Available (1)" : "Unavailable (0)"}</strong></div>
          <div>Series Code: <strong>${it.series}</strong></div>
        </div>
        <div style="display:flex; gap:10px; flex-wrap:wrap;">
          <button type="button" class="btn btn-primary-pill" id="modalAddCartBtn">Add to Cart</button>
          <button type="button" class="btn btn-aloe-pill" id="modalBuyNowBtn">Buy Now</button>
        </div>
      </div>
    </div>
    <div>
      <p class="eyebrow-light">SIMILAR ITEMS · HYBRID (α = 0.30)</p>
      <div class="similar-grid" id="modalSimilarGrid"></div>
    </div>
  `;

  document.getElementById("modalAddCartBtn").addEventListener("click", () => {
    addToCart(it);
    logInteraction(it, "addtocart", "modal");
    overlay.classList.remove("open");
  });
  document.getElementById("modalBuyNowBtn").addEventListener("click", () => {
    logInteraction(it, "transaction", "modal");
    showToast(`Purchased ${it.title} (#${it.itemid})!`);
    overlay.classList.remove("open");
  });

  const simGrid = document.getElementById("modalSimilarGrid");
  data.similar.forEach((sim) => {
    const row = document.createElement("div");
    row.className = "cart-item-row";
    row.innerHTML = `
      <div>
        <div style="font-weight:500; font-size:14px;">${sim.title}</div>
        <div class="mono" style="font-size:12px; color:#71717a;">ID #${sim.itemid} · Score ${sim.score.toFixed(2)}</div>
        <div style="font-size:13px; font-weight:600; margin-top:2px;">${fmtIDR(sim.price_idr)}</div>
      </div>
      <button type="button" class="btn btn-outline-on-light btn-sm">Add</button>
    `;
    row.querySelector("button").addEventListener("click", () => {
      addToCart(sim);
      logInteraction(sim, "addtocart", "recommendation");
    });
    simGrid.appendChild(row);
  });
}

/* ============================================================
   INTERACTIONS & CART
   ============================================================ */
function logInteraction(item, eventType, source) {
  const now = new Date();
  const ts = now.toTimeString().slice(0, 8);
  state.session_events.unshift({
    time: ts,
    event: eventType,
    item_idx: item.item_idx,
    itemid: item.itemid,
    title: item.title,
    source,
  });

  state.total_clicks += 1;
  if (source === "recommendation") {
    state.rec_clicks += 1;
  }

  renderEventLog();
  updateCTRBadge();
  loadRecommendations();
}

function updateCTRBadge() {
  const pct = state.total_clicks > 0 ? Math.round((state.rec_clicks / state.total_clicks) * 100) : 0;
  document.getElementById("ctrTag").textContent =
    `Rec Clicks: ${state.rec_clicks}/${state.total_clicks} (${pct}%)`;
}

function renderEventLog() {
  const tbody = document.getElementById("eventLogBody");
  if (!state.session_events.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="empty-state">Belum ada event sesi. Klik View, Add to Cart, atau Buy pada produk mana pun.</td></tr>`;
    return;
  }
  tbody.innerHTML = state.session_events
    .slice(0, 15)
    .map((ev) => {
      const tagClass =
        ev.event === "transaction"
          ? "pill-tag-mint"
          : ev.event === "addtocart"
            ? "pill-tag-dark"
            : "pill-tag-shade";
      return `
        <tr>
          <td class="mono">${ev.time}</td>
          <td><span class="pill-tag ${tagClass}">${ev.event}</span></td>
          <td>${ev.title} <span class="mono" style="color:#71717a;">#${ev.itemid}</span></td>
          <td class="mono" style="color:#52525b;">${ev.source}</td>
        </tr>
      `;
    })
    .join("");
}

function addToCart(item) {
  const existing = state.cart.find((c) => c.item.item_idx === item.item_idx);
  if (existing) {
    existing.qty += 1;
  } else {
    state.cart.push({ item, qty: 1 });
  }
  renderCart();
  showToast(`Added "${item.title}" to cart — recommendations updated!`);
}

function renderCart() {
  const count = state.cart.reduce((acc, c) => acc + c.qty, 0);
  const subtotal = state.cart.reduce((acc, c) => acc + c.item.price_idr * c.qty, 0);

  document.getElementById("cartBadge").textContent = String(count);
  document.getElementById("cartSubtotal").textContent = fmtIDR(subtotal);
  document.getElementById("checkoutBtn").disabled = count === 0;

  const body = document.getElementById("cartBody");
  if (!state.cart.length) {
    body.innerHTML = `<div class="empty-state">Keranjang masih kosong.</div>`;
    return;
  }

  body.innerHTML = "";
  state.cart.forEach((entry, idx) => {
    const row = document.createElement("div");
    row.className = "cart-item-row";
    row.innerHTML = `
      <div>
        <div style="font-weight:500;">${entry.item.title}</div>
        <div class="mono" style="font-size:12px; color:#71717a;">ID #${entry.item.itemid} · Qty ${entry.qty}</div>
        <div style="font-weight:600; font-size:14px; margin-top:4px;">${fmtIDR(entry.item.price_idr * entry.qty)}</div>
      </div>
      <button type="button" class="btn btn-outline-on-light btn-sm">Remove</button>
    `;
    row.querySelector("button").addEventListener("click", () => {
      state.cart.splice(idx, 1);
      renderCart();
    });
    body.appendChild(row);
  });
}

function checkoutCart() {
  if (!state.cart.length) return;
  const count = state.cart.length;
  state.cart.forEach((entry) => {
    const now = new Date().toTimeString().slice(0, 8);
    state.session_events.unshift({
      time: now,
      event: "transaction",
      item_idx: entry.item.item_idx,
      itemid: entry.item.itemid,
      title: entry.item.title,
      source: "checkout",
    });
  });
  state.cart = [];
  renderCart();
  renderEventLog();
  loadRecommendations();
  document.getElementById("cartDrawerOverlay").classList.remove("open");
  showToast(`Checkout complete (${count} items logged as transactions) — recommendations refreshed!`);
}

/* ============================================================
   EVENT LISTENERS
   ============================================================ */
document.getElementById("personaSelect").addEventListener("change", (e) => {
  const val = e.target.value;
  state.visitorid = val === "guest" ? null : Number(val);
  document.getElementById("navPersonaPill").textContent =
    state.visitorid === null ? "Guest Mode" : `Visitor #${state.visitorid}`;
  loadVisitorHistory(state.visitorid);
  loadRecommendations();
});

document.getElementById("modelSelect").addEventListener("change", (e) => {
  state.model = e.target.value;
  document.getElementById("alphaSlider").disabled = state.model !== "hybrid";
  loadRecommendations();
});

document.getElementById("weightSelect").addEventListener("change", (e) => {
  state.weight_scheme = e.target.value;
  loadRecommendations();
});

document.getElementById("alphaSlider").addEventListener("input", (e) => {
  state.alpha = Number(e.target.value);
  document.getElementById("alphaValue").textContent = state.alpha.toFixed(2);
});

document.getElementById("alphaSlider").addEventListener("change", () => {
  loadRecommendations();
});

document.getElementById("resetSessionBtn").addEventListener("click", () => {
  state.session_events = [];
  state.cart = [];
  state.rec_clicks = 0;
  state.total_clicks = 0;
  renderCart();
  renderEventLog();
  updateCTRBadge();
  loadRecommendations();
  showToast("Session reset.");
});

document.getElementById("refreshRecBtn").addEventListener("click", loadRecommendations);

let searchTimer = null;
document.getElementById("searchInput").addEventListener("input", (e) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    state.query = e.target.value;
    state.page = 1;
    loadCatalog();
  }, 220);
});

document.getElementById("sortSelect").addEventListener("change", (e) => {
  state.sort_by = e.target.value;
  state.page = 1;
  loadCatalog();
});

document.getElementById("availOnlyCheck").addEventListener("change", (e) => {
  state.available_only = e.target.checked;
  state.page = 1;
  loadCatalog();
});

document.getElementById("prevPageBtn").addEventListener("click", () => {
  if (state.page > 1) {
    state.page -= 1;
    loadCatalog();
  }
});

document.getElementById("nextPageBtn").addEventListener("click", () => {
  if (state.page < state.total_pages) {
    state.page += 1;
    loadCatalog();
  }
});

// Cart Drawer & Modal
document.getElementById("openCartBtn").addEventListener("click", () => {
  document.getElementById("cartDrawerOverlay").classList.add("open");
});
document.getElementById("closeCartBtn").addEventListener("click", () => {
  document.getElementById("cartDrawerOverlay").classList.remove("open");
});
document.getElementById("cartDrawerOverlay").addEventListener("click", (e) => {
  if (e.target.id === "cartDrawerOverlay") e.currentTarget.classList.remove("open");
});
document.getElementById("checkoutBtn").addEventListener("click", checkoutCart);

document.getElementById("closeModalBtn").addEventListener("click", () => {
  document.getElementById("itemModalOverlay").classList.remove("open");
});
document.getElementById("itemModalOverlay").addEventListener("click", (e) => {
  if (e.target.id === "itemModalOverlay") e.currentTarget.classList.remove("open");
});

bootstrap();
