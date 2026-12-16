const PAGE_SIZE = 12;
const FILTERS_DEFAULT = { search: '', category: '', type: '', min: '', max: '', ordering: '-created_at' };

const $ = (id) => document.getElementById(id);
const esc = (v) => TechHubAPI.escapeHtml(v);

let filters = { ...FILTERS_DEFAULT };
let currentPage = 1;
let requestNo = 0;
let itemsCache = {};
let cart = readCart();

function readCart() {
  try {
    const saved = JSON.parse(localStorage.getItem('techhub_cart') || '[]');
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

document.addEventListener('DOMContentLoaded', () => {
  TechHubAPI.renderNavbarAuth('navbar-auth');
  setupHero();
  setupPath();
  bindFilters();
  bindCatalog();
  bindCart();
  renderCart(true);
  loadCategories();
  detectServices();
  loadCatalog();
});

// ---------- Hero ----------
function setupHero() {
  const hero = $('hero');
  const stage = $('hero-stage');
  const bar = $('bar');
  const pose = {};

  const fit = () => {
    const w = stage.clientWidth;
    const h = stage.clientHeight;
    const phone = w < 480;
    const rz = phone ? -25 : -36;
    const rad = (-rz * Math.PI) / 180;
    const wide = 230 * Math.cos(rad) + 470 * Math.sin(rad);
    const tag = window.innerWidth > 1020 ? 250 : 124;
    const k = Math.max(w < 320 ? 0.5 : 0.6, Math.min(1.12, (w - tag) / wide, h / 610));
    const free = w - tag - wide * k;
    const x = free > 0 ? -tag / 2 : w / 2 - tag - (wide * k) / 2;
    Object.assign(pose, { k: k.toFixed(3), rz, x: `${x.toFixed(0)}px` });
    return pose;
  };

  const device = UI.mountDevice(stage, fit());
  let mx = 0;
  let my = 0;
  const update = () => {
    // Pastga aylantirilganda telefon qayta yig'iladi va ekrani yonadi
    const p = Math.min(1, Math.max(0, (window.scrollY - 40) / (hero.offsetHeight * 0.62)));
    device.aim({ s: UI.calm ? 1 : 1 - p, rx: 56 - p * 14 + my * -7, rz: pose.rz + p * 12 + mx * 12 });
  };

  setTimeout(update, UI.calm ? 0 : 450);
  window.addEventListener('scroll', () => { if (window.scrollY < hero.offsetHeight + 80) update(); }, { passive: true });
  window.addEventListener('resize', () => { device.place(fit()); update(); });
  if (window.matchMedia('(hover: hover)').matches) {
    hero.addEventListener('pointermove', (e) => {
      const r = hero.getBoundingClientRect();
      mx = (e.clientX - r.left) / r.width - 0.5;
      my = (e.clientY - r.top) / r.height - 0.5;
      update();
    });
    hero.addEventListener('pointerleave', () => { mx = 0; my = 0; update(); });
  }

  new IntersectionObserver(
    ([e]) => bar.classList.toggle('bar--mat', e.isIntersecting),
    { rootMargin: `-${bar.offsetHeight}px 0px 0px 0px` }
  ).observe(hero);
}

// ---------- Buyurtma yo'li (aylantirganda to'ladi) ----------
function setupPath() {
  const path = $('path-steps');
  const steps = [...path.children];
  path.querySelectorAll('[data-icon]').forEach((n) => { n.innerHTML = UI.icon(n.dataset.icon); });

  const update = () => {
    const r = path.getBoundingClientRect();
    const vh = window.innerHeight;
    if (r.top > vh || r.bottom < 0) return;
    const p = UI.calm ? 1 : Math.min(1, Math.max(0, (vh * 0.82 - r.top) / (r.height * 0.6 + vh * 0.3)));
    path.style.setProperty('--p', p.toFixed(3));
    steps.forEach((li, i) => li.classList.toggle('on', p >= i / 3 - 0.01 && p > 0));
  };
  window.addEventListener('scroll', update, { passive: true });
  window.addEventListener('resize', update);
  update();
}

// ---------- Filtrlar ----------
function bindFilters() {
  let timer;
  $('filter-search').addEventListener('input', (e) => {
    clearTimeout(timer);
    timer = setTimeout(() => setFilter({ search: e.target.value.trim() }), 320);
  });
  $('search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    clearTimeout(timer);
    setFilter({ search: $('filter-search').value.trim() });
  });
  $('filter-ordering').addEventListener('change', (e) => setFilter({ ordering: e.target.value }));
  $('filter-type').addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (btn) setFilter({ type: btn.dataset.type });
  });
  $('filter-category').addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    setFilter({ category: btn.dataset.category });
    btn.scrollIntoView({ behavior: UI.calm ? 'auto' : 'smooth', inline: 'center', block: 'nearest' });
  });

  const pop = $('price-pop');
  $('price-form').addEventListener('submit', (e) => {
    e.preventDefault();
    setFilter({ min: $('filter-min-price').value.trim(), max: $('filter-max-price').value.trim() });
    pop.open = false;
  });
  $('price-form').addEventListener('reset', () => {
    setFilter({ min: '', max: '' });
    pop.open = false;
  });
  document.addEventListener('click', (e) => { if (pop.open && !pop.contains(e.target)) pop.open = false; });
  pop.addEventListener('keydown', (e) => { if (e.key === 'Escape') { pop.open = false; pop.querySelector('summary').focus(); } });

  $('hero-service').addEventListener('click', () => setFilter({ ...FILTERS_DEFAULT, type: 'service' }));
}

