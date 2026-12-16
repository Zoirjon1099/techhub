let currentUser = null;
let specialistsList = [];
let statusFilter = '';
let requestNo = 0;

const $ = (id) => document.getElementById(id);
const esc = (v) => TechHubAPI.escapeHtml(v);

const STATUS_OPTIONS = [
  ['new', 'Yangi'],
  ['confirmed', 'Tasdiqlangan'],
  ['in_progress', 'Jarayonda'],
  ['completed', 'Yakunlangan'],
  ['cancelled', 'Bekor qilingan'],
];

function isStaff() {
  return (
    currentUser.role === 'admin' ||
    currentUser.role === 'manager' ||
    currentUser.is_staff
  );
}

document.addEventListener('DOMContentLoaded', async () => {
  if (!TechHubAPI.getAccessToken()) {
    window.location.href = 'login.html';
    return;
  }

  $('refresh-orders-btn').innerHTML = UI.icon('refresh');
  showSkeleton();

  // Joriy profilni serverdan yangilab olamiz (token yaroqliligini ham tekshiradi)
  let meRes;
  try {
    meRes = await TechHubAPI.request('/auth/me/', { method: 'GET' });
  } catch {
    showLoadError('window.location.reload()');
    return;
  }
  if (!meRes.ok) {
    TechHubAPI.clearSession();
    window.location.href = 'login.html';
    return;
  }

  currentUser = await meRes.json();
  localStorage.setItem('techhub_user', JSON.stringify(currentUser));
  TechHubAPI.renderNavbarAuth('navbar-auth');
  setupRoleBanner();

  if (isStaff()) await loadSpecialists();

  $('order-status-filter').addEventListener('click', (e) => {
    const btn = e.target.closest('button');
    if (!btn) return;
    statusFilter = btn.dataset.status;
    [...$('order-status-filter').children].forEach((b) => b.setAttribute('aria-pressed', b === btn));
    btn.scrollIntoView({ behavior: UI.calm ? 'auto' : 'smooth', inline: 'center', block: 'nearest' });
    loadOrders();
  });
  $('refresh-orders-btn').addEventListener('click', (e) => {
    const btn = e.currentTarget;
    btn.classList.remove('spin-once');
    void btn.offsetWidth;
    btn.classList.add('spin-once');
    loadOrders();
  });

  await loadOrders();
});

function setupRoleBanner() {
  const title = $('cabinet-title');
  const subtitle = $('cabinet-subtitle');

  if (currentUser.role === 'specialist') {
    title.textContent = 'Menga biriktirilgan ishlar';
    subtitle.textContent = 'Ishni boshlaganda va tugatganda holatini yangilang, mijoz buni kabinetida ko‘radi.';
  } else if (isStaff()) {
    title.textContent = 'Barcha buyurtmalar';
    subtitle.textContent = 'Usta biriktiring, holatini yangilang. To‘lovni qabul qilish va mahsulotlar admin panelda.';
    $('cabinet-actions').innerHTML = `<a href="${TechHubAPI.backendOrigin}/admin/" target="_blank" rel="noopener" class="btn btn--ink">Admin panel</a>`;
  } else {
    title.textContent = 'Buyurtmalarim';
    subtitle.textContent = 'Har bir buyurtma holati va PDF cheki shu yerda.';
  }
}

async function loadSpecialists() {
  try {
    const res = await TechHubAPI.request('/auth/specialists/', { method: 'GET' });
    if (res.ok) specialistsList = await res.json();
  } catch {
    specialistsList = [];
  }
}

function showSkeleton() {
  $('orders-container').innerHTML = '<div class="skel" style="height:300px"></div>'.repeat(2);
}

function showLoadError(retry) {
  $('orders-more').innerHTML = '';
  $('orders-container').innerHTML = UI.empty('tool', 'Buyurtmalar yuklanmadi', 'Server javob bermadi. Internetni tekshirib, qayta urinib ko‘ring.', `<button type="button" class="btn btn--ink" onclick="${retry}">Qayta urinish</button>`);
}

