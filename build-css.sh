#!/bin/sh
# Rebuilds assets/tailwind.css from the classes used in index.html, then stamps a new
# version (?v=...) on the stylesheet link so browsers never use a stale cached copy.
# Only needed when you add/change Tailwind classes — editing CONFIG text/photos does NOT need a rebuild.
# Needs the Tailwind standalone CLI v3.4.16: https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.16
set -e
cd "$(dirname "$0")"
TW="${TAILWIND:-$HOME/Downloads/tailwindcss}"
"$TW" -c tailwind.config.js -i src/input.css -o assets/tailwind.css --minify
V=$(shasum assets/tailwind.css | cut -c1-8)
sed -i '' -E "s#assets/tailwind\.css(\?v=[a-z0-9]*)?\"#assets/tailwind.css?v=$V\"#" index.html
echo "stylesheet version: $V"
