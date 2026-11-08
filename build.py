"""Build the GIG site into public/.

All copy is verbatim from gig.live (sanitised). Nothing from the old WordPress
install is copied: text was extracted and cleaned, images were re-encoded from
raw pixels. Run: python3 build.py
"""
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
PUB = ROOT / "public"
CONTENT = ROOT / "content"
YEAR = "2026"
ACADEMY = "/gig-academy/"

E = html.escape


# ───────────────────────── content ─────────────────────────

SERVICES = [
    {
        "slug": "commercial", "name": "Commercial",
        "blurb": "High-reach, deeply effective campaigns built on our commitment to growth, development, and education.",
        "home_img": "connect-home", "list_img": "connect-home2", "hero_img": "cover2-1-1",
        "lead_img": "gig-1", "sub": "We want to give back and make an impact", "sub_img": "gig-23",
        "body": [
            "Growth and development are the cornerstones of GIG Commercial. Whether we’re growing the sales channels and brand reach of our commercial partners, or growing the careers, income and education of our talented agents – we are completely committed to giving back, and making an impact.",
            "A huge key to our success has been our focus on education and the time we spend on it. We’re constantly upselling ourselves and our agents, and taking our commercial partners on the journey with us.",
            "Education, development, results. That’s GIG Commercial.",
        ],
    },
    {
        "slug": "fundraising", "name": "Fundraising",
        "blurb": "Providing people around the world with real opportunities to live full, meaningful lives - supporting the causes that matter to them.",
        "home_img": "fundraising-home-1", "list_img": "fundraising-home-1", "hero_img": "fundraising-hero-1",
        "lead_img": "fundraising-2-1", "sub": "truthful connections", "sub_img": "fundraising-1",
        "body": [
            "GIG Fundraising provides the platform and resources for effective and life-changing fundraising. We’ve built our committed team of fundraisers to excel in the field, engaging in education and development that means their activities have a considerable social impact.",
            "GIG Fundraising spreads to every corner of our businesses, giving every member of our team the opportunity to connect with the causes they feel passionate about.",
        ],
    },
    {
        "slug": "connect", "name": "Connect",
        "blurb": "Our highly trained call centre agents offer an enhanced customer service experience, creating on-the-phone moments for brand connection.",
        "home_img": "connect-home-2-1", "list_img": "group-3-1", "hero_img": "cover2-2",
        "lead_img": "1-1-1", "sub": "we communicate your brand passion", "sub_img": "connect-2-1-1",
        "body": [
            "Our call centres are a bit different – we give our operators the highest level of training, with a deep emphasis on enhancing customer experience at every turn.",
            "We focus on retention and quality control through an exceptional variety of sales and customer service activities – and we cover sales and outbound marketing requirements with proven results.",
        ],
    },
    {
        "slug": "retail", "name": "Retail",
        "blurb": "We find the prime shopping centre location for your brand - creating powerful moments of natural interaction with the audience you want to reach.",
        "home_img": "group-42-1", "list_img": "group-42-1", "hero_img": "hero-bg-service",
        "lead_img": "1-2", "sub": "Real connections between people", "sub_img": "connect-2-2",
        "body": [
            "We know how to channel the power of people-to-people conversations – GIG Retail gives you access to the best kiosks and pop up activations to reach audiences in shopping centres.",
            "We connect you to the customers you want to reach by planning and deploying in-person brand activations. We build in media and digital to add in a layer of mall media, ensuring that you’re getting the most impact (both on and offline) for your brand.",
        ],
    },
]

PEOPLE = [
    ("Teagan McAndrew", "Sales Partner", "teagan", "388201646",
     "I came in when I was 19 years old. I didn't have any sales experience at all. I fell in love with sales, completely changed my life. Traveled a lot, came back to my family, raised millions and millions of dollars for charity."),
    ("Jordan Morrison", "Team Leader", "2-1", "387929785",
     "It's pretty much taken me from the point where I felt like I'm no one and nothing to giving me a proper purpose and changing not only my life but the life of my friends and my family."),
    ("Barratt Kennett", "Sales Partner", "3-1", "387929416",
     "The best way to describe what it feels like to be a part of a family like this one is an overwhelming feeling of purpose. You get to do something you genuinely love, where it never actually feels like work."),
    ("Nicole Garces", "Executive Manager", "nicole-garces", "390688200",
     "What attracted me most about sales is the opportunity to talk to so many different people every single day. Its truly the passion I have. It's not sitting in the office, it's every day a different dynamic."),
    ("Cooper Cooper", "Team Leader", "1-1", "387930348",
     "This opportunity has changed my life in many ways. I’m just upgrading myself as a human being every day since I’m here. It’s just insane."),
    ("Luke Dann", "Executive Manager", "luke", "388202464",
     "I came from a military background. I think there was this atmosphere when I came in...Didn't really have any personal goal. But since I got here, even in my personal life I got more confidence to go my own way and to do what I always wanted to do but never would have."),
]