async function loadOrders(page = 1) {
  const container = $('orders-container');
  const ticket = ++requestNo;
  if (page === 1 && !container.querySelector('.order')) showSkeleton();

  const params = new URLSearchParams({ page });
  if (statusFilter) params.set('status', statusFilter);

  try {
    const res = await TechHubAPI.request(`/orders/?${params}`, { method: 'GET' });
    if (ticket !== requestNo) return;
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    if (ticket !== requestNo) return;
    const orders = data.results || [];

    if (page === 1 && orders.length === 0) {
      container.innerHTML = statusFilter
        ? UI.empty('box', 'Bu holatda buyurtma yo‘q', 'Boshqa holatni tanlang yoki hammasini ko‘ring.')
        : currentUser.role === 'specialist'
        ? UI.empty('tool', 'Hozircha ish yo‘q', 'Menejer buyurtma biriktirganda shu yerda chiqadi.')
        : isStaff()
        ? UI.empty('box', 'Hali buyurtma kelmagan', 'Yangi buyurtmalar shu yerda chiqadi.')
        : UI.empty('phone', 'Hali buyurtma bermagansiz', 'Katalogdan tanlang, buyurtma holati shu yerda ko‘rinadi.', '<a href="index.html#katalog" class="btn btn--copper">Katalogni ko‘rish</a>');
    } else {
      const html = orders.map(renderOrderCard).join('');
      if (page === 1) container.innerHTML = html;
      else container.insertAdjacentHTML('beforeend', html);
      UI.playTracks(container);
    }
    $('orders-more').innerHTML = data.next
      ? `<button type="button" class="btn btn--soft" onclick="this.classList.add('is-busy');loadOrders(${page + 1})">Yana ko‘rsatish</button>`
      : '';
  } catch {
    if (ticket === requestNo) showLoadError('loadOrders()');
  }
}

function paymentText(order) {
  if (!order.paid_at) return order.status === 'cancelled' ? '' : 'To‘lanmagan';
  const how = order.payment_method_display ? `, ${order.payment_method_display.toLowerCase()}` : '';
  return `To‘langan, ${TechHubAPI.formatDate(order.paid_at)}${how}`;
}