function setFilter(next) {
  filters = { ...filters, ...next };
  syncFilterUi();
  loadCatalog();
}

function resetFilters() {
  $('price-form').querySelectorAll('input').forEach((i) => { i.value = ''; });
  setFilter({ ...FILTERS_DEFAULT });
}

function syncFilterUi() {
  if ($('filter-search').value.trim() !== filters.search) $('filter-search').value = filters.search;
  $('filter-ordering').value = filters.ordering;
  [...$('filter-type').children].forEach((b, i) => {
    const on = b.dataset.type === filters.type;
    b.setAttribute('aria-pressed', on);
    if (on) $('filter-type').style.setProperty('--i', i);
  });
  [...$('filter-category').children].forEach((b) => b.setAttribute('aria-pressed', b.dataset.category === String(filters.category)));
  const { min, max } = filters;
  const short = (n) => TechHubAPI.formatPrice(n).replace(/\s*so‘m$/, '');
  $('price-pop').classList.toggle('is-set', Boolean(min || max));
  $('price-label').textContent = min && max ? `${short(min)} – ${short(max)}` : min ? `${short(min)} dan` : max ? `${short(max)} gacha` : 'Narx';
}

async function loadCategories() {
  try {
    const res = await TechHubAPI.request('/menu/categories/?is_active=true', { method: 'GET' });
    if (!res.ok) return;
    const categories = (await res.json()).filter((c) => c.items_count > 0);
    if (categories.length < 2) return;
    $('filter-category').innerHTML =
      '<button type="button" class="chip chip--text" data-category="" aria-pressed="true">Hammasi</button>' +
      categories
        .map((c) => `<button type="button" class="chip" data-category="${c.id}" aria-pressed="false">${UI.art(UI.kindOf({ category_name: c.name }))}${esc(c.name)} <span>${c.items_count}</span></button>`)
        .join('');
    $('filter-category').hidden = false;
    syncFilterUi();
  } catch {
    // Kategoriyalar yuklanmasa ham katalog ishlayveradi
  }
}

// Ta'mirlash xizmatlari kiritilmagan bo'lsa, bo'sh bo'limga olib boradigan tugmalar ko'rsatilmaydi
async function detectServices() {
  try {
    const res = await TechHubAPI.request('/menu/items/?item_type=service&is_available=true&page_size=1', { method: 'GET' });
    const has = res.ok && (await res.json()).count > 0;
    $('hero-service').hidden = !has;
    $('filter-type').hidden = !has;
  } catch {
    // Tugmalar yashirinligicha qoladi
  }
}

