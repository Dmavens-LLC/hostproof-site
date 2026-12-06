#!/usr/bin/env python3
"""Checks the HostProof site (hostproof.dmavens.com, GitHub Pages) before it is pushed.

Usage: python3 check_site.py [site root, default: this script's folder]

For every page: no scripts or other active content (except the one inline script of
the invitation view, see SCRIPT_PAGES), no external requests
(only plain <a href> links may leave the site; pictures only as data:image/
URIs), the Content-Security-Policy meta tag GitHub Pages cannot send as a
header, a canonical URL on https://hostproof.dmavens.com/, balanced tags,
unique ids, every internal link and #anchor resolves to a file, no leftover
[PLACEHOLDER] or TODO (except `<!-- TODO owner: ... -->` comments, which are
listed as notes), and no trace of the previous publisher. Also checks the
CNAME and .nojekyll files.
"""

import base64
import hashlib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urlparse

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "source", "track", "wbr"}
# Elements whose end tag HTML lets you omit; not used on these pages anyway.
OPTIONAL_END = {"p", "li", "dt", "dd", "tr", "td", "th", "option"}
DOMAIN = "hostproof.dmavens.com"
CSP = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">"""
# The pages were first published on affsquad.com by another publisher.
OLD_PUBLISHER = re.compile(r"affsquad|sole[- ]trader|CEIDG|NIP\b|UODO|/stayproof/", re.I)
# The old personal details (tax number, street, town, postcode) as SHA-256 prefixes of
# their lower-case tokens, so this public file does not repeat them.
OLD_DETAIL_HASHES = {'3ff7402a9249b67a', '0692f1eb20cb2195', 'eb5566dfbe1dc834', 'db176617608bc3b4'}

# The invitation view (links https://hostproof.dmavens.com/invite/<code>) needs to read the
# address, so these two pages, and only these, may carry one inline <script> without
# attributes. Their CSP adds script-src with that script's SHA-256 and nothing else, so the
# browser runs no other script, and default-src 'none' still blocks every connection.
SCRIPT_PAGES = {"404.html", "invite/index.html"}
NETWORK_CALLS = re.compile(r"fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|import\s*\(|\.src\s*=|location\s*=|location\.(href|assign|replace)|localStorage|sessionStorage|cookie", re.I)

OWNER_TODO = re.compile(r"<!--\s*TODO owner:(.*?)-->", re.S)
SKIP_DIRS = {".git", "build", "node_modules"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.ids, self.links, self.errors = [], [], [], []
        self.in_style = False
        self.css = []
        self.in_script = False
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))
        if tag == "style":
            self.in_style = True
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "script":
            self.in_script = True
            self.scripts.append(["", self.getpos()[0], bool(attrs)])
        if tag in ("iframe", "object", "embed", "form", "base"):
            self.errors.append(f"line {self.getpos()[0]}: <{tag}> is not allowed")
        for attr in ("src", "srcset", "data", "poster", "action"):
            if attr in a and not (attr == "src" and tag == "img" and a[attr].startswith("data:image/")):
                self.errors.append(f"line {self.getpos()[0]}: <{tag} {attr}=…> loads a resource")
        if any(k.startswith("on") for k in a):
            self.errors.append(f"line {self.getpos()[0]}: inline event handler on <{tag}>")
        if tag == "link":
            rel = (a.get("rel") or "").lower()
            href = a.get("href") or ""
            if rel not in ("canonical", "alternate") and not href.startswith("data:"):
                self.errors.append(f"line {self.getpos()[0]}: <link rel={rel}> loads {href!r}")
        if tag == "a" and a.get("href") is not None:
            self.links.append((a["href"], self.getpos()[0]))

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False
        if tag == "script":
            self.in_script = False
        if tag in VOID:
            return
        while self.stack and self.stack[-1][0] != tag and self.stack[-1][0] in OPTIONAL_END:
            self.stack.pop()
        if not self.stack or self.stack[-1][0] != tag:
            self.errors.append(f"line {self.getpos()[0]}: unexpected </{tag}>")
            return
        self.stack.pop()

    def handle_data(self, data):
        if self.in_style:
            self.css.append(data)
        if self.in_script and self.scripts:
            self.scripts[-1][0] += data


def url_path(file: Path, root: Path) -> str:
    rel = "/" + file.relative_to(root).as_posix()
    return rel[: -len("index.html")] if rel.endswith("/index.html") else rel


def resolve(href: str, page_url: str, root: Path):
    """Returns the built file an internal href points at, or None."""
    target = urlparse(href)
    path = target.path
    if not path:
        path = page_url
    elif not path.startswith("/"):
        base = page_url[: page_url.rfind("/") + 1]
        path = base + path
    parts = []
    for seg in path.split("/"):
        if seg == "..":
            if parts:
                parts.pop()
        elif seg not in (".", ""):
            parts.append(seg)
    norm = "/" + "/".join(parts) + ("/" if path.endswith("/") or path.endswith("/.") else "")
    file = root / norm.lstrip("/")
    if norm.endswith("/"):
        file = file / "index.html"
    return file if file.is_file() else None


