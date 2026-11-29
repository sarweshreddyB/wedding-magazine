# The Forever Issue — Anusha & Sarwesh Reddy

A single-page digital wedding magazine. December 13th, 2026 · Warangal.

All content (names, dates, photos, films, events) lives in the `CONFIG` object at the top of the `<script>` in `index.html`.

## Photos
Stored in `images/` (900px) and `images/lg/` (1800px, used for the cover and full-screen viewer).

## Styles
`assets/tailwind.css` is pre-built from the classes in `index.html`. Editing `CONFIG` (text, dates, photos) needs no rebuild.
If you add or change Tailwind classes, run `./build-css.sh` (needs the Tailwind v3.4.16 standalone CLI at `~/Downloads/tailwindcss`, or set `TAILWIND=/path/to/tailwindcss`).
