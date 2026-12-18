/* ===== Mobile menu ===== */
const burger = document.getElementById('burger');
const menu = document.getElementById('menu');
burger.addEventListener('click', () => {
  const open = menu.classList.toggle('open');
  burger.setAttribute('aria-expanded', open);
});
menu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
  menu.classList.remove('open');
  burger.setAttribute('aria-expanded', 'false');
}));

/* ===== Scroll reveal (one observer for all .reveal sections) ===== */
const io = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
}, { threshold: 0.1 });
document.querySelectorAll('.reveal').forEach(el => io.observe(el));

/* ===== Active navigation highlighting ===== */
const links = [...menu.querySelectorAll('a')];
const spy = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      links.forEach(l => l.classList.toggle('active', l.getAttribute('href') === '#' + e.target.id));
    }
  });
}, { rootMargin: '-45% 0px -50% 0px' });
document.querySelectorAll('main section[id]').forEach(s => spy.observe(s));

/* ===== Back-to-top button ===== */
const topBtn = document.getElementById('top');
window.addEventListener('scroll', () => topBtn.classList.toggle('show', window.scrollY > 500), { passive: true });
topBtn.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));

document.getElementById('year').textContent = new Date().getFullYear();

/* ===== Contact form =====
   Sends the message to the backend (/api/contact), which saves it in SQLite and emails it.
   If no backend is reachable (for example a static preview), it opens the email app instead. */
const form = document.getElementById('form');
const status = document.getElementById('status');
const rules = {
  name:    v => v.trim().length >= 2 || 'Enter your name (2+ characters).',
  email:   v => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) || 'Enter a valid email address.',
  subject: v => v.trim().length >= 3 || 'Enter a subject (3+ characters).',
  message: v => v.trim().length >= 10 || 'Enter a message (10+ characters).'
};
function check(field) {
  const input = form.elements[field];
  const result = rules[field](input.value);
  document.getElementById('e-' + field).textContent = result === true ? '' : result;
  input.classList.toggle('invalid', result !== true);
  input.setAttribute('aria-invalid', result !== true);
  return result === true;
}
Object.keys(rules).forEach(f => form.elements[f].addEventListener('blur', () => check(f)));
form.addEventListener('submit', async e => {
  e.preventDefault();
  const ok = Object.keys(rules).map(check).every(Boolean);
  if (!ok) { status.textContent = ''; return; }
  const btn = form.querySelector('button[type=submit]');
  const data = Object.fromEntries(new FormData(form));
  btn.disabled = true; status.className = ''; status.textContent = 'Sending…';
  try {
    const res = await fetch('/api/contact', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data)
    });
    if (res.ok) {
      status.textContent = 'Thanks! Your message was sent. I’ll reply soon.';
      form.reset();
    } else if (res.status === 404 || res.status === 405) {
      throw new Error('no-backend');
    } else {
      status.className = 'bad';
      status.textContent = res.status === 429 ? 'Too many messages. Please try again later.' : 'Could not send. Please check your details and try again.';
    }
  } catch (err) {
    const body = encodeURIComponent(data.message + '\n\nFrom: ' + data.name + ' (' + data.email + ')');
    status.textContent = 'Opening your email app…';
    window.location.href = 'mailto:skrishna25122004@gmail.com?subject=' + encodeURIComponent(data.subject) + '&body=' + body;
  } finally { btn.disabled = false; }
});
