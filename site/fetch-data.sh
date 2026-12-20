#!/bin/sh
# Cloudflare Pages build step: copy the newest fund facts from the site-data
# branch into the site, so visitors' browsers only ever ask holdnote.app.
# If the download fails or looks wrong, the committed copy is kept.
set -u
url="https://raw.githubusercontent.com/Artvarna/holdnote/site-data/funds.json"
dest="site/public/data/funds.json"
tmp="$(mktemp)"
mkdir -p "$(dirname "$dest")"
if curl -fsSL --max-time 30 "$url" -o "$tmp" \
  && python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); assert len(d["funds"]) >= 10 and "overlap" in d' "$tmp"; then
  mv "$tmp" "$dest"
  echo "fetch-data: funds.json updated from the site-data branch"
else
  rm -f "$tmp"
  echo "fetch-data: kept the committed funds.json"
fi
