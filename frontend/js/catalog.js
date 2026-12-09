let currentPage = 1;
let catalogItemsCache = {};
let cart = JSON.parse(localStorage.getItem('techhub_cart') || '[]');

document.addEventListener('DOMContentLoaded', () => {
  TechHubAPI.renderNavbarAuth('navbar-auth');
  loadCategories();
  loadCatalog(1);
  renderCart();
  bindEvents();
});

function bindEvents() {
  document.getElementById('apply-filters-btn').addEventListener('click', () => loadCatalog(1));
  document.getElementById('reset-filters-btn').addEventListener('click', resetFilters);
  document.getElementById('filter-ordering').addEventListener('change', () => loadCatalog(1));
  document.getElementById('filter-search').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') loadCatalog(1);
  });

  document.getElementById('open-cart-btn').addEventListener('click', openCartDrawer);
  document.getElementById('close-cart-btn').addEventListener('click', closeCartDrawer);
  document.getElementById('cart-backdrop').addEventListener('click', closeCartDrawer);
  document.getElementById('checkout-form').addEventListener('submit', handleCheckout);
}

async function loadCategories() {
  try {
    const res = await TechHubAPI.request('/menu/categories/?is_active=true', { method: 'GET' });
    if (!res.ok) return;
    const categories = await res.json();
    const select = document.getElementById('filter-category');

    categories.forEach((cat) => {
      const opt = document.createElement('option');
      opt.value = cat.id;
      opt.textContent = `${cat.name} (${cat.items_count})`;
      select.appendChild(opt);
    });
  } catch {
    // Kategoriyalar yuklanmasa ham katalog ishlayveradi
  }
}

async function loadCatalog(page = 1) {
  currentPage = page;
  const grid = document.getElementById('catalog-grid');
  const countEl = document.getElementById('catalog-count');
  grid.innerHTML = '<div class="col-span-full text-center py-12 text-slate-400">Yuklanmoqda...</div>';

  const params = new URLSearchParams();
  params.set('page', page);
  params.set('page_size', 9);
  params.set('is_available', 'true');

  const search = document.getElementById('filter-search').value.trim();
  const category = document.getElementById('filter-category').value;
  const itemType = document.getElementById('filter-type').value;
  const minPrice = document.getElementById('filter-min-price').value.trim();
  const maxPrice = document.getElementById('filter-max-price').value.trim();
  const ordering = document.getElementById('filter-ordering').value;

  if (search) params.set('search', search);
  if (category) params.set('category', category);
  if (itemType) params.set('item_type', itemType);
  if (minPrice) params.set('min_price', minPrice);
  if (maxPrice) params.set('max_price', maxPrice);
  if (ordering) params.set('ordering', ordering);

  try {
    const res = await TechHubAPI.request(`/menu/items/?${params.toString()}`, { method: 'GET' });
    if (!res.ok) {
      grid.innerHTML = '<div class="col-span-full text-center py-12 text-red-500">Katalogni yuklashda xatolik yuz berdi.</div>';
      return;
    }

    const data = await res.json();
    const items = data.results || [];
    countEl.textContent = `Jami topildi: ${data.count} ta`;

    if (items.length === 0) {
      grid.innerHTML = '<div class="col-span-full text-center py-12 text-slate-500 bg-white rounded-2xl border border-slate-200">Hech qanday mahsulot yoki xizmat topilmadi.</div>';
      renderPagination(data);
      return;
    }

    catalogItemsCache = {};
    grid.innerHTML = items
      .map((item) => {
        catalogItemsCache[item.id] = item;
        const isProduct = item.item_type === 'product';
        const outOfStock = isProduct && item.stock_quantity <= 0;
        const badgeClass = isProduct
          ? 'bg-blue-50 text-blue-700'
          : 'bg-purple-50 text-purple-700';
        const stockText = isProduct
          ? outOfStock
            ? '<span class="text-red-600 font-semibold">Omborda tugagan</span>'
            : `<span class="text-emerald-600 font-medium">Omborda: ${item.stock_quantity} dona</span>`
          : '<span class="text-purple-600 font-medium">Ta\'mirlash servisi</span>';

        const imgHtml = item.image
          ? `<img src="${TechHubAPI.escapeHtml(item.image)}" alt="${TechHubAPI.escapeHtml(item.name)}" class="w-full h-48 object-cover" />`
          : `<div class="w-full h-48 bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center text-slate-400 text-sm font-medium">${isProduct ? 'Gadjet rasmi' : 'Servis xizmati'}</div>`;

        return `
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden flex flex-col hover:shadow-md transition">
            ${imgHtml}
            <div class="p-5 flex-1 flex flex-col">
              <div class="flex items-center justify-between gap-2 mb-2">
                <span class="text-xs font-semibold px-2.5 py-1 rounded-full ${badgeClass}">
                  ${TechHubAPI.escapeHtml(item.item_type_display)}
                </span>
                <span class="text-xs text-slate-400">${TechHubAPI.escapeHtml(item.category_name)}</span>
              </div>

              <h3 class="font-bold text-slate-900 text-base leading-snug mb-1">
                ${TechHubAPI.escapeHtml(item.name)}
              </h3>
              <p class="text-xs text-slate-500 line-clamp-2 mb-4 flex-1">
                ${TechHubAPI.escapeHtml(item.description || 'Batafsil ma\'lumot mavjud.')}
              </p>

              <div class="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <div>
                  <div class="text-lg font-extrabold text-slate-900">${TechHubAPI.formatPrice(item.price)}</div>
                  <div class="text-xs mt-0.5">${stockText}</div>
                </div>

                <button
                  onclick="addToCart(${item.id})"
                  ${outOfStock ? 'disabled' : ''}
                  class="px-4 py-2 rounded-xl text-sm font-semibold transition ${
                    outOfStock
                      ? 'bg-slate-200 text-slate-400 cursor-not-allowed'
                      : 'bg-blue-600 text-white hover:bg-blue-700'
                  }"
                >
                  + Savatchaga
                </button>
              </div>
            </div>
          </div>
        `;
      })
      .join('');

    renderPagination(data);
  } catch {
    grid.innerHTML = '<div class="col-span-full text-center py-12 text-red-500">Backend serverga ulanib bo\'lmadi. Server yoniqligini tekshiring.</div>';
  }
}

