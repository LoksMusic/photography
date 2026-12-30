# Lauchie Craig, photography

A static site. `docs/` is what gets published; everything in it is built from `catalogue.json`.

- **Add photos:** `python3 build.py --new "path/to/folder"` lists files not in the catalogue. Add an entry under a category, then run `python3 build.py`.
- **Move a photo:** move its line to another category in `catalogue.json` and rebuild. Order in the file is order on the page.
- Photos show no titles. `alt` is only read out by screen readers.
- **New category:** copy a category block and pick its `paper` and `dot` colours. The home page band, menu link and page are made for you.
- `cover` is the file name of the photo in the category's disc, `focus` is the point it centres on, `row` is the gallery row height.
- Location and camera data are removed from every photo on import.

Needs Python 3 with Pillow.
