"""Security gate for the GIG site. Fails (exit 1) on anything from the gig.live hack.

Checks every file under the given folders (default: public, content, build.py, server.js):
  1. Known indicators from the 2023-2026 gig.live compromise (hosts, spam terms).
  2. Script tags: only /assets/site.js may load. No inline <script>, no on*= handlers,
     no <iframe>/<object>/<embed> in HTML, no javascript: URLs.
  3. Risky JS: eval, new Function, document.write, atob, string timers.
  4. Every external URL must be on the allowlist below.
  5. Images: real WebP, and the file ends exactly where the image ends (no hidden payload).

Usage: python3 scan.py [path ...]
Self-test against the captured hacked pages: python3 scan.py --expect-fail <dir>
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent

# Everything seen in the hacked WordPress (REST content, rendered pages, 641 spam posts).
INDICATORS = [
    "tandartsenpraktijkneel", "include2.js", "dentalia",
    "affordable-papers", "essaywriters", "smart.reviews", "writemypapers", "1ws.com",
    "777extraslot", "mybaccaratguide", "cricket-player.com", "play-keno",
    "1xbet", "22bet", "betwinner", "melbet", "888casino", "bet9ja",
]

ALLOWED_HOSTS = {
    "www.gig.live", "gig.live", "gig.academy", "careers.gig.live",
    "fonts.googleapis.com", "fonts.gstatic.com", "player.vimeo.com",
    "www.facebook.com", "www.instagram.com", "www.linkedin.com",
    # Outbound links inside GIG's own stories and privacy policy.
    "www.oaic.gov.au", "www.legislation.gov.au", "www.cfre.org", "www.gallup.com", "www.ted.com",
    "www.morganstanley.com", "www.entrepreneur.com", "www.businessinsider.com.au", "couriermedia.co",
    "www.redcross.org.au", "godzoneadventure.com", "toughmudder.com", "trolltunga.com", "www.crossfit.com",
    # Server-side form email (server.js only).
    "api.resend.com",
    # W3C namespace inside the SVG logo.
    "www.w3.org",
}

TEXT = {".html", ".css", ".js", ".json", ".md", ".py", ".svg", ".txt", ".xml"}
SELF = Path(__file__).resolve()


def check_text(path, text, problems):
    low = text.lower()
    rel = path.as_posix()
    if path.resolve() != SELF:
        for ind in INDICATORS:
            if ind in low:
                problems.append(f"{rel}: hack indicator '{ind}'")
    for host in set(re.findall(r"https?://([a-z0-9.-]+)", low)):
        if host not in ALLOWED_HOSTS and host not in ("localhost", "x"):
            problems.append(f"{rel}: external host not on allowlist: {host}")
    if path.suffix in (".html", ".svg"):
        for tag in re.findall(r"<script\b[^>]*>", text, re.I):
            if not re.fullmatch(r'<script src="/assets/site\.js\?v=[0-9a-f]{8}" defer>', tag):
                problems.append(f"{rel}: unexpected script tag {tag[:80]}")
        if re.search(r"<script\b[^>]*>\s*(?!</script>)\S", text, re.I):
            problems.append(f"{rel}: inline script body")
        if re.search(r"<(iframe|object|embed|base)\b", text, re.I):
            problems.append(f"{rel}: iframe/object/embed/base tag in markup")
        if re.search(r"\son[a-z]+\s*=", text, re.I):
            problems.append(f"{rel}: inline event handler")
        if re.search(r"height:\s*1px", low):
            problems.append(f"{rel}: 1px-high element (how the spam links were hidden)")
        if re.search(r"style\s*=|<style\b", text, re.I) and path.suffix == ".html":
            problems.append(f"{rel}: inline style (blocked by CSP, and a common hiding spot)")
        if "javascript:" in low:
            problems.append(f"{rel}: javascript: URL")
    if path.suffix == ".js":
        for pat in (r"\beval\s*\(", r"new\s+Function\s*\(", r"document\.write", r"\batob\s*\(",
                    r"set(Timeout|Interval)\s*\(\s*['\"]", r"innerHTML\s*="):
            if re.search(pat, text):
                problems.append(f"{rel}: risky JS pattern {pat}")
    if re.search(r"[A-Za-z0-9+/]{400,}={0,2}", text):
        problems.append(f"{rel}: long base64-like blob")


def check_webp(path, problems):
    b = path.read_bytes()
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        problems.append(f"{path}: not a WebP file")
        return
    size = int.from_bytes(b[4:8], "little") + 8
    if size != len(b):
        problems.append(f"{path}: {len(b) - size} extra bytes after the image data")


def scan(paths):
    problems, count = [], 0
    for base in paths:
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file()]
        for f in files:
            if "data" in f.parts and f.suffix == ".jsonl":
                continue
            count += 1
            if f.suffix == ".webp":
                check_webp(f, problems)
            elif f.suffix in TEXT:
                check_text(f, f.read_text(errors="replace"), problems)
            elif f.suffix in (".png", ".jpg", ".jpeg", ".gif", ".php", ".phtml", ".exe", ".sh"):
                problems.append(f"{f}: file type not allowed in the site ({f.suffix})")
    return count, problems


if __name__ == "__main__":
    args = sys.argv[1:]
    expect_fail = "--expect-fail" in args
    args = [a for a in args if a != "--expect-fail"]
    targets = [Path(a) for a in args] or [ROOT / "public", ROOT / "content", ROOT / "build.py", ROOT / "server.js"]
    n, problems = scan(targets)
    for p in problems:
        print("FAIL", p)
    if expect_fail:
        ok = bool(problems)
        print(f"self-test: {'PASS' if ok else 'FAIL'} ({len(problems)} problems found in known-bad input, {n} files)")
        sys.exit(0 if ok else 1)
    print(f"{'CLEAN' if not problems else 'BLOCKED'}: {n} files scanned, {len(problems)} problems")
    sys.exit(1 if problems else 0)