function renderPagination(data) {
  const bar = document.getElementById('pagination-bar');
  const totalPages = Math.ceil((data.count || 0) / 9);
  if (totalPages <= 1) {
    bar.innerHTML = '';
    return;
  }

  bar.innerHTML = `
    <button
      onclick="loadCatalog(${currentPage - 1})"
      ${!data.previous ? 'disabled' : ''}
      class="px-4 py-2 rounded-xl border text-sm font-medium ${
        data.previous
          ? 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'
          : 'bg-slate-100 border-slate-200 text-slate-400 cursor-not-allowed'
      }"
    >
      &larr; Oldingi
    </button>
    <span class="text-sm font-medium text-slate-600">Sahifa ${currentPage} / ${totalPages}</span>
    <button
      onclick="loadCatalog(${currentPage + 1})"
      ${!data.next ? 'disabled' : ''}
      class="px-4 py-2 rounded-xl border text-sm font-medium ${
        data.next
          ? 'bg-white border-slate-300 text-slate-700 hover:bg-slate-100'
          : 'bg-slate-100 border-slate-200 text-slate-400 cursor-not-allowed'
      }"
    >
      Keyingi &rarr;
    </button>
  `;
}

function resetFilters() {
  document.getElementById('filter-search').value = '';
  document.getElementById('filter-category').value = '';
  document.getElementById('filter-type').value = '';
  document.getElementById('filter-min-price').value = '';
  document.getElementById('filter-max-price').value = '';
  document.getElementById('filter-ordering').value = '-created_at';
  loadCatalog(1);
}

// --- Savatcha (Cart) mantiqi ---
function saveCart() {
  localStorage.setItem('techhub_cart', JSON.stringify(cart));
  renderCart();
}

function addToCart(itemId) {
  const item = catalogItemsCache[itemId];
  if (!item) return;

  const existing = cart.find((c) => c.id === item.id);
  if (existing) {
    if (item.item_type === 'product' && existing.quantity >= item.stock_quantity) {
      TechHubAPI.showToast(`Omborda faqat ${item.stock_quantity} dona mavjud.`, 'warning');
      return;
    }
    existing.quantity += 1;
  } else {
    cart.push({
      id: item.id,
      name: item.name,
      price: Number(item.price),
      item_type: item.item_type,
      stock_quantity: item.stock_quantity,
      quantity: 1,
    });
  }

  saveCart();
  TechHubAPI.showToast(`"${item.name}" savatchaga qo'shildi.`);
}

function updateCartQuantity(itemId, delta) {
  const entry = cart.find((c) => c.id === itemId);
  if (!entry) return;

  const nextQty = entry.quantity + delta;
  if (nextQty <= 0) {
    cart = cart.filter((c) => c.id !== itemId);
  } else {
    if (entry.item_type === 'product' && nextQty > entry.stock_quantity) {
      TechHubAPI.showToast(`Omborda ko'pi bilan ${entry.stock_quantity} dona bor.`, 'warning');
      return;
    }
    entry.quantity = nextQty;
  }
  saveCart();
}