TEAM = [
    ("Danny Dimas", "Founder & Chief Executive Officer", "danny-2-scaled", "394178653"),
    ("James Wheable", "Chief Sales Officer", "james-w", None),
    ("Penny Macaronis", "Chief Relations Officer", "penny", None),
    ("Jenny Lanyon", "Chief Finance Officer", "jenny", None),
]

OFFICES = [
    ("Australia", "hello@gig.live", "Level 1, 20 Queensland Avenue Broadbeach Qld, 4218 AUSTRALIA"),
    ("Sydney", None, "Level 1, 558 Pacific Highway St Leonards NSW, 2065 AUSTRALIA"),
    ("USA", "hellousa@gig.live", "5345 Towne Square Drive, Suite 260 Plano, TX 75024 USA"),
    ("EU", "helloeu@gig.live", "Level 1, 4 St Stephens Green Dublin, D02PD25 IRELAND"),
    ("UK", "hellouk@gig.live", None),
]

SOCIAL = [
    ("Facebook", "https://www.facebook.com/whatsthegig/"),
    ("Instagram", "https://www.instagram.com/whatsthegig/"),
    ("LinkedIn", "https://www.linkedin.com/company/global-interactive-group/"),
]

NAV = [
    ("About", "/about-sales-and-marketing-agency/"),
    ("Services", "/services/"),
    ("People", "/people/"),
    ("Team", "/team/"),
    ("World", "/world/"),
    ("Careers", "https://careers.gig.live"),
    ("GIG Academy", ACADEMY),
]

APPOINTMENTS = {
    "gig-announces-new-general-manager-new-zealand",
    "gig-appoints-new-campaign-operations-manager-and-canterbury-general-manager",
    "gig-announces-a-change-in-leadership",
    "gig-appoints-new-vice-president-client-services-and-senior-client-relations-officer",
}

# Card excerpts as shown on gig.live's World grid.
EXCERPTS = {
    "the-positive-impact-of-supportive-work-environments-and-holistic-hr-practices": "The sales industry has long been known for a hardcore attitude towards […]",
    "face-to-face-connection-is-vital-and-effective": "What would our world be without face-to-face interaction? In the age of […]",
    "the-rise-of-brand-purpose": "Spending money on brands with purpose is more important to consumers than […]",
    "how-cultivating-relationships-helps-you-and-your-company-thrive": "It’s important to keep yourself anchored to people and communities outside of […]",
    "leader-the-power-of-the-role-model": "‘You can’t be what you can’t see’.",
    "an-introverts-guide-to-networking-why-making-connections-doesnt-have-to-be-hard-work": "Networkers!",
    "gig-appoints-new-vice-president-client-services-and-senior-client-relations-officer": "GiG is pleased to announce the appointments of Jean Broaddus and James […]",
    "gig-announces-a-change-in-leadership": "Today, GIG announces a change in the leadership team, Mark Gallen will be […]",
    "gig-appoints-new-campaign-operations-manager-and-canterbury-general-manager": "GIG is pleased to announce the appointments of Marisol Oyola and James […]",
}


# ───────────────────────── helpers ─────────────────────────

def img_name(url):
    """Map an old gig.live image URL to its re-encoded local webp name."""
    base = url.rsplit("/", 1)[-1]
    base = re.sub(r"-\d+x\d+(?=\.\w+$)", "", base)
    base = base.rsplit(".", 1)[0].lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return re.sub(r"-e1\d{9}\d*$", "", base)


def img(name, alt="", cls="", eager=False, sizes=None):
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return f'<img src="/assets/img/{name}.webp" alt="{E(alt)}"{c} {load}>'


def local_href(href):
    href = re.sub(r"^https?://(www\.)?gig\.live", "", href) or "/"
    return href


def inline(text):
    """Escape text, then turn [label](url) into links. Old gig.live links go relative."""
    out, pos = [], 0
    for m in re.finditer(r"\[([^\]]+)\]\(([^)\s]+)\)", text):
        out.append(E(text[pos:m.start()]))
        href = local_href(m.group(2))
        ext = href.startswith("http")
        rel = ' target="_blank" rel="noopener noreferrer"' if ext else ""
        out.append(f'<a href="{E(href)}"{rel}>{E(m.group(1))}</a>')
        pos = m.end()
    out.append(E(text[pos:]))
    return "".join(out)


