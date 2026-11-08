// GIG site behaviour: header shadow, scroll reveal, people tabs, Vimeo modal,
// World filter, form submit. No third-party code.
document.documentElement.classList.add('js');

const header = document.querySelector('[data-header]');
const onScroll = () => header && header.classList.toggle('scrolled', window.scrollY > 8);
onScroll();
window.addEventListener('scroll', onScroll, { passive: true });

// Reveal on scroll
const io = 'IntersectionObserver' in window
  ? new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
    }, { rootMargin: '0px 0px -8% 0px' })
  : null;
document.querySelectorAll('.reveal').forEach((el) => (io ? io.observe(el) : el.classList.add('in')));

// Close the mobile menu after picking a link
document.querySelectorAll('.menu-panel a').forEach((a) =>
  a.addEventListener('click', () => a.closest('details').removeAttribute('open')));

// People tabs (arrow keys move between tabs)
document.querySelectorAll('[data-tabs]').forEach((root) => {
  const tabs = [...root.querySelectorAll('[role="tab"]')];
  const select = (tab) => {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
  };
  tabs.forEach((t, i) => {
    t.addEventListener('click', () => select(t));
    t.addEventListener('keydown', (e) => {
      const step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      const next = tabs[(i + step + tabs.length) % tabs.length];
      next.focus();
      select(next);
    });
  });
});

// Vimeo modal. Only numeric ids reach the iframe src.
const modal = document.querySelector('[data-video-modal]');
const frame = modal && modal.querySelector('[data-video-frame]');
let lastFocus = null;
const closeVideo = () => {
  if (!modal || modal.hidden) return;
  modal.hidden = true;
  frame.replaceChildren();
  document.body.style.overflow = '';
  if (lastFocus) lastFocus.focus();
};
document.querySelectorAll('[data-vimeo]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const id = btn.dataset.vimeo;
    if (!/^\d+$/.test(id) || !modal) return;
    lastFocus = btn;
    const iframe = document.createElement('iframe');
    iframe.src = `https://player.vimeo.com/video/${id}?autoplay=1&dnt=1&title=0&byline=0&portrait=0`;
    iframe.allow = 'autoplay; fullscreen; picture-in-picture';
    iframe.allowFullscreen = true;
    iframe.title = btn.getAttribute('aria-label') || 'Video';
    frame.replaceChildren(iframe);
    modal.hidden = false;
    document.body.style.overflow = 'hidden';
    modal.querySelector('[data-video-close]').focus();
  });
});
if (modal) {
  modal.addEventListener('click', (e) => { if (e.target === modal || e.target.closest('[data-video-close]')) closeVideo(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeVideo(); });
}

// World filter
const grid = document.querySelector('[data-story-grid]');
document.querySelectorAll('[data-filters] button').forEach((b, _, all) => {
  b.addEventListener('click', () => {
    all.forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    const f = b.dataset.filter;
    grid.querySelectorAll('[data-cat]').forEach((card) => {
      card.hidden = f !== 'all' && card.dataset.cat !== f;
      card.classList.add('in');
    });
  });
});

// Forms
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
document.querySelectorAll('[data-form]').forEach((form) => {
  const msg = form.querySelector('.form-msg');
  const say = (text, kind) => { msg.textContent = text; msg.className = `form-msg ${kind}`; };
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    data.kind = form.dataset.form;
    data.consent = form.querySelector('[name="consent"]')?.checked ?? true;
    if (!EMAIL.test(data.email || '')) return say('Please enter a valid email.', 'err');
    if (data.kind !== 'newsletter') {
      if (!(data.name || '').trim() || !(data.message || '').trim()) return say('Please fill in every field.', 'err');
      if (!data.consent) return say('Please tick the privacy box so we can reply.', 'err');
    }
    const btn = form.querySelector('[type="submit"]');
    btn.disabled = true;
    try {
      const res = await fetch('/api/enquiry', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(data),
      });
      if (!res.ok) throw new Error(String(res.status));
      form.reset();
      say(data.kind === 'newsletter' ? 'Thanks, you’re on the list.' : 'Thanks. A member of our team will get back to you.', 'ok');
    } catch {
      say('Something went wrong. Please email hello@gig.live.', 'err');
    } finally {
      btn.disabled = false;
    }
  });
});