// ---------- Katalog ----------
async function loadCatalog(page = 1) {
  const grid = $('catalog-grid');
  const append = page > 1;
  const ticket = ++requestNo;

  if (!grid.querySelector('.card')) {
    grid.innerHTML = '<div><div class="skel" style="aspect-ratio:1"></div></div>'.repeat(4);
  } else if (!append) {
    grid.classList.add('is-loading');
  }

  const params = new URLSearchParams({ page, page_size: PAGE_SIZE, is_available: 'true', ordering: filters.ordering });
  if (filters.search) params.set('search', filters.search);
  if (filters.category) params.set('category', filters.category);
  if (filters.type) params.set('item_type', filters.type);
  if (filters.min) params.set('min_price', filters.min);
  if (filters.max) params.set('max_price', filters.max);

  try {
    const res = await TechHubAPI.request(`/menu/items/?${params}`, { method: 'GET' });
    if (ticket !== requestNo) return;
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    if (ticket !== requestNo) return;
    currentPage = page;
    showItems(data, append);
  } catch {
    if (ticket !== requestNo) return;
    grid.classList.remove('is-loading');
    $('catalog-count').textContent = '';
    $('catalog-more').innerHTML = '';
    grid.innerHTML = UI.empty('tool', 'Katalog yuklanmadi', 'Server javob bermadi. Internetni tekshirib, qayta urinib ko‘ring.', '<button type="button" class="btn btn--ink" onclick="loadCatalog()">Qayta urinish</button>');
  }
}

function showItems(data, append) {
  const grid = $('catalog-grid');
  const items = data.results || [];
  items.forEach((i) => { itemsCache[i.id] = i; });
  $('catalog-count').textContent = `${data.count} ta`;

  const draw = (animate) => {
    const html = items.map((item, i) => cardHtml(item, animate ? i : -1)).join('');
    if (append) grid.insertAdjacentHTML('beforeend', html);
    else if (items.length) grid.innerHTML = html;
    else grid.innerHTML = UI.empty('box', 'Hech narsa topilmadi', 'Qidiruv so‘zini qisqartiring yoki filtrlarni olib tashlang.', '<button type="button" class="btn btn--ink" onclick="resetFilters()">Filtrlarni tozalash</button>');
    grid.classList.remove('is-loading');
    $('catalog-more').innerHTML = data.next
      ? `<button type="button" class="btn btn--soft" onclick="this.classList.add('is-busy');loadCatalog(${currentPage + 1})">Yana ko‘rsatish</button>`
      : '';
  };

  const hadCards = grid.querySelector('.card');
  if (append || !hadCards || !document.startViewTransition || UI.calm) {
    draw(append || !hadCards);
    return;
  }

  // Filtr o'zgarganda qolgan kartochkalar yangi joyiga sirg'alib o'tadi
  const name = (on) => grid.querySelectorAll('.card').forEach((c) => { c.style.viewTransitionName = on ? `item-${c.dataset.id}` : ''; });
  name(true);
  const vt = document.startViewTransition(() => { draw(false); name(true); });
  vt.finished.finally(() => name(false));
}

function stockOf(item) {
  if (item.item_type !== 'product') return { text: 'Ta’mirlash xizmati', cls: '' };
  const left = item.available_quantity; // band qilinganlarisiz
  if (left <= 0) return { text: 'Tugagan', cls: 'stock--no', out: true };
  if (left <= 3) return { text: `${left} dona qoldi`, cls: 'stock--low', low: true };
  return { text: `Omborda ${left} dona`, cls: '' };
}

function cardHtml(item, order) {
  const stock = stockOf(item);
  const flag = stock.out
    ? '<span class="card__flag">Tugagan</span>'
    : stock.low ? `<span class="card__flag card__flag--low">${stock.text}</span>` : '';
  return `
    <article class="card${order >= 0 ? ' enter' : ''}" data-id="${item.id}" style="--d:${Math.max(0, order)}">
      <button type="button" class="card__media" data-open tabindex="-1" aria-hidden="true">${UI.shot(item)}${flag}</button>
      <div class="card__body">
        <p class="card__cat">${esc(item.category_name)}</p>
        <h3><button type="button" data-open>${esc(item.name)}</button></h3>
        <p class="price">${TechHubAPI.formatPrice(item.price)}</p>
        <div class="buy" data-buy="${item.id}">${buyHtml(item)}</div>
      </div>
    </article>`;
}