def md_body(lines):
    """Tiny renderer for the cleaned markdown (headings, lists, images, paragraphs)."""
    out, in_list = [], False
    for line in lines:
        line = line.rstrip()
        if not line:
            continue
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line[2:])}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        m = re.match(r"^\[img ([^\]]*)\] (\S+)$", line)
        if m:
            out.append(f'<figure>{img(img_name(m.group(2)), m.group(1))}</figure>')
        elif line.startswith("#"):
            level = min(3, max(2, len(line) - len(line.lstrip("#"))))
            out.append(f"<h{level}>{inline(line.lstrip('#').strip())}</h{level}>")
        else:
            out.append(f"<p>{inline(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def article_lines(path):
    """Lines between the page title and the shared footer CTA image."""
    lines = path.read_text().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("# "))
    end = next(i for i, l in enumerate(lines) if "gig-10.jpg" in l and i > start)
    return lines[start], lines[start + 1:end]


def fmt_date(iso):
    y, m, d = iso.split("-")
    months = "January February March April May June July August September October November December".split()
    return f"{int(d)} {months[int(m) - 1]} {y}"


def undash(doc):
    """House rule: no em or en dashes in copy. Spaced dashes become commas."""
    return re.sub(r"\s[–—-]\s", ", ", doc).replace("–", "-").replace("—", "-")


def arrow():
    return '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 10h11m-4-4 4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def play_icon():
    return '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7 5.2v9.6a.6.6 0 0 0 .9.5l7.6-4.8a.6.6 0 0 0 0-1L7.9 4.7a.6.6 0 0 0-.9.5Z" fill="currentColor"/></svg>'


# ───────────────────────── stories ─────────────────────────

