#!/usr/bin/env python3
"""Joins the language versions of the legal pages together. Safe to run again.

    python3 build_languages.py

For privacy.html and terms.html in the root (English) and in every language folder it sets
`<html lang dir>`, the canonical URL, the `alternate` links of all language versions and the
language switcher under the page's header links; in the language folders it also points the
home page links one folder up. Translators edit the words of <folder>/*.html only.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://hostproof.dmavens.com/"
PAGES = ["privacy.html", "terms.html"]
# folder, language tag, name in its own language
LANGUAGES = [
    ("", "en", "English"),
    ("es", "es", "Español"),
    ("pl", "pl", "Polski"),
    ("pt-br", "pt-BR", "Português (Brasil)"),
    ("uk", "uk", "Українська"),
    ("ru", "ru", "Русский"),
    ("it", "it", "Italiano"),
    ("de", "de", "Deutsch"),
    ("fr", "fr", "Français"),
    ("ar", "ar", "العربية"),
]
STYLE = """  .langs { margin: 0 0 1.5rem; display: flex; flex-wrap: wrap; gap: 0.15rem 1rem; font-size: 0.95rem; }
  .langs a[aria-current="true"] { color: var(--fg); font-weight: 600; text-decoration: none; }
  .translation-note { margin-top: 0.75rem; font-size: 0.95rem; }
</style>"""


def path_of(folder: str, page: str) -> str:
    return f"{folder}/{page}" if folder else page


def relative(from_folder: str, to_folder: str, page: str) -> str:
    target = path_of(to_folder, page)
    return f"../{target}" if from_folder else target


def build(folder: str, tag: str, page: str) -> None:
    path = ROOT / path_of(folder, page)
    text = path.read_text(encoding="utf-8")

    direction = ' dir="rtl"' if tag == "ar" else ""
    text, count = re.subn(r"<html\b[^>]*>", f'<html lang="{tag}"{direction}>', text, count=1)
    assert count == 1, f"{path}: no <html>"

    canonical = f'<link rel="canonical" href="{SITE}{path_of(folder, page)}">'
    alternates = "".join(
        f'\n<link rel="alternate" hreflang="{t}" href="{SITE}{path_of(f, page)}">' for f, t, _ in LANGUAGES
    ) + f'\n<link rel="alternate" hreflang="x-default" href="{SITE}{page}">'
    text = re.sub(r'\n<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", text)
    text, count = re.subn(r'<link rel="canonical" href="[^"]*">', canonical + alternates, text, count=1)
    assert count == 1, f"{path}: no canonical link"

    if ".langs {" not in text:
        text, count = re.subn(r"</style>", STYLE, text, count=1)
        assert count == 1, f"{path}: no <style>"

    links = " ".join(
        f'<a href="{relative(folder, f, page)}" lang="{t}" hreflang="{t}"'
        + (' aria-current="true"' if f == folder else "")
        + f">{name}</a>"
        for f, t, name in LANGUAGES
    )
    switcher = f'  <nav class="langs" aria-label="Languages">{links}</nav>\n'
    text = re.sub(r'  <nav class="langs"[^\n]*</nav>\n', "", text)
    text, count = re.subn(r"(?m)^</header>", lambda _: switcher + "</header>", text, count=1)
    assert count == 1, f"{path}: no </header>"

    if folder:
        text = text.replace('href="./"', 'href="../"').replace('href="./#support"', 'href="../#support"')
    path.write_text(text, encoding="utf-8")


def main() -> None:
    for folder, tag, _ in LANGUAGES:
        for page in PAGES:
            build(folder, tag, page)
    print(f"{len(LANGUAGES)} languages, {len(PAGES)} pages each")


if __name__ == "__main__":
    main()
