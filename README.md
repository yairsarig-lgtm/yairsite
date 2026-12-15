# yairsite

Assets and data for the new yairsarig.com.

- `images/<page>/` holds every image and mockup from the current site, at original resolution where WordPress keeps it.
- `data/images.json` is the image database. Each record has its file path, source URL, alt text, the pages it appears on, width and height, size, and SHA-1.
- `data/pages.json` holds each page's URL, title, headings, body text, and the images on it.
- `scripts/scrape.py` with `.github/workflows/archive.yml` refreshes everything. Run **Actions → Archive images → Run workflow**.
