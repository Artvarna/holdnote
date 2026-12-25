# holdnote.app

The Holdnote website: a static site with no server, no cookies and no analytics.

```
site/public/      what gets deployed (Cloudflare Pages output folder)
site/canvas/      the design source: one .dc.html per page, plus its uploads
site/tools/       build_site.py turns the canvas into site/public; prerender.py fills it in
site/static/      icons served as they are
site/fetch-data.sh  copies the newest fund facts in at deploy time
```

## Rebuild after a design change

Copy the changed `.dc.html` files into `site/canvas/project/` (and any new
upload into `site/canvas/uploads/`, named by its id), then:

```
python3 site/tools/build_site.py site/canvas/project site/canvas/uploads site/public
python3 site/tools/prerender.py site/public
```

The second step (Playwright and Chrome) fills each interactive page with its
first render, so it reads without JavaScript and for crawlers.

Static pages (legal pages) become plain HTML. The home page, Before you buy,
Portfolio X-ray and Thesis builder ship their markup as JSON templates that
`assets/js/dc-lite.js` renders with Preact (vendored, MIT). Every script and
font is served from holdnote.app itself, which the `_headers` security policy
enforces.

## Hosting: Cloudflare Pages

| Setting | Value |
|---|---|
| Production branch | `main` |
| Build command | `sh site/fetch-data.sh` |
| Build output directory | `site/public` |

`/xray` serves `xray.html`, unknown paths get `404.html`, and `_headers` sets the
security headers and caching.

## Fund data

The **Site data** workflow refreshes fund facts every Monday onto the
`site-data` branch. If the repository secret `CF_PAGES_DEPLOY_HOOK` holds a
Cloudflare Pages deploy hook URL, the workflow then rebuilds the site so
`fetch-data.sh` picks up the new file. Without it, the data updates on the
next push to `main`.