def main(root: Path) -> int:
    problems = []
    pages = sorted(f for f in root.rglob("*.html")
                   if not SKIP_DIRS.intersection(f.relative_to(root).parts))
    notes = []
    parsed = {}
    for file in pages:
        text = file.read_text(encoding="utf-8")
        p = Page()
        p.feed(text)
        p.close()
        parsed[file] = p
        where = file.relative_to(root)
        problems += [f"{where}: {e}" for e in p.errors]
        problems += [f"{where}: <{t}> opened on line {n} is never closed" for t, n in p.stack]
        dupes = {i for i in p.ids if p.ids.count(i) > 1}
        problems += [f"{where}: duplicate id {i!r}" for i in sorted(dupes)]
        css = "\n".join(p.css)
        if re.search(r"@import|url\(\s*['\"]?(https?:)?//", css):
            problems.append(f"{where}: stylesheet loads an external resource")
        for m in OWNER_TODO.finditer(text):
            line = text.count("\n", 0, m.start()) + 1
            notes.append(f"{where}:{line}: TODO owner:{' '.join(m.group(1).split())}")
        rest = OWNER_TODO.sub("", text)
        # Inline pictures are base64: any short word can turn up in them by chance.
        words = re.sub(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+", "", rest)
        if "[PLACEHOLDER" in rest or "TODO" in rest:
            problems.append(f"{where}: leftover placeholder/TODO")
        for m in OLD_PUBLISHER.finditer(words.replace(f"https://{DOMAIN}/", "")):
            problems.append(f"{where}: trace of the previous publisher {m.group(0)!r}")
        for token in set(re.findall(r"[\w-]+", words.lower())):
            if hashlib.sha256(token.encode()).hexdigest()[:16] in OLD_DETAIL_HASHES:
                problems.append(f"{where}: an old personal detail is back ({token!r})")
        csp = CSP
        if p.scripts:
            if where.as_posix() not in SCRIPT_PAGES:
                problems.append(f"{where}: <script> is not allowed (only in {', '.join(sorted(SCRIPT_PAGES))})")
            elif len(p.scripts) > 1 or p.scripts[0][2]:
                problems.append(f"{where}: only one inline <script> without attributes is allowed")
            else:
                body, line, _ = p.scripts[0]
                digest = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode()
                csp = CSP[:-2] + f"; script-src 'sha256-{digest}'\">"
                bad = NETWORK_CALLS.search(body)
                if bad:
                    problems.append(f"{where}:{line}: the script may not use {bad.group(0)!r}")
        if csp not in text:
            problems.append(f"{where}: missing the Content-Security-Policy meta tag, expected {csp}")
        canon = re.search(r'<link rel="canonical" href="([^"]*)"', text)
        if canon and not canon.group(1).startswith(f"https://{DOMAIN}/"):
            problems.append(f"{where}: canonical {canon.group(1)} is not on {DOMAIN}")
        if not canon and file.name != "404.html":
            problems.append(f"{where}: no canonical link")
        if not re.search(r'<html lang="[a-z]{2}', text):
            problems.append(f"{where}: <html> has no lang")
        if "<title>" not in text or 'name="viewport"' not in text:
            problems.append(f"{where}: missing <title> or viewport meta")

    for file, p in parsed.items():
        where = file.relative_to(root)
        page_url = url_path(file, root)
        for href, line in p.links:
            scheme = urlparse(href).scheme
            if scheme in ("http", "https", "mailto"):
                if scheme == "http":
                    problems.append(f"{where}:{line}: insecure link {href}")
                continue
            if scheme:
                problems.append(f"{where}:{line}: unexpected link scheme {href}")
                continue
            path, frag = urldefrag(href)
            target = resolve(path, page_url, root) if path else file
            if target is None:
                problems.append(f"{where}:{line}: broken link {href}")
            elif frag and frag not in parsed.get(target, Page()).ids:
                problems.append(f"{where}:{line}: missing anchor #{frag} in {target.relative_to(root)}")

    cname = root / "CNAME"
    if not cname.is_file() or cname.read_text().strip() != DOMAIN:
        problems.append(f"CNAME must contain exactly {DOMAIN}")
    if not (root / ".nojekyll").is_file():
        problems.append(".nojekyll is missing")
    if not (root / "index.html").is_file() or not (root / "404.html").is_file():
        problems.append("index.html and 404.html must be at the site root")

    for n in notes:
        print("NOTE", n)
    for p in problems:
        print("FAIL", p)
    print(f"{len(pages)} pages checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent))
