// Cloudflare Pages version of server.js: security headers, the one form endpoint,
// redirects, and 410 Gone for every URL the old hacked WordPress served.

const LIVE_HOST = 'www.gig.live';
const FORM_NAMES = { contact: 'Contact form', join: 'Becoming a GIG person form', newsletter: 'Newsletter sign-up' };

// Only our own script runs. Vimeo is the one allowed frame; Google Fonts the one font host.
const CSP = [
  "default-src 'self'",
  "script-src 'self'",
  "style-src 'self' https://fonts.googleapis.com",
  "font-src https://fonts.gstatic.com",
  "img-src 'self' data:",
  "frame-src https://player.vimeo.com",
  "connect-src 'self'",
  "form-action 'self'",
  "base-uri 'none'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  'upgrade-insecure-requests',
].join('; ');

const SECURITY = {
  'content-security-policy': CSP,
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'strict-origin-when-cross-origin',
  'permissions-policy': 'camera=(), microphone=(), geolocation=()',
  'strict-transport-security': 'max-age=31536000; includeSubDomains',
  'cross-origin-opener-policy': 'same-origin',
};

// Old URLs that still mean something.
const REDIRECTS = { '/homepage/': '/' };

const json = (status, ok) => new Response(JSON.stringify({ ok }), { status, headers: { 'content-type': 'application/json' } });
const redirect = (to) => new Response(null, { status: 301, headers: { location: to } });

// shortcut: per-isolate memory, so limits are approximate across Cloudflare's edge. Add a Cloudflare rate-limit rule on /api/enquiry if spam gets through.
const hits = new Map();
function limited(ip) {
  const now = Date.now();
  const recent = (hits.get(ip) || []).filter((t) => now - t < 10 * 60 * 1000);
  recent.push(now);
  hits.set(ip, recent);
  return recent.length > 10;
}

const clean = (v, max) => String(v ?? '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim().slice(0, max);
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

// Plain-text email only: visitor input never becomes HTML. Retries twice on network or 5xx errors.
async function mailEnquiry(env, row, staging) {
  if (!env.RESEND_API_KEY || !env.MAIL_FROM) return 'off';
  const to = (env.MAIL_TO || 'hello@gig.live').split(',').map((s) => s.trim()).filter(Boolean);
  const lines = [
    `${FORM_NAMES[row.kind]} on ${staging ? 'the GIG preview site' : 'gig.live'}`,
    '',
    row.name && `Name: ${row.name}`,
    `Email: ${row.email}`,
    row.message && `\nMessage:\n${row.message}`,
    row.kind !== 'newsletter' && `\nPrivacy consent given: ${row.consent ? 'yes' : 'no'}`,
    `\nReceived: ${row.at}`,
  ].filter(Boolean);
  const body = JSON.stringify({
    from: env.MAIL_FROM,
    to,
    reply_to: row.email,
    subject: `${staging ? '[PREVIEW] ' : ''}${FORM_NAMES[row.kind]}${row.name ? `: ${row.name}` : ''}`.slice(0, 200),
    text: lines.join('\n'),
  });
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const r = await fetch(env.RESEND_URL || 'https://api.resend.com/emails', {
        method: 'POST',
        headers: { authorization: `Bearer ${env.RESEND_API_KEY}`, 'content-type': 'application/json' },
        body,
        signal: AbortSignal.timeout(10000),
      });
      if (r.ok) return 'sent';
      if (r.status < 500) return `rejected ${r.status}`;
    } catch {
      // network error: retry
    }
    await new Promise((ok) => setTimeout(ok, attempt * 1000));
  }
  return 'failed';
}

async function enquiry(request, env, staging) {
  const ip = request.headers.get('cf-connecting-ip') || '';
  if (limited(ip)) return json(429, false);
  const raw = await request.text();
  if (raw.length > 16 * 1024) return json(413, false);
  let d;
  try { d = JSON.parse(raw); } catch { return json(400, false); }
  // Honeypot filled: pretend success, store nothing.
  if (d.website) return json(200, true);
  const kind = ['contact', 'join', 'newsletter'].includes(d.kind) ? d.kind : null;
  const email = clean(d.email, 200);
  const row = { at: new Date().toISOString(), kind, name: clean(d.name, 120), email, message: clean(d.message, 4000), consent: d.consent === true };
  const valid = kind && EMAIL.test(email) && (kind === 'newsletter' || (row.name && row.message && row.consent));
  if (!valid) return json(400, false);

  // Optional KV copy, auto-deleted after 12 months to match the privacy policy.
  let stored = false;
  if (env.ENQUIRIES) {
    try {
      await env.ENQUIRIES.put(`${row.at}-${crypto.randomUUID()}`, JSON.stringify(row), { expirationTtl: 365 * 864e2 });
      stored = true;
    } catch (e) {
      console.log('enquiry KV write failed', String(e));
    }
  }
  const mail = await mailEnquiry(env, row, staging);
  console.log(`enquiry ${kind} stored=${stored} email ${mail}`);
  // Never tell a visitor it worked when the enquiry went nowhere.
  return stored || mail === 'sent' ? json(200, true) : json(500, false);
}

async function route(context) {
  const { request, env, next } = context;
  const url = new URL(request.url);
  const p = decodeURIComponent(url.pathname);
  const staging = url.hostname !== LIVE_HOST;

  if (url.hostname === 'gig.live') return redirect(`https://${LIVE_HOST}${url.pathname}${url.search}`);
  if (request.method === 'POST' && p === '/api/enquiry') return enquiry(request, env, staging);
  if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('Method not allowed', { status: 405 });

  if (p === '/robots.txt') {
    const txt = staging ? 'User-agent: *\nDisallow: /\n' : 'User-agent: *\nAllow: /\n';
    return new Response(txt, { headers: { 'content-type': 'text/plain; charset=utf-8' } });
  }
  if (p === '/healthz') return new Response('ok', { headers: { 'content-type': 'text/plain; charset=utf-8' } });
  if (p === '/404.html' || p.startsWith('/404/')) return gone(next, url);

  if (!p.endsWith('/') && !/\.[a-z0-9]+$/i.test(p)) return redirect(p + '/' + url.search);
  if (REDIRECTS[p]) return redirect(REDIRECTS[p]);
  if (p.startsWith('/people/') && p !== '/people/') return redirect('/people/');

  const res = await next();
  // Anything else is a leftover of the old site: tell crawlers it is gone for good.
  if (res.status === 404) return gone(next, url);
  return res;
}

async function gone(next, url) {
  const page = await next(new Request(new URL('/404/', url)));
  return new Response(page.body, { status: 410, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-cache' } });
}

export async function onRequest(context) {
  const res = await route(context);
  const out = new Response(res.body, res);
  for (const [k, v] of Object.entries(SECURITY)) out.headers.set(k, v);
  if (new URL(context.request.url).hostname !== LIVE_HOST) out.headers.set('x-robots-tag', 'noindex, nofollow');
  return out;
}
