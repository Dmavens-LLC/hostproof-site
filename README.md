# HostProof website — hostproof.dmavens.com

The public site of **HostProof**, the iOS app by **Dmavens LLC** (bundle id `com.dmavens.stayproof`): the marketing and support page, the privacy policy and the terms of use. It is a static site served by GitHub Pages from the public repo `Dmavens-LLC/hostproof-site`.

| File | URL | Used as |
| --- | --- | --- |
| `index.html` | https://hostproof.dmavens.com/ | App Store "Marketing URL" and "Support URL" (support is `#support`) |
| `privacy.html` | https://hostproof.dmavens.com/privacy.html | App Store "Privacy Policy URL", `AppConfig.privacyPolicyURLString` |
| `terms.html` | https://hostproof.dmavens.com/terms.html | `AppConfig.termsURLString`; link it in the App Store description as the supplement to Apple's Standard EULA |
| `<es, pl, pt-br, uk, ru, it, de, fr, ar>/privacy.html`, `terms.html` | the same pages under https://hostproof.dmavens.com/<folder>/ | the app opens them in its language (`AppConfig.legalPageFolders`); App Store "Privacy Policy URL" and description links of those languages |
| `404.html` | any unknown path | GitHub Pages' not-found page (its links are root-absolute, `/…`, because it is served at any depth); for paths under `/invite/` it shows the invitation view instead (below) |
| `invite/index.html` | https://hostproof.dmavens.com/invite/ | the invitation view for the bare path |
| `.well-known/apple-app-site-association` | https://hostproof.dmavens.com/.well-known/apple-app-site-association | universal links: `/invite/*` opens the app `T5H8Y6QASU.com.dmavens.stayproof` (the app's Associated Domains entitlement lists `applinks:hostproof.dmavens.com`). JSON without a file extension |
| `CNAME` | | the custom domain, `hostproof.dmavens.com` |
| `.nojekyll` | | serve the files as they are, without a Jekyll build |

Support email: support@dmavens.com. Publisher: Dmavens LLC, 30 N Gould St Ste R, Sheridan, WY 82801, USA.

## Rules for the pages

- **Self-contained**: no scripts (one exception, below), no external files, no web fonts; pictures only as `data:` URIs (the two screenshots on `index.html` are inlined JPEGs); the FAQ uses `<details>`, so it needs no JavaScript.
- **CSP as a meta tag**: GitHub Pages cannot send response headers, so every page carries `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">`. Anything that is not inline CSS or a `data:` image is blocked.
- **Relative links** between pages (`privacy.html`, `./#support`), except in `404.html`.
- **The legal pages describe the app as built** (SPEC.md sections 5 and 11 and STATUS.md of the app repo). Re-read them whenever the app starts handling data differently, and change the "Last updated" date.
- **Open owner decisions** are HTML comments `<!-- TODO owner: … -->`; the checker lists them as `NOTE` lines.
- The App Store button is a label ("Coming soon to the App Store") until the app has an App Store link; replace it with the link at launch, on `index.html` and in the invitation view of `404.html` and `invite/index.html`.

## Invitation links

A HostProof Team invitation is `https://hostproof.dmavens.com/invite/<code>`. With the app installed, iOS opens the app (universal link). Otherwise GitHub Pages serves `404.html` (or `invite/index.html` for the bare path), and its inline script, which runs only for `/invite/` paths, shows the code large with a Copy button, the instruction to open the link on the device with HostProof or to enter the code under "I have an invitation", and the App Store label, in the browser's language among the ten (English otherwise). Other paths keep the plain not-found page. The code is normalized and checked as the app does (upper case, no spaces or hyphens, O→0, I/L→1, 10 characters of Crockford's alphabet) and goes nowhere: no requests, no storage, `referrer` off.

These two pages are the only ones allowed a script: one inline `<script>` without attributes, pinned in their CSP by its hash (`script-src 'sha256-…'`), with `default-src 'none'` still blocking every connection. After changing the script, put the hash `check_site.py` prints into the CSP meta tag of both pages (the script is the same in both).

## Languages

English is the authoritative text (terms section 18). `es`, `pl`, `pt-br`, `uk`, `ru`, `it`, `de`, `fr` and `ar` hold translations of `privacy.html` and `terms.html`; `index.html` and `404.html` are English only. After **any** change to an English legal page, change the same passages in all nine translations, then:

```bash
python3 check_translations.py es pl pt-br uk ru it de fr ar   # one folder at a time also works
python3 build_languages.py                                    # <html lang dir>, canonical, hreflang, language links; safe to rerun
python3 check_site.py
```

`check_translations.py` compares each translation with English: same elements, ids, links and numbers, the translation note with its link to the English page, no English paragraph left over. It cannot judge wording: have the language reviewed.

## Check

```bash
python3 check_site.py
```

It fails on scripts (except the hash-pinned one of the invitation view, which may not make requests or store anything) or other active content, external resources, a missing CSP meta tag, a canonical URL off `hostproof.dmavens.com`, unbalanced tags, duplicate ids, broken internal links or `#anchors`, leftover placeholders or TODOs (other than the `TODO owner` comments, which it prints as notes), any trace of the previous publisher (its domain and the old sole-trader details, the latter checked by hash), and a missing or wrong `CNAME` / `.nojekyll`. Run it before every push.

## Deploy

Pushing to `main` of `Dmavens-LLC/hostproof-site` deploys the site.

One-time setup:

1. Create the public repo `Dmavens-LLC/hostproof-site` on GitHub, add it as `origin` and push `main`.
2. Repo **Settings › Pages**: Source "Deploy from a branch", branch `main`, folder `/ (root)`.
3. Same page, **Custom domain**: `hostproof.dmavens.com` (the `CNAME` file already holds it). Optionally verify `dmavens.com` for the organisation (GitHub › organisation Settings › Pages › Verified domains) so nobody else can claim the subdomain.
4. **GoDaddy DNS** for `dmavens.com`: add a record of type `CNAME`, name `hostproof`, value `dmavens-llc.github.io`, TTL default. Do not add A records for this subdomain.
5. Once GitHub shows the DNS check as successful and the certificate is issued (can take up to an hour or so), tick **Enforce HTTPS**.
6. Open https://hostproof.dmavens.com/, `/privacy.html`, `/terms.html` and a made-up path (the 404 page) and check them in light and dark mode.

Afterwards a deploy is just `python3 check_site.py && git push`.

## The old address

These pages were first published on another domain by the previous publisher. Those pages were removed on 2026-11-28 (no redirect); this site is the only place they live. The app's `AppConfig` (support email and legal URLs) is changed in the app repo.
