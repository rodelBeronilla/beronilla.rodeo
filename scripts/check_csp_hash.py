"""Check that the inline theme script in each page matches the CSP hash.

The CSP in server-config/Caddyfile pins the SHA-256 of the one inline theme
script. Each page must carry exactly one executable inline script whose hash is
in that CSP. Exit 0 when all is well, 1 otherwise.
"""
import base64
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ("index.html", "404.html", "sent.html")
CADDYFILE = ROOT / "server-config" / "Caddyfile"

SCRIPT_RE = re.compile(r"<script(?P<attrs>[^>]*)>(?P<body>.*?)</script\s*>", re.S | re.I)
SRC_RE = re.compile(r"\bsrc\s*=", re.I)
TYPE_RE = re.compile(r"""\btype\s*=\s*["']?([^"'\s>]+)""", re.I)
JS_TYPES = {"", "text/javascript", "module", "application/javascript"}
CSP_HASH_RE = re.compile(r"script-src[^;\"]*?'sha256-([A-Za-z0-9+/=]+)'")


def sha256_b64(text):
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


def inline_scripts(html):
    """Bodies of executable inline scripts (no src, not a data block like ld+json)."""
    found = []
    for m in SCRIPT_RE.finditer(html):
        attrs = m.group("attrs")
        if SRC_RE.search(attrs):
            continue
        t = TYPE_RE.search(attrs)
        if (t.group(1).lower() if t else "") not in JS_TYPES:
            continue
        found.append(m.group("body"))
    return found


def csp_hashes(caddyfile_text):
    return CSP_HASH_RE.findall(caddyfile_text)


def check(site_dir, caddyfile):
    """Return a list of error strings; empty means pass."""
    errors = []
    try:
        pinned = csp_hashes(Path(caddyfile).read_text(encoding="utf-8"))
    except OSError as e:
        return [f"cannot read {caddyfile}: {e}"]
    if len(pinned) != 1:
        return [f"expected exactly one script-src sha256 in {caddyfile}, found {len(pinned)}"]
    for name in PAGES:
        try:
            html = (Path(site_dir) / name).read_text(encoding="utf-8")
        except OSError as e:
            errors.append(f"{name}: cannot read: {e}")
            continue
        scripts = inline_scripts(html)
        if len(scripts) != 1:
            errors.append(f"{name}: expected 1 inline script, found {len(scripts)}")
            continue
        got = sha256_b64(scripts[0])
        if got != pinned[0]:
            errors.append(f"{name}: inline script hash sha256-{got} != CSP sha256-{pinned[0]}")
    return errors


def main():
    errors = check(ROOT / "site", CADDYFILE)
    for e in errors:
        print(f"FAIL {e}", file=sys.stderr)
    if not errors:
        print(f"OK: inline script hash matches the CSP in {len(PAGES)} pages")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
