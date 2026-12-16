/* TechHub boshqaruv paneli: rasm tanlash, summa yozish, saqlanmagan o'zgarishlar. */
(() => {
  'use strict';
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  /* ---------- Rasm maydoni ---------- */
  const dropPicture = (pic) => {
    pic.querySelector('.pic__img')?.remove();
    pic.classList.remove('pic--has');
  };
  const showPicture = (pic, src) => {
    let img = pic.querySelector('.pic__img');
    if (!img) {
      img = new Image();
      img.className = 'pic__img';
      img.alt = '';
      pic.querySelector('.pic__hint').before(img);
    }
    img.src = src;
    pic.classList.add('pic--has', 'pic--new');
  };
  const onBroken = (img) => {
    const pic = img.closest('[data-pic]');
    if (pic) dropPicture(pic); // fayli yo'qolgan rasm: yana "Rasm tanlash" chiqadi
    else if (img.matches('.who__pic')) img.style.visibility = 'hidden';
  };
  document.addEventListener('error', (e) => {
    if (e.target instanceof HTMLImageElement) onBroken(e.target);
  }, true);
  $$('img').forEach((img) => { if (img.complete && !img.naturalWidth && img.getAttribute('src')) onBroken(img); });

  document.addEventListener('change', (e) => {
    const pic = e.target.type === 'file' && e.target.closest('[data-pic]');
    if (!pic) return;
    const file = e.target.files[0];
    if (file) showPicture(pic, URL.createObjectURL(file));
  });

  /* ---------- Summa: 5739000 -> 5 739 000 ---------- */
  const groupDigits = (text) => {
    const [whole, ...rest] = text.replace(/[^\d.,]/g, '').split(/[.,]/);
    const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
    return rest.length ? `${grouped},${rest.join('').slice(0, 2)}` : grouped;
  };
  document.addEventListener('input', (e) => {
    const field = e.target;
    if (!field.matches?.('[data-money]')) return;
    // Kursor o'zidan oldingi raqamlar soni bo'yicha joyida qoladi
    const before = field.value.slice(0, field.selectionStart).replace(/[^\d.,]/g, '').length;
    field.value = groupDigits(field.value);
    let at = 0;
    for (let seen = 0; at < field.value.length && seen < before; at += 1) {
      if (/[\d.,]/.test(field.value[at])) seen += 1;
    }
    field.setSelectionRange(at, at);
  });

  /* ---------- Ochiladigan menyular: bittasi ochiq turadi ---------- */
  const drops = $$('[data-drop]');
  drops.forEach((drop) => drop.addEventListener('toggle', () => {
    if (drop.open) drops.forEach((other) => { if (other !== drop) other.open = false; });
  }));
  document.addEventListener('click', (e) => {
    drops.forEach((drop) => { if (drop.open && !drop.contains(e.target)) drop.open = false; });
  });
  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    drops.filter((drop) => drop.open).forEach((drop) => {
      drop.open = false;
      drop.querySelector('summary').focus();
    });
  });

  /* ---------- Telefonda jadval qatori kartochkaga aylanadi: ustun nomlari katakka ko'chadi ---------- */
  const table = document.getElementById('result_list');
  if (table) {
    const names = $$('thead th', table).map((th) => th.querySelector('.text')?.textContent.trim() || '');
    $$('tbody tr', table).forEach((row) => [...row.children].forEach((cell, i) => {
      if (names[i]) cell.dataset.name = names[i];
    }));
  }

  /* ---------- Ro'yxatdagi saqlanmagan o'zgarishlar ---------- */
  const list = document.getElementById('changelist-form');
  const save = list?.querySelector('.changelist-footer [name="_save"]');
  if (save) {
    const note = document.createElement('p');
    note.className = 'unsaved';
    note.setAttribute('role', 'status');
    save.before(note);
    const changed = (field) => {
      if (field.type === 'file') return field.files.length > 0;
      if (field.type === 'checkbox') return field.checked !== field.defaultChecked;
      return field.value !== field.defaultValue;
    };
    const count = () => $$('tbody tr', list).filter((row) =>
      $$('input:not(.action-select):not([type=hidden]), select, textarea', row).some(changed)).length;
    let leaving = false;
    const refresh = () => {
      const n = count();
      list.classList.toggle('is-dirty', n > 0);
      note.textContent = n ? `${n} ta qatorda o'zgarish bor, hali saqlanmagan` : '';
    };
    list.addEventListener('input', refresh);
    list.addEventListener('change', refresh);
    list.addEventListener('submit', () => { leaving = true; });
    window.addEventListener('beforeunload', (e) => { if (!leaving && count()) e.preventDefault(); });
    window.addEventListener('pageshow', refresh);
  }

  /* ---------- To'lov tugmalari: formadagi boshqa o'zgarishlar bilan birga saqlaydi ---------- */
  $$('[data-pay]').forEach((button) => {
    const form = button.closest('form');
    const submit = form?.querySelector('[name="_continue"]');
    if (!submit) { button.hidden = true; return; } // faqat ko'rish huquqi bor
    button.addEventListener('click', () => {
      const choice = document.createElement('input');
      Object.assign(choice, { type: 'hidden', name: 'pay', value: button.dataset.pay });
      form.append(choice);
      form.requestSubmit(submit);
      choice.remove();
    });
  });

  /* ---------- Kirish sahifasi ---------- */
  const login = document.getElementById('login-form');
  if (login) {
    const phone = login.querySelector('[name="username"]');
    const pass = login.querySelector('[name="password"]');
    phone.placeholder = '+998 90 123 45 67';
    phone.inputMode = 'tel';
    login.addEventListener('submit', () => {
      const digits = phone.value.replace(/\D/g, '');
      if (digits.length === 9) phone.value = `+998${digits}`;
      else if (digits.length === 12 && digits.startsWith('998')) phone.value = `+${digits}`;
    });
    const eye = login.querySelector('[data-eye]');
    eye.addEventListener('click', () => {
      const show = pass.type === 'password';
      pass.type = show ? 'text' : 'password';
      eye.setAttribute('aria-pressed', show);
      pass.focus();
    });
  }
})();
