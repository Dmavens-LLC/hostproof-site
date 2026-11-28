# StayProof website — stayproof.dmavens.com

The public site of **StayProof**, the iOS app by **Dmavens LLC** (bundle id `com.dmavens.stayproof`): the marketing and support page, the privacy policy and the terms of use. It is a static site served by GitHub Pages from the public repo `Dmavens-LLC/stayproof-site`.

| File | URL | Used as |
| --- | --- | --- |
| `index.html` | https://stayproof.dmavens.com/ | App Store "Marketing URL" and "Support URL" (support is `#support`) |
| `privacy.html` | https://stayproof.dmavens.com/privacy.html | App Store "Privacy Policy URL", `AppConfig.privacyPolicyURLString` |
| `terms.html` | https://stayproof.dmavens.com/terms.html | `AppConfig.termsURLString`; link it in the App Store description as the supplement to Apple's Standard EULA |
| `404.html` | any unknown path | GitHub Pages' not-found page (its links are root-absolute, `/…`, because it is served at any depth) |
| `CNAME` | | the custom domain, `stayproof.dmavens.com` |
| `.nojekyll` | | serve the files as they are, without a Jekyll build |

Support email: support@dmavens.com. Publisher: Dmavens LLC, 30 N Gould St Ste R, Sheridan, WY 82801, USA.

## Rules for the pages

- **Self-contained**: no scripts, no external files, no web fonts; pictures only as `data:` URIs (the two screenshots on `index.html` are inlined JPEGs); the FAQ uses `<details>`, so it needs no JavaScript.
- **CSP as a meta tag**: GitHub Pages cannot send response headers, so every page carries `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">`. Anything that is not inline CSS or a `data:` image is blocked.
- **Relative links** between pages (`privacy.html`, `./#support`), except in `404.html`.
- **The legal pages describe the app as built** (SPEC.md sections 5 and 11 and STATUS.md of the app repo). Re-read them whenever the app starts handling data differently, and change the "Last updated" date.
- **Open owner decisions** are HTML comments `<!-- TODO owner: … -->`; the checker lists them as `NOTE` lines.
- The App Store button is a label ("Coming soon to the App Store") until the app has an App Store link; replace it with the link at launch.

## Check

```bash
python3 check_site.py
```

It fails on scripts or other active content, external resources, a missing CSP meta tag, a canonical URL off `stayproof.dmavens.com`, unbalanced tags, duplicate ids, broken internal links or `#anchors`, leftover placeholders or TODOs (other than the `TODO owner` comments, which it prints as notes), any trace of the previous publisher (its domain and the old sole-trader details, the latter checked by hash), and a missing or wrong `CNAME` / `.nojekyll`. Run it before every push.

## Deploy

Pushing to `main` of `Dmavens-LLC/stayproof-site` deploys the site.

One-time setup:

1. Create the public repo `Dmavens-LLC/stayproof-site` on GitHub, add it as `origin` and push `main`.
2. Repo **Settings › Pages**: Source "Deploy from a branch", branch `main`, folder `/ (root)`.
3. Same page, **Custom domain**: `stayproof.dmavens.com` (the `CNAME` file already holds it). Optionally verify `dmavens.com` for the organisation (GitHub › organisation Settings › Pages › Verified domains) so nobody else can claim the subdomain.
4. **GoDaddy DNS** for `dmavens.com`: add a record of type `CNAME`, name `stayproof`, value `dmavens-llc.github.io`, TTL default. Do not add A records for this subdomain.
5. Once GitHub shows the DNS check as successful and the certificate is issued (can take up to an hour or so), tick **Enforce HTTPS**.
6. Open https://stayproof.dmavens.com/, `/privacy.html`, `/terms.html` and a made-up path (the 404 page) and check them in light and dark mode.

Afterwards a deploy is just `python3 check_site.py && git push`.

## The old address

These pages were first published on another domain by the previous publisher. Those pages were removed on 2026-11-28 (no redirect); this site is the only place they live. The app's `AppConfig` (support email and legal URLs) is changed in the app repo.