function buyHtml(item) {
  const inCart = cart.find((c) => c.id === item.id);
  if (inCart) return stepperHtml(inCart);
  const out = stockOf(item).out;
  return `<button type="button" class="btn ${out ? 'btn--soft' : 'btn--copper'}" data-add="${item.id}" ${out ? 'disabled' : ''}>${out ? 'Tugagan' : 'Savatchaga'}</button>`;
}

function stepperHtml(entry, small = false) {
  return `
    <div class="stepper${small ? ' stepper--s' : ''}">
      <button type="button" data-step="-1" data-id="${entry.id}" aria-label="Bittaga kamaytirish">−</button>
      <output>${entry.quantity}</output>
      <button type="button" data-step="1" data-id="${entry.id}" aria-label="Bittaga ko‘paytirish">+</button>
    </div>`;
}

function bindCatalog() {
  $('catalog-grid').addEventListener('click', (e) => {
    const card = e.target.closest('.card');
    if (card && e.target.closest('[data-open]')) openDetail(Number(card.dataset.id));
  });

  // Savatchaga qo'shish va sonini o'zgartirish: katalog, batafsil oyna va savatcha uchun umumiy
  document.addEventListener('click', (e) => {
    const add = e.target.closest('[data-add]');
    if (add) {
      const id = Number(add.dataset.add);
      const pic = add.closest('.card, .detail')?.querySelector('.shot');
      if (addToCart(id) && pic) flyToCart(pic);
      return;
    }
    const step = e.target.closest('[data-step]');
    if (step) updateCartQuantity(Number(step.dataset.id), Number(step.dataset.step));
  });

  UI.closeOnBackdrop($('detail'));
}

// ---------- Batafsil oyna ----------
function descriptionHtml(text) {
  const lines = String(text || '').split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return '';
  let html = '';
  let list = [];
  const flush = () => { if (list.length) html += `<ul class="detail__desc" style="margin:0">${list.join('')}</ul>`; list = []; };
  lines.forEach((l) => {
    const m = l.match(/^[-–•*]\s*(.+)$/);
    if (m) list.push(`<li>${esc(m[1])}</li>`);
    else { flush(); html += `<p>${esc(l)}</p>`; }
  });
  flush();
  return `<div class="detail__desc">${html}</div>`;
}

function openDetail(id) {
  const item = itemsCache[id];
  if (!item) return;
  const dialog = $('detail');
  const stock = stockOf(item);
  $('detail-body').innerHTML = `
    <div class="detail__pic">${UI.shot(item)}</div>
    <div class="detail__txt">
      <p class="card__cat">${esc(item.category_name)}</p>
      <h2 id="detail-title">${esc(item.name)}</h2>
      ${descriptionHtml(item.description)}
      <div class="detail__buy">
        <p class="price">${TechHubAPI.formatPrice(item.price)}</p>
        <p class="stock ${stock.cls}">${stock.text}</p>
        <div class="buy" data-buy="${item.id}">${buyHtml(item)}</div>
      </div>
    </div>`;

  const media = document.querySelector(`.card[data-id="${id}"] .card__media`);
  if (!document.startViewTransition || UI.calm || !media) {
    dialog.showModal();
    return;
  }
  // Rasm kartochkadan oynaga "o'sib" o'tadi
  const pic = dialog.querySelector('.detail__pic');
  const root = document.documentElement;
  root.classList.add('vt-detail');
  media.style.viewTransitionName = 'shot';
  const vt = document.startViewTransition(() => {
    media.style.viewTransitionName = '';
    dialog.showModal();
    pic.style.viewTransitionName = 'shot';
  });
  vt.finished.finally(() => {
    pic.style.viewTransitionName = '';
    root.classList.remove('vt-detail');
  });
}

// ---------- Savatcha ----------
function saveCart() {
  localStorage.setItem('techhub_cart', JSON.stringify(cart));
  renderCart();
}

function addToCart(itemId) {
  const item = itemsCache[itemId];
  if (!item) return false;

  const existing = cart.find((c) => c.id === item.id);
  if (existing) return updateCartQuantity(itemId, 1);

  cart.push({
    id: item.id,
    name: item.name,
    price: Number(item.price),
    item_type: item.item_type,
    category_name: item.category_name,
    image: item.image,
    stock_quantity: item.available_quantity,
    quantity: 1,
  });
  saveCart();
  return true;
}