function renderOrderCard(order, index) {
  const items = (order.items || [])
    .map((oi) => `<li><div>${esc(oi.item_name)} <span>× ${oi.quantity}</span></div><b>${TechHubAPI.formatPrice(oi.subtotal)}</b></li>`)
    .join('');

  const payment = paymentText(order);
  const client = currentUser.role === 'client'
    ? ''
    : `<div><dt>Mijoz</dt><dd>${esc(order.client_name || '')} ${esc(order.client_phone)}</dd></div>`;

  let actions = `<button type="button" onclick="handleDownloadPdf(${order.id}, this)" class="btn btn--s btn--soft">${UI.icon('file')}PDF chek</button>`;

  if (order.attachment) {
    actions += `<a href="${esc(order.attachment)}" target="_blank" rel="noopener" class="btn btn--s btn--soft">${UI.icon('photo')}Nosozlik rasmi</a>`;
  }
  if (currentUser.role === 'client' && order.status === 'new' && !order.paid_at) {
    actions += `<button type="button" onclick="handleCancelOrder(${order.id})" class="btn btn--s btn--danger">Bekor qilish</button>`;
  }
  if (currentUser.role === 'specialist' && order.status !== 'cancelled' && order.status !== 'completed') {
    if (order.status !== 'in_progress') {
      actions += `<button type="button" onclick="handleUpdateOrder(${order.id}, { status: 'in_progress' })" class="btn btn--s btn--copper">Ishni boshlash</button>`;
    }
    actions += `<button type="button" onclick="handleUpdateOrder(${order.id}, { status: 'completed' })" class="btn btn--s btn--ink">Yakunlash</button>`;
  }

  let staff = '';
  if (isStaff()) {
    const specs = specialistsList
      .map((sp) => `<option value="${sp.id}" ${order.specialist === sp.id ? 'selected' : ''}>${esc(sp.full_name || sp.phone_number)}</option>`)
      .join('');
    const statuses = STATUS_OPTIONS
      .map(([v, label]) => `<option value="${v}" ${order.status === v ? 'selected' : ''}>${label}</option>`)
      .join('');
    staff = `
      <div class="order__staff">
        <div><label class="label" for="spec-select-${order.id}">Usta</label>
          <select class="field field--s" id="spec-select-${order.id}"><option value="">Biriktirilmagan</option>${specs}</select></div>
        <div><label class="label" for="status-select-${order.id}">Holat</label>
          <select class="field field--s" id="status-select-${order.id}">${statuses}</select></div>
        <button type="button" onclick="handleStaffSave(${order.id})" class="btn btn--s btn--ink">Saqlash</button>
      </div>`;
  }

  return `
    <article class="order enter" style="--d:${index}">
      <div class="order__top">
        <div>
          <h2>Buyurtma #${order.id}</h2>
          <p>${TechHubAPI.formatDate(order.created_at)}</p>
        </div>
        <span class="price">${TechHubAPI.formatPrice(order.total_price)}</span>
      </div>
      ${UI.track(order.status)}
      <div class="order__mid">
        <ul class="order__items">${items}</ul>
        <dl>
          ${client}
          ${payment ? `<div><dt>To‘lov</dt><dd class="${order.paid_at ? 'paid' : ''}">${esc(payment)}</dd></div>` : ''}
          <div><dt>Manzil</dt><dd>${esc(order.address)}</dd></div>
          <div><dt>Usta</dt><dd>${esc(order.specialist_name || 'Hali biriktirilmagan')}</dd></div>
          ${order.scheduled_at ? `<div><dt>Qulay vaqt</dt><dd>${TechHubAPI.formatDate(order.scheduled_at)}</dd></div>` : ''}
          ${order.comment ? `<div><dt>Izoh</dt><dd>${esc(order.comment)}</dd></div>` : ''}
        </dl>
      </div>
      <div class="order__acts">${actions}</div>
      ${staff}
    </article>`;
}

async function handleDownloadPdf(orderId, btn) {
  btn.disabled = true;
  btn.classList.add('is-busy');
  try {
    await TechHubAPI.downloadReceipt(orderId);
    TechHubAPI.showToast(`#${orderId} buyurtma cheki yuklab olindi.`);
  } catch (err) {
    TechHubAPI.showToast(err.message, 'error');
  } finally {
    btn.disabled = false;
    btn.classList.remove('is-busy');
  }
}

async function handleCancelOrder(orderId) {
  const sure = await UI.ask({
    title: `#${orderId} buyurtma bekor qilinsinmi?`,
    text: 'Bekor qilingan buyurtmani qayta tiklab bo‘lmaydi, yangisini berish kerak bo‘ladi.',
    yes: 'Bekor qilish',
  });
  if (!sure) return;
  await send(`/orders/${orderId}/cancel/`, { method: 'POST' }, `#${orderId} buyurtma bekor qilindi.`);
}

async function handleUpdateOrder(orderId, payload) {
  await send(`/orders/${orderId}/`, { method: 'PATCH', body: JSON.stringify(payload) }, `#${orderId} buyurtma yangilandi.`);
}

async function send(endpoint, options, done) {
  try {
    const res = await TechHubAPI.request(endpoint, options);
    if (!res.ok) {
      TechHubAPI.showToast(await TechHubAPI.extractErrorMessage(res), 'error');
      return;
    }
    TechHubAPI.showToast(done);
    loadOrders();
  } catch {
    TechHubAPI.showToast('Saqlanmadi: internet aloqasi uzildi. Qayta urinib ko‘ring.', 'error');
  }
}

async function handleStaffSave(orderId) {
  const specVal = $(`spec-select-${orderId}`).value;
  await handleUpdateOrder(orderId, {
    specialist: specVal ? Number(specVal) : null,
    status: $(`status-select-${orderId}`).value,
  });
}
