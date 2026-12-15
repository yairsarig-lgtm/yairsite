# yairsite

The new yairsarig.com: a static, minimal portfolio site built from an archive of the old site.

- `index.html`, `work/<project>.html`, `style.css` hold the site. `scripts/build.py` generates them.
- `images/<project>/` holds all 182 original images and mockups from yairsarig.com, at full size.
- `web/<project>/` holds web-sized copies (max 1800 px) that the site uses.
- `data/images.json` is the image database. Each record has its project, position, original file, web copy, source URL, width, height, size, and SHA-1.
- `data/projects.json` lists all 41 projects with title, original text, and image list.
- `scripts/fetch.py` and `.github/workflows/archive.yml` re-download everything. Run **Actions → Archive images → Run workflow**.

Rebuild the pages after editing: `python scripts/build.py`