function updateCartQuantity(itemId, delta) {
  const entry = cart.find((c) => c.id === itemId);
  if (!entry) return false;

  const next = entry.quantity + delta;
  if (next <= 0) {
    cart = cart.filter((c) => c.id !== itemId);
  } else {
    if (entry.item_type === 'product' && next > entry.stock_quantity) {
      TechHubAPI.showToast(`Omborda ${entry.stock_quantity} dona bor, ko‘proq qo‘shib bo‘lmaydi.`, 'warning');
      return false;
    }
    entry.quantity = next;
  }
  saveCart();
  return true;
}

function renderCart(first = false) {
  const count = cart.reduce((sum, i) => sum + i.quantity, 0);
  const total = cart.reduce((sum, i) => sum + i.price * i.quantity, 0);
  const badge = $('cart-badge');
  if (!first && Number(badge.dataset.n) !== count) {
    badge.classList.remove('bump');
    void badge.offsetWidth;
    badge.classList.add('bump');
  }
  badge.dataset.n = count;
  badge.textContent = count;
  $('open-cart-btn').setAttribute('aria-label', `Savatcha, ${count} ta`);
  UI.countTo($('cart-total-price'), total);

  // Kartochkalardagi tugma <-> son tanlagich
  document.querySelectorAll('[data-buy]').forEach((box) => {
    const id = Number(box.dataset.buy);
    const entry = cart.find((c) => c.id === id);
    const out = box.querySelector('output');
    if (entry && out) { out.textContent = entry.quantity; return; }
    if (!entry && !out) return;
    const focused = box.contains(document.activeElement);
    box.innerHTML = buyHtml(itemsCache[id]);
    if (focused) box.querySelector(entry ? '[data-step="1"]' : 'button')?.focus({ preventScroll: true });
  });

  const list = $('cart-items-container');
  const full = cart.length > 0;
  $('cart-empty').hidden = full;
  $('checkout-form').hidden = !full;
  $('cart-foot').hidden = !full;

  const drawn = [...list.children].map((l) => Number(l.dataset.line));
  if (drawn.length === cart.length && cart.every((c, i) => c.id === drawn[i])) {
    cart.forEach((c, i) => {
      list.children[i].querySelector('output').textContent = c.quantity;
      list.children[i].querySelector('.price').textContent = TechHubAPI.formatPrice(c.price * c.quantity);
    });
    return;
  }
  list.innerHTML = cart
    .map((c) => `
      <li class="line" data-line="${c.id}">
        <div class="line__pic">${UI.shot(c)}</div>
        <div>
          <p class="line__name">${esc(c.name)}</p>
          <div class="line__row">${stepperHtml(c, true)}<span class="price">${TechHubAPI.formatPrice(c.price * c.quantity)}</span></div>
        </div>
      </li>`)
    .join('');
}

// Mahsulot rasmi yoy bo'ylab savatcha tugmasiga uchadi
function flyToCart(pic) {
  if (UI.calm || !pic.animate) return;
  const from = pic.getBoundingClientRect();
  const to = $('open-cart-btn').getBoundingClientRect();
  const size = Math.min(from.width, 190);
  const x0 = from.left + (from.width - size) / 2;
  const y0 = from.top + (from.height - size) / 2;
  const dx = to.left + to.width / 2 - (x0 + size / 2);
  const dy = to.top + to.height / 2 - (y0 + size / 2);

  const el = document.createElement('div');
  el.className = 'flyer';
  el.style.cssText = `left:${x0}px;top:${y0}px;width:${size}px;height:${size}px`;
  el.append(pic.cloneNode(true));
  (pic.closest('dialog') || document.body).append(el);
  el.animate(
    [
      { transform: 'none', opacity: 1 },
      { transform: `translate(${dx * 0.35}px, ${dy * 0.35 - 70}px) scale(.72) rotate(-9deg)`, opacity: 1, offset: 0.4 },
      { transform: `translate(${dx}px, ${dy}px) scale(.1) rotate(14deg)`, opacity: 0.6 },
    ],
    { duration: 720, easing: 'cubic-bezier(.45, .05, .3, 1)' }
  ).finished.finally(() => el.remove());
}