STORIES = json.loads((CONTENT / "stories.json").read_text())
for s in STORIES:
    title_line, body = article_lines(CONTENT / "stories" / f"{s['slug']}.md")
    hero = next(img_name(re.match(r"^\[img [^\]]*\] (\S+)", l).group(1)) for l in body if l.startswith("[img "))
    s["hero"] = hero
    s["body"] = [l for l in body if not (l.startswith("[img ") and img_name(l.split()[-1]) == hero)]
    s["cat"] = "appointments" if s["slug"] in APPOINTMENTS else "blog"
    s["excerpt"] = EXCERPTS.get(s["slug"]) or re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", next(l for l in s["body"] if l and not l.startswith(("[", "#"))))[:140].rsplit(" ", 1)[0] + " […]"
STORIES.sort(key=lambda s: s["date"], reverse=True)
# The homepage World strip on gig.live shows these three.
FEATURED = ["the-positive-impact-of-supportive-work-environments-and-holistic-hr-practices",
            "face-to-face-connection-is-vital-and-effective", "the-rise-of-brand-purpose"]


# ───────────────────────── layout ─────────────────────────

def header(active):
    links = "".join(
        f'<a href="{h}"{" aria-current=page" if h == active else ""}'
        f'{" target=_blank rel=noopener" if h.startswith("http") else ""}>{E(t)}</a>'
        for t, h in NAV
    )
    return f"""
<header class="site-header" data-header>
  <div class="bar">
    <a class="brand" href="/" aria-label="GIG home"><img src="/assets/gig-logo.svg" alt="GIG" width="52" height="33"></a>
    <nav class="nav" aria-label="Main">{links}</nav>
    <div class="bar-cta">
      <a class="btn btn-primary btn-sm" href="/contact/">Get in touch</a>
      <details class="menu">
        <summary aria-label="Menu"><span></span><span></span></summary>
        <nav class="menu-panel" aria-label="Mobile">{links}<a href="/contact/">Contact</a></nav>
      </details>
    </div>
  </div>
</header>"""


def footer():
    nav = "".join(f'<li><a href="{h}">{E(t)}</a></li>' for t, h in NAV + [("Contact", "/contact/")])
    mails = "".join(f'<li><span>{E(r)}</span><a href="mailto:{m}">{m}</a></li>' for r, m, _ in OFFICES if m)
    addrs = "".join(f"<li>{E(a)}</li>" for _, _, a in OFFICES if a)
    soc = "".join(f'<a href="{u}" target="_blank" rel="noopener noreferrer">{n}</a>' for n, u in SOCIAL)
    return f"""
<footer class="site-footer">
  <div class="wrap">
    <div class="news-band">
      <div class="news-copy">
        <h4>Newsletter</h4>
        <p>Join our newsletter to stay in touch with latest news</p>
      </div>
      <form class="news-form" data-form="newsletter" novalidate>
        <div class="news-field">
          <label class="sr" for="nl-email">Add your email</label>
          <input id="nl-email" name="email" type="email" placeholder="Add your email" autocomplete="email" required maxlength="200">
          <input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
          <button class="btn btn-primary" type="submit">Subscribe {arrow()}</button>
        </div>
        <p class="form-msg" role="status"></p>
      </form>
    </div>
  </div>
  <div class="wrap foot-grid">
    <div class="foot-brand">
      <img src="/assets/gig-logo.svg" alt="GIG" width="64" height="40">
      <p>We create real conversations that connect brands with people.</p>
      <div class="social">{soc}</div>
    </div>
    <div><h4>Navigation</h4><ul>{nav}</ul></div>
    <div><h4>Contact</h4><ul class="mails">{mails}</ul></div>
    <div><h4>Address</h4><ul class="addr">{addrs}</ul></div>
  </div>
  <div class="wrap foot-base">
    <span>© {YEAR} gig - all rights reserved</span>
    <a href="/privacy-policy/">Privacy Policy</a>
  </div>
</footer>
<div class="video-modal" data-video-modal hidden>
  <div class="video-box"><button class="video-close" data-video-close aria-label="Close video">×</button><div class="video-frame" data-video-frame></div></div>
</div>"""


def ver(asset):
    """Content hash for cache busting: assets are cached a week, so every change gets a new URL."""
    return hashlib.md5((PUB / asset.lstrip("/")).read_bytes()).hexdigest()[:8]


def page(path, title, desc, body, active=None):
    canonical = f"https://www.gig.live{path}"
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="https://www.gig.live/assets/img/hero-bg-home.webp">
<meta name="theme-color" content="#fcf9f8">
<link rel="icon" href="/assets/gig-logo.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css?v={ver('/assets/site.css')}">
<script src="/assets/site.js?v={ver('/assets/site.js')}" defer></script>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{header(active)}
<main id="main">
{body}
</main>
{footer()}
</body>
</html>
"""
    doc = undash(doc)
    out = PUB / path.strip("/") / "index.html" if path != "/" else PUB / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)


# ───────────────────────── shared sections ─────────────────────────

def heading(eyebrow, title, accent=None, sub=None, align="center", tag="h2"):
    acc = f'<br><span class="brand-text">{E(accent)}</span>' if accent else ""
    s = f"<p class=\"lede\">{E(sub)}</p>" if sub else ""
    eb = f'<span class="eyebrow">{E(eyebrow)}</span>' if eyebrow else ""
    return f'<div class="heading {align} reveal">{eb}<{tag}>{E(title)}{acc}</{tag}>{s}</div>'


def page_hero(eyebrow, title, accent, sub, photo):
    return f"""
<section class="page-hero">
  <div class="wrap hero-split">
    <div class="hero-copy">
      <span class="eyebrow rise">{E(eyebrow)}</span>
      <h1 class="rise d1">{E(title)}{f'<br><span class="brand-text">{E(accent)}</span>' if accent else ''}</h1>
      <p class="hero-sub rise d2">{E(sub)}</p>
    </div>
    <div class="hero-photo rise d3">{img(photo, "", eager=True)}</div>
  </div>
</section>"""


def story_card(s):
    return f"""
<article class="story-card reveal" data-cat="{s['cat']}">
  <a class="story-thumb" href="/stories/{s['slug']}/" tabindex="-1" aria-hidden="true">{img(s['hero'])}</a>
  <div class="story-meta"><span class="tag">{"Appointments" if s["cat"] == "appointments" else "Blog Articles"}</span></div>
  <h3><a href="/stories/{s['slug']}/">{E(s['title'])}</a></h3>
  <p>{E(s['excerpt'])}</p>
  <a class="read-more" href="/stories/{s['slug']}/">Read more {arrow()}</a>
</article>"""


def world_strip(exclude=None):
    picks = [s for slug in FEATURED for s in STORIES if s["slug"] == slug and slug != exclude][:3]
    cards = "".join(story_card(s) for s in picks)
    return f"""
<section class="section">
  <div class="wrap">
    {heading("World", "News and articles from the", "brand frontline", "We’re always looking for ways to make a difference. This is what’s going on in our world right now.")}
    <div class="story-grid">{cards}</div>
    <div class="center mt"><a class="btn btn-secondary" href="/world/">All Stories {arrow()}</a></div>
  </div>
</section>"""


def careers_band():
    return f"""
<section class="section">
  <div class="wrap careers-band reveal">
    <div>
      <span class="eyebrow">Careers</span>
      <h2>Join the <span class="brand-text">team</span></h2>
      <p>No experience needed. We train you and pay you from your first shift.</p>
    </div>
    <a class="btn btn-primary" href="https://careers.gig.live">See careers at GIG {arrow()}</a>
  </div>
</section>"""


def cta_band():
    return f"""
<section class="section cta-wrap">
  <div class="wrap">
    <div class="cta-band reveal">
      {img("gig-10", "", "cta-photo cta-a")}{img("gig-9", "", "cta-photo cta-b")}
      <div class="cta-copy">
        <h2>Be a difference<br><span>maker</span></h2>
        <p>You’ve got ideas? We want to hear them. Let’s chat.</p>
        <a class="btn btn-light" href="/contact/">Get in touch {arrow()}</a>
      </div>
    </div>
  </div>
</section>"""


def enquiry_form(kind, button="Send message"):
    return f"""
<form class="enquiry" data-form="{kind}" novalidate>
  <div class="field"><label for="{kind}-name">Your name</label><input id="{kind}-name" name="name" autocomplete="name" required maxlength="120"></div>
  <div class="field"><label for="{kind}-email">E-mail</label><input id="{kind}-email" name="email" type="email" autocomplete="email" required maxlength="200"></div>
  <div class="field"><label for="{kind}-msg">Your message</label><textarea id="{kind}-msg" name="message" rows="5" required maxlength="4000"></textarea></div>
  <input class="hp" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
  <label class="consent"><input type="checkbox" name="consent" required> <span>I authorise the processing of personal data according to the <a href="/privacy-policy/">Privacy Policy</a></span></label>
  <button class="btn btn-primary" type="submit">{button} {arrow()}</button>
  <p class="form-msg" role="status"></p>
</form>"""


def person_tile(name, role, photo, vimeo, quote=None):
    q = f"<blockquote>“{E(quote)}”</blockquote>" if quote else ""
    media = img(photo, name)
    if vimeo:
        media = f'<button class="person-media" data-vimeo="{vimeo}" aria-label="Play {E(name)} video">{media}<span class="play">{play_icon()}</span></button>'
    else:
        media = f'<div class="person-media">{media}</div>'
    return f'<article class="person reveal">{media}<div class="person-body"><h3>{E(name)}</h3><span class="role">{E(role)}</span>{q}</div></article>'


# ───────────────────────── pages ─────────────────────────

def home():
    services = "".join(f"""
      <a class="svc-card reveal" href="/services/{s['slug']}/">
        <div class="svc-img">{img(s['home_img'], s['name'])}</div>
        <div class="svc-body"><h3>{s['name']}</h3><p>{E(s['blurb'])}</p><span class="round">{arrow()}</span></div>
      </a>""" for s in SERVICES)
    tabs = "".join(
        f'<button role="tab" id="tab-{i}" aria-controls="panel-{i}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">'
        f'{img(p[2], "", "tab-av")}<span><strong>{E(p[0])}</strong><small>{E(p[1])}</small></span></button>'
        for i, p in enumerate(PEOPLE[:3]))
    panels = "".join(f"""
      <div class="tab-panel" role="tabpanel" id="panel-{i}" aria-labelledby="tab-{i}"{"" if i == 0 else " hidden"}>
        <button class="panel-media" data-vimeo="{p[3]}" aria-label="Play {E(p[0])} video">{img(p[2], p[0])}<span class="play">{play_icon()}</span></button>
        <div class="panel-copy"><blockquote>“{E(p[4])}”</blockquote><h3>{E(p[0])}</h3><span class="role">{E(p[1])}</span></div>
      </div>""" for i, p in enumerate(PEOPLE[:3]))
    body = f"""
<section class="hero">
  <div class="wrap hero-inner">
    <h1 class="rise">Believing in the power<br><span class="brand-text">of people</span></h1>
    <p class="hero-sub rise d1">We create real conversations that connect brands with people.</p>
    <div class="hero-ctas rise d3">
      <button class="btn btn-primary" data-vimeo="394442789">{play_icon()} Play</button>
      <a class="btn btn-secondary" href="/contact/">Get in touch</a>
    </div>
    <p class="hero-note rise d4">Commercial <i></i> Fundraising <i></i> Connect <i></i> Retail</p>
  </div>
</section>

<section class="section">
  <div class="wrap split">
    <div class="split-copy reveal">
      <span class="eyebrow">Purpose</span>
      <h2>Our mission is to make people-to-people marketing <span class="brand-text">a powerful force for connection</span></h2>
      <p>Our mission is to make people-to-people marketing a powerful force for connection as it could and should be. We educate, engage, and empower every single member of our agent network to live their lives and work to their fullest potential.</p>
      <p>We stand for a kind of marketing that is built on real connection – between businesses and customers, between us and our team and between our team and the brands they represent. A connection rooted in truth and authenticity, pride and passion.</p>
      <a class="btn btn-secondary" href="/about-sales-and-marketing-agency/">Learn more {arrow()}</a>
    </div>
    <div class="split-media reveal">{img("gig-1", "Purpose")}</div>
  </div>
</section>

<section class="section tint">
  <div class="wrap">
    {heading("Services", "Connecting People", "to brands", "In-person marketing is one of the most powerful sales tools on the planet. We’ve built a global community of individuals who know how to engage in a way that is positive and memorable. Creating relationships and building businesses.")}
    <div class="svc-grid">{services}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    {heading("People", "Talent?", "Meet opportunity", "Our superpower is the people we hire, and what we do to empower them. Meet our engagement experts.")}
    <div class="tabs reveal" data-tabs>
      <div class="tab-list" role="tablist" aria-label="Our people">{tabs}</div>
      <div class="tab-stage">{panels}</div>
    </div>
    <div class="center mt"><a class="btn btn-secondary" href="/people/">Meet our people {arrow()}</a></div>
  </div>
</section>
{world_strip()}
{cta_band()}"""
    page("/", "GIG | Believing in the power of people",
         "We create real conversations that connect brands with people. People-to-people marketing across Commercial, Fundraising, Connect and Retail.", body, "/")


def about():
    body = f"""
{page_hero("About GIG", "We empower every individual and brand we work with to", "thrive and be difference makers.", "GIG believes in investing in people, changing lives for the better, and making a difference in our World.", "hero-bg-about")}
<section class="section">
  <div class="wrap split">
    <div class="split-copy reveal">
      <span class="eyebrow">About</span>
      <h2>Establish relationships <span class="brand-text">and credibility</span></h2>
      <p>People-to-people marketing has the power to create moments of genuine connection and real conversation. These authentic moments are good for our customers, our agents, and good for the brands we work with.</p>
    </div>
    <div class="split-media duo reveal">{img("gig-12")}{img("gig-11")}</div>
  </div>
</section>
<section class="facts-wrap">
  <div class="wrap">
    <dl class="facts reveal">
      <div><dt>2002</dt><dd>The year we started on the Gold Coast</dd></div>
      <div><dt>5</dt><dd>Countries our teams work in every day</dd></div>
      <div><dt>50+</dt><dd>Nonprofits we raise regular giving for</dd></div>
      <div><dt>4</dt><dd>Divisions under one operating standard</dd></div>
    </dl>
  </div>
</section>
<section class="section tint">
  <div class="wrap split flip">
    <div class="split-copy reveal">
      <span class="eyebrow">People</span>
      <h2>People are at the heart <span class="brand-text">of everything</span></h2>
      <p>When you put the human back into marketing, not only are you more effective, but you make a positive impact on everyone you work with, everyone working for you, and the wider World around you.</p>
    </div>
    <div class="split-media reveal">{img("gig-13")}</div>
  </div>
</section>
<section class="section">
  <div class="wrap split">
    <div class="split-copy reveal">
      <span class="eyebrow">About</span>
      <h2>Educate, Engage, <span class="brand-text">Empower</span></h2>
      <p>When we take on agents, we’re looking for people ready to build a career, ready to grab that opportunity for development and education with both hands. That quality, passion and dedication affects every person they interact with, and spreads through every aspect of the GIG network. We strive to give our team the opportunities to flourish, our clients the opportunity to grow, and our customers the opportunity to be marketed to in a way that feels good. We educate, we engage and we empower.</p>
    </div>
    <div class="split-media reveal">{img("educate-engage-empower", "Educate, Engage, Empower")}</div>
  </div>
</section>
{careers_band()}
{cta_band()}"""
    page("/about-sales-and-marketing-agency/", "About GIG | Sales and marketing agency",
         "We empower every individual and brand we work with to thrive and be difference makers.", body, "/about-sales-and-marketing-agency/")


def services():
    rows = "".join(f"""
    <a class="svc-row reveal" href="/services/{s['slug']}/">
      <div class="svc-row-img">{img(s['list_img'], s['name'])}</div>
      <div class="svc-row-copy"><span class="eyebrow">GIG {s['name']}</span><h3>{s['name']}</h3><p>{E(s['blurb'])}</p><span class="link">Learn more {arrow()}</span></div>
    </a>""" for s in SERVICES)
    body = f"""
{page_hero("Services", "We believe in", "the power of people.", "GIG brings together industry-leading services in people-to-people marketing.", "services")}
<section class="section">
  <div class="wrap">
    {heading("Services", "Our companies", None, "GIG brings together industry-leading services in people-to-people marketing. We work with brands seeking authentic interaction with their audience – and we make it happen. It’s all about starting a new conversation, and making a difference.")}
    <div class="svc-rows">{rows}</div>
  </div>
</section>
{world_strip()}
{cta_band()}"""
    page("/services/", "Services | GIG", "Commercial, Fundraising, Connect and Retail. Industry-leading services in people-to-people marketing.", body, "/services/")


def service_detail(s):
    body_p = "".join(f"<p>{E(p)}</p>" for p in s["body"])
    others = "".join(
        f'<a class="mini-svc" href="/services/{o["slug"]}/">{img(o["list_img"], o["name"])}<span>{o["name"]}</span><span class="round">{arrow()}</span></a>'
        for o in SERVICES if o["slug"] != s["slug"])
    body = f"""
{page_hero(f"GIG {s['name']}", s['name'], None, s['blurb'], s['lead_img'])}
<section class="section">
  <div class="wrap split">
    <div class="split-copy reveal">
      <span class="eyebrow">GIG {s['name']}</span>
      <h2 class="cap">{E(s['sub'])}</h2>
      {body_p}
      <a class="btn btn-primary" href="/contact/">Get in touch {arrow()}</a>
    </div>
    <div class="split-media reveal">{img(s['sub_img'])}</div>
  </div>
</section>
<section class="section tint">
  <div class="wrap">
    {heading("Services", "Our companies")}
    <div class="mini-grid reveal">{others}</div>
  </div>
</section>
{world_strip()}
{cta_band()}"""
    page(f"/services/{s['slug']}/", f"GIG {s['name']} | Services", s["blurb"], body, "/services/")


def people():
    tiles = "".join(person_tile(n, r, p, v, q) for n, r, p, v, q in PEOPLE)
    body = f"""
{page_hero("GIG People", "We invest in the power of people.", "That’s how we make a difference", "Empowering the people we work with is essential to who we are and what we believe in.", "hero-bg-people2")}
<section class="section">
  <div class="wrap">
    {heading("GIG People", "People", None, "Empowering the people we work with is essential to who we are and what we believe in. We want to share some of their stories with you. Show you how individual lives can be positively changed when trusted and inspired.")}
    <div class="people-grid">{tiles}</div>
  </div>
</section>
<section class="section tint" id="join">
  <div class="wrap form-split">
    <div class="reveal">
      <span class="eyebrow">People</span>
      <h2>Becoming a <span class="brand-text">GIG person</span></h2>
      <p class="lede left">Come and be in our community. We are all about finding people with a spark - and giving them what they need to light up.</p>
    </div>
    <div class="form-card reveal">{enquiry_form("join")}</div>
  </div>
</section>
{world_strip()}
{cta_band()}"""
    page("/people/", "GIG People | Talent? Meet opportunity", "We invest in the power of people. That’s how we make a difference.", body, "/people/")


def team():
    tiles = "".join(person_tile(n, r, p, v) for n, r, p, v in TEAM)
    body = f"""
{page_hero("The Team", "The people on our team", "make GIG what it is.", "The authenticity and integrity we strive for starts here.", "hero-bg-contact")}
<section class="section">
  <div class="wrap">
    {heading("The Team", "Team", None, "We believe that changing and improving people’s lives can be built in to every layer of your business; your team, your agents, your clients, your customers. Our executive team are a big part of this commitment to a positive company culture. The authenticity and integrity we strive for starts here.")}
    <div class="team-grid">{tiles}</div>
  </div>
</section>
{world_strip()}
{cta_band()}"""
    page("/team/", "The Team | GIG", "The people on our team make GIG what it is.", body, "/team/")


def world():
    cards = "".join(story_card(s) for s in STORIES)
    body = f"""
{page_hero("GIG World", "We’re always looking for ways", "to make an impact.", "This is what’s going on in our World right now.", "hero-bg-world")}
<section class="section">
  <div class="wrap">
    {heading("GIG World", "World", None, "From GIG Fundraising news to exciting activation events and inspiring stories from our agent and client network, this is what’s going on in the world of GIG.")}
    <div class="filters reveal" role="group" aria-label="Filter stories" data-filters>
      <button aria-pressed="true" data-filter="all">All</button>
      <button aria-pressed="false" data-filter="appointments">Appointments</button>
      <button aria-pressed="false" data-filter="blog">Blog Articles</button>
    </div>
    <div class="story-grid" data-story-grid>{cards}</div>
  </div>
</section>
{cta_band()}"""
    page("/world/", "GIG World | News and articles", "News and articles from the brand frontline.", body, "/world/")


def story(s):
    idx = STORIES.index(s)
    nxt = STORIES[(idx + 1) % len(STORIES)]
    body = f"""
<article class="story">
  <div class="wrap narrow">
    <a class="back" href="/world/">← All stories</a>
    <div class="story-meta"><span class="tag">{"Appointments" if s["cat"] == "appointments" else "Blog Articles"}</span></div>
    <h1>{E(s['title'])}</h1>
  </div>
  <div class="wrap story-hero">{img(s['hero'], s['title'], eager=True)}</div>
  <div class="wrap narrow prose">{md_body(s['body'])}</div>
  <div class="wrap narrow">
    <a class="next-story" href="/stories/{nxt['slug']}/"><span class="eyebrow">Next story</span><strong>{E(nxt['title'])}</strong><span class="round">{arrow()}</span></a>
  </div>
</article>
{world_strip(exclude=s['slug'])}
{cta_band()}"""
    page(f"/stories/{s['slug']}/", f"{s['title']} | GIG World", s["excerpt"].replace(" […]", "").replace("[…]", ""), body, "/world/")


def contact():
    offices = "".join(
        f'<div class="office"><span class="eyebrow">{E(r)}</span>{f"<a href=\"mailto:{m}\">{m}</a>" if m else ""}{f"<p>{E(a)}</p>" if a else ""}</div>'
        for r, m, a in OFFICES)
    body = f"""
{page_hero("Contact", "Talk", "to us", "If you have a question, comment or feedback for us please fill out the short form below and a member of our team will get back to you.", "hero-bg-contact")}
<section class="section">
  <div class="wrap form-split">
    <div class="reveal">
      <span class="eyebrow">Get in touch</span>
      <h2>Get <span class="brand-text">in touch</span></h2>
      <p class="lede left">If you have a question, comment or feedback for us please fill out the short form below and a member of our team will get back to you.</p>
      <div class="offices">{offices}</div>
    </div>
    <div class="form-card reveal">{enquiry_form("contact")}</div>
  </div>
</section>
{world_strip()}"""
    page("/contact/", "Contact | GIG", "Talk to us. GIG offices in Australia, the USA and Ireland.", body, "/contact/")


def privacy():
    _, lines = article_lines(CONTENT / "privacy-policy.md")
    body = f"""
<section class="legal">
  <div class="wrap narrow">
    <span class="eyebrow">Legal</span>
    <h1>Privacy Policy</h1>
    <div class="prose">{md_body(lines)}</div>
  </div>
</section>"""
    page("/privacy-policy/", "Privacy Policy | GIG", "How Global Interactive Group Pty Ltd (GIG) uses Personally Identifiable Information.", body)


def academy():
    body = f"""
<section class="hero small">
  <div class="wrap hero-inner">
    <span class="eyebrow rise">GIG Academy</span>
    <h1 class="rise d1">Coming<br><span class="brand-text">soon.</span></h1>
    <div class="hero-ctas rise d2"><a class="btn btn-primary" href="/">Go home</a><a class="btn btn-secondary" href="/contact/">Get in touch</a></div>
  </div>
</section>"""
    page("/gig-academy/", "GIG Academy | Coming soon", "GIG Academy is coming soon.", body, "/gig-academy/")


def not_found():
    body = f"""
<section class="hero small">
  <div class="wrap hero-inner">
    <h1 class="rise">This page<br><span class="brand-text">isn’t here.</span></h1>
    <p class="hero-sub rise">It may have moved or no longer exists.</p>
    <div class="hero-ctas rise"><a class="btn btn-primary" href="/">Go home</a><a class="btn btn-secondary" href="/contact/">Get in touch</a></div>
  </div>
</section>"""
    page("/404/", "Page not found | GIG", "This page isn’t here.", body)


if __name__ == "__main__":
    home(); about(); services(); people(); team(); world(); contact(); privacy(); academy(); not_found()
    for s in SERVICES:
        service_detail(s)
    for s in STORIES:
        story(s)
    print("built", sum(1 for _ in PUB.rglob("index.html")), "pages")
