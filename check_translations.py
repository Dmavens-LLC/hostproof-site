#!/usr/bin/env python3
"""Compares every translated legal page with the English one.

    python3 check_translations.py [language folder ...]     default: all of them

A translation changes words only: the same elements in the same order, the same ids, the
same links and the same numbers. It must carry the notice that the English version prevails
(`<p class="meta translation-note">`). What build_languages.py adds (language switcher,
alternate links) is ignored here.
"""
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LANGUAGES = ["es", "pl", "pt-br", "uk", "ru", "it", "de", "fr", "ar"]
PAGES = ["privacy.html", "terms.html"]


class Outline(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags, self.ids, self.links, self.text, self.notes = [], [], [], [], []
        self.skip = []          # elements build_languages.py or the translator adds
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if self.skip:
            if tag not in ("br", "meta", "link"):
                self.skip.append(tag)
            if tag == "a" and self.skip[0] == "p" and a.get("href"):
                self.notes.append(a["href"])
            return
        if "translation-note" in classes or "langs" in classes:
            self.skip = [tag]
            return
        if tag == "link":
            return
        if tag == "style":
            self.in_style = True
        self.tags.append(tag)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            href = a.get("href", "")
            # build_languages.py points the home page links one folder up.
            href = {"../": "./", "../#support": "./#support"}.get(href, href)
            self.links.append(href)

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag == "style":
            self.in_style = False
        self.tags.append("/" + tag)

    def handle_data(self, data):
        if not self.skip and not self.in_style:
            self.text.append(data)


def outline(path: Path) -> Outline:
    o = Outline()
    o.feed(path.read_text(encoding="utf-8"))
    o.close()
    return o


def numbers(o: Outline) -> Counter:
    text = " ".join(o.text)
    # Thousands and decimals are written differently; compare the digits.
    return Counter(re.sub(r"[.,  ]", "", n) for n in re.findall(r"\d+(?:[.,]\d+)?", text))


def main() -> int:
    wanted = sys.argv[1:] or LANGUAGES
    failed = False
    for language in wanted:
        for page in PAGES:
            path = ROOT / language / page
            if not path.is_file():
                print(f"{language}/{page}: missing")
                failed = True
                continue
            english, translated = outline(ROOT / page), outline(path)
            errors = []
            if english.tags != translated.tags:
                at = next((i for i, (x, y) in enumerate(zip(english.tags, translated.tags)) if x != y),
                          min(len(english.tags), len(translated.tags)))
                errors.append(f"elements differ at #{at}: English {english.tags[at - 2:at + 4]}, "
                              f"translation {translated.tags[at - 2:at + 4]}")
            if english.ids != translated.ids:
                errors.append(f"ids differ: {sorted(set(english.ids) ^ set(translated.ids))}")
            if english.links != translated.links:
                diff = (Counter(english.links) - Counter(translated.links),
                        Counter(translated.links) - Counter(english.links))
                errors.append(f"links differ (missing, extra): {dict(diff[0])}, {dict(diff[1])}")
            missing, extra = numbers(english) - numbers(translated), numbers(translated) - numbers(english)
            if missing:
                errors.append(f"numbers missing: {dict(missing)} (extra: {dict(extra)})")
            if "../" + page not in translated.notes:
                errors.append(f"no translation note linking to ../{page}")
            source = path.read_text(encoding="utf-8")
            if "TODO" in source:
                errors.append("leave the owner's TODO comment out")
            english_words = " ".join(english.text)
            for token in ["HostProof", "Dmavens LLC", "Apple", "iCloud", "iPhone", "SHA-256", "Airbnb",
                          "30 N Gould St Ste R", "WY 82801", "support@dmavens.com", "GitHub", "ZIPFoundation"]:
                if token in english_words and token not in " ".join(translated.text):
                    errors.append(f"“{token}” is gone")
            # A paragraph left in English: the same long text node in both.
            same = {t.strip() for t in english.text if len(t.split()) > 6} & {t.strip() for t in translated.text}
            if same:
                errors.append(f"left in English: {sorted(same)[0][:80]!r}")
            failed |= bool(errors)
            print(f"{language}/{page}: {'FAIL' if errors else 'ok'}"
                  + "".join(f"\n    {e}" for e in errors))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