function bindCart() {
  const drawer = $('cart-drawer');
  $('open-cart-btn').addEventListener('click', () => {
    [...$('cart-items-container').children].forEach((l, i) => {
      l.classList.remove('enter');
      void l.offsetWidth;
      l.style.setProperty('--d', i + 2);
      l.classList.add('enter');
    });
    const now = new Date(Date.now() - new Date().getTimezoneOffset() * 60000);
    $('order-scheduled').min = now.toISOString().slice(0, 16);
    drawer.showModal();
  });
  UI.closeOnBackdrop(drawer);
  $('order-attachment').addEventListener('change', showAttachment);
  $('checkout-form').addEventListener('submit', handleCheckout);
  $('checkout-form').addEventListener('reset', () => setTimeout(showAttachment));
  document.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', () => b.closest('dialog').close()));
}

function showAttachment() {
  const input = $('order-attachment');
  const file = input.files && input.files[0];
  const label = $('order-attachment-label');
  if (file && file.size > 2 * 1024 * 1024) {
    input.value = '';
    TechHubAPI.showToast('Rasm 2 MB dan katta. Kichikroq rasm tanlang.', 'warning');
    showAttachment();
    return;
  }
  if (!file) {
    label.innerHTML = `${UI.icon('photo')}<span>Rasm tanlash<small>JPG, PNG yoki WEBP, 2 MB gacha</small></span>`;
    return;
  }
  const url = URL.createObjectURL(file);
  label.innerHTML = `<img src="${url}" alt=""><span>${esc(file.name)}<small>Almashtirish uchun bosing</small></span>`;
  label.querySelector('img').addEventListener('load', () => URL.revokeObjectURL(url), { once: true });
}

function askLogin() {
  TechHubAPI.showToast('Buyurtma berish uchun avval hisobingizga kiring. Savatcha saqlanib qoladi.', 'warning');
  setTimeout(() => { window.location.href = 'login.html'; }, 1500);
}

// --- Buyurtmani FormData orqali yuborish (rasm + JSON items) ---
async function handleCheckout(e) {
  e.preventDefault();
  if (cart.length === 0) return;

  if (!TechHubAPI.getAccessToken()) {
    askLogin();
    return;
  }

  const address = $('order-address').value.trim();
  const scheduled = $('order-scheduled').value;
  const comment = $('order-comment').value.trim();
  const file = $('order-attachment').files[0];
  const submitBtn = $('checkout-submit-btn');

  const formData = new FormData();
  formData.append('address', address);
  if (comment) formData.append('comment', comment);
  if (scheduled) formData.append('scheduled_at', new Date(scheduled).toISOString());
  if (file) formData.append('attachment', file);
  formData.append('items', JSON.stringify(cart.map((c) => ({ item: c.id, quantity: c.quantity }))));

  submitBtn.disabled = true;
  submitBtn.classList.add('is-busy');

  try {
    const res = await TechHubAPI.request('/orders/', { method: 'POST', body: formData });
    if (res.status === 401 && !TechHubAPI.getAccessToken()) {
      askLogin();
      return;
    }
    if (!res.ok) {
      TechHubAPI.showToast(await TechHubAPI.extractErrorMessage(res), 'error');
      return;
    }

    const order = await res.json();
    cart = [];
    saveCart();
    $('checkout-form').reset();
    $('cart-scroll').hidden = true;
    $('cart-done').hidden = false;
    $('cart-done').innerHTML = `
      <svg viewBox="0 0 112 112" aria-hidden="true"><circle cx="56" cy="56" r="54"/><path d="m36 58 14 14 27-31" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></svg>
      <b role="status">Buyurtma #${order.id} qabul qilindi</b>
      <p>To‘lovni menejer bilan kelishasiz. Hozir kabinetingizga o‘tyapmiz.</p>`;
    setTimeout(() => { window.location.href = 'orders.html'; }, 1900);
  } catch {
    TechHubAPI.showToast('Buyurtma yuborilmadi: internet aloqasi uzildi. Qayta urinib ko‘ring.', 'error');
  } finally {
    submitBtn.disabled = false;
    submitBtn.classList.remove('is-busy');
  }
}
