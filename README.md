# MonsterTruckList

The catalog is embedded as JSON in index.html. Existing ownership IDs are stable; state.json and the /api/state endpoints are unchanged.

## Local refresh

Python 3.9+; install dependencies with:

```sh
python -m pip install requests beautifulsoup4
python refresh_catalog.py --years 2025 2026 --dry-run
python refresh_catalog.py --years 2025 2026
```

Run from the deployed checkout (or copy the generated index.html and local images there afterward). The importer adds distinct thumbnail filenames, matches existing entries and the two Fire & Ice placeholders, and skips nonempty local image files. Use --catalog-only to update the manifest without downloading thumbnails. Add 2027 to --years when that source page is available. Source layout or naming changes may require updating the parser. It currently downloads primary thumbnails only; retain your original local gallery downloader for additional angles. Existing gallery references are preserved.

Images are deliberately gitignored. Do not force-add them. Back up your local images and ownership state before deploying.

## Metadata

Each catalog entry accepts a metadata object with body_casting, body_colors (array), chassis_color, tire_color, rim_color, engine_color, roll_cage_color, finish, theme, series, release_type and variant. Missing values display as Unknown. The UI supports attribute and ownership filtering plus fuzzy search. Entries may represent a multipack; do not mix the attributes of different trucks.

To classify photos locally, install and start Ollama with a vision-capable model, then run:

```sh
python classify_catalog.py --model YOUR_INSTALLED_VISION_MODEL --years 2026 --limit 5
python classify_catalog.py --model YOUR_INSTALLED_VISION_MODEL
```

The classifier uses up to four available photos, checkpoints each entry, preserves existing nonempty metadata, and records model confidence and review status. It does not upload images to an external AI service. Review its guesses manually in the embedded JSON; unknown or obscured components should stay blank. Use --retry to revisit incomplete entries. The local classifier and live catalog parser require real-image and source-page validation before relying on the results.

Source: https://brianzpatton.com/SpinMaster/