function renderCart() {
  const badge = document.getElementById('cart-badge');
  const container = document.getElementById('cart-items-container');
  const totalEl = document.getElementById('cart-total-price');

  const totalCount = cart.reduce((sum, item) => sum + item.quantity, 0);
  const totalPrice = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);

  badge.textContent = totalCount;
  totalEl.textContent = TechHubAPI.formatPrice(totalPrice);

  if (cart.length === 0) {
    container.innerHTML = '<div class="text-center py-10 text-slate-400 text-sm">Savatchangiz bo\'sh. Katalogdan mahsulot yoki xizmat tanlang.</div>';
    return;
  }

  container.innerHTML = cart
    .map(
      (item) => `
      <div class="p-3 rounded-xl border border-slate-200 bg-white flex items-center justify-between gap-3">
        <div class="min-w-0">
          <div class="text-sm font-semibold text-slate-900 truncate">${TechHubAPI.escapeHtml(item.name)}</div>
          <div class="text-xs text-slate-500">${TechHubAPI.formatPrice(item.price)} x ${item.quantity}</div>
        </div>
        <div class="flex items-center gap-1.5 shrink-0">
          <button onclick="updateCartQuantity(${item.id}, -1)" class="w-7 h-7 rounded-lg bg-slate-100 hover:bg-slate-200 font-bold text-slate-700">-</button>
          <span class="w-6 text-center text-sm font-semibold">${item.quantity}</span>
          <button onclick="updateCartQuantity(${item.id}, 1)" class="w-7 h-7 rounded-lg bg-slate-100 hover:bg-slate-200 font-bold text-slate-700">+</button>
        </div>
      </div>
    `
    )
    .join('');
}

function openCartDrawer() {
  document.getElementById('cart-backdrop').classList.remove('hidden');
  document.getElementById('cart-drawer').classList.remove('translate-x-full');
}

function closeCartDrawer() {
  document.getElementById('cart-backdrop').classList.add('hidden');
  document.getElementById('cart-drawer').classList.add('translate-x-full');
}

// --- Buyurtmani FormData orqali yuborish (rasm + JSON items) ---
async function handleCheckout(e) {
  e.preventDefault();

  if (cart.length === 0) {
    TechHubAPI.showToast('Avval savatchaga mahsulot yoki xizmat qo\'shing.', 'warning');
    return;
  }

  if (!TechHubAPI.getAccessToken()) {
    TechHubAPI.showToast('Buyurtma berish uchun avval tizimga kiring.', 'warning');
    setTimeout(() => {
      window.location.href = 'login.html';
    }, 800);
    return;
  }

  const address = document.getElementById('order-address').value.trim();
  const scheduled = document.getElementById('order-scheduled').value;
  const comment = document.getElementById('order-comment').value.trim();
  const fileInput = document.getElementById('order-attachment');
  const submitBtn = document.getElementById('checkout-submit-btn');

  const formData = new FormData();
  formData.append('address', address);
  if (comment) formData.append('comment', comment);
  if (scheduled) formData.append('scheduled_at', new Date(scheduled).toISOString());
  if (fileInput.files && fileInput.files[0]) {
    formData.append('attachment', fileInput.files[0]);
  }

  const itemsPayload = cart.map((c) => ({ item: c.id, quantity: c.quantity }));
  formData.append('items', JSON.stringify(itemsPayload));

  submitBtn.disabled = true;
  submitBtn.textContent = 'Yuborilmoqda...';

  try {
    const res = await TechHubAPI.request('/orders/', {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) {
      const errMsg = await TechHubAPI.extractErrorMessage(res);
      TechHubAPI.showToast(errMsg, 'error');
      return;
    }

    const createdOrder = await res.json();
    cart = [];
    saveCart();
    document.getElementById('checkout-form').reset();
    closeCartDrawer();
    loadCatalog(currentPage); // Yangilangan stock_quantity ni ko'rsatish uchun

    TechHubAPI.showToast(`Buyurtma #${createdOrder.id} muvaffaqiyatli yaratildi!`);
    setTimeout(() => {
      window.location.href = 'orders.html';
    }, 1000);
  } catch {
    TechHubAPI.showToast('Tarmoq xatosi yuz berdi.', 'error');
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = 'Buyurtmani tasdiqlash';
  }
}
