#!/bin/sh
# Rebuilds assets/tailwind.css from the classes used in index.html.
# Only needed when you add/change Tailwind classes — editing CONFIG text/photos does NOT need a rebuild.
# Needs the Tailwind standalone CLI v3.4.16: https://github.com/tailwindlabs/tailwindcss/releases/tag/v3.4.16
cd "$(dirname "$0")"
TW="${TAILWIND:-$HOME/Downloads/tailwindcss}"
"$TW" -c tailwind.config.js -i src/input.css -o assets/tailwind.css --minify
