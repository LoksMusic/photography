# Lauchie Craig, photography

A static site. `docs/` is what gets published; everything in it is built from `catalogue.json`.

- **Add photos:** `python3 build.py --new "path/to/folder"` lists files not in the catalogue. Add an entry under a category, then run `python3 build.py`.
- **Change a title, place or category:** edit `catalogue.json` and rebuild.
- **New category:** copy a category block and pick its `paper` and `dot` colours. The home page band, menu link and page are made for you.
- `cover` is the photo in the category's disc, `focus` is the point it centres on, `row` is the gallery row height.
- Location and camera data are removed from every photo on import.

Needs Python 3 with Pillow.
