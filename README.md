# brief-editor.org

The website of [Blite](https://github.com/archfrog/Blite), made with [Hugo](https://gohugo.io/) (any edition, tested with 0.172.4).

    hugo server          # look at it on http://localhost:1313/ while editing
    hugo --gc --minify   # build it into public/

## Where things are

| What | Where |
| :-- | :-- |
| Version number, description and links | `hugo.toml` |
| The story ("Who made this?") | `content/_index.md` |
| Keys, tour, features and installation | `data/*.yaml` |
| The page itself, and its other texts | `layouts/home.html`, `layouts/baseof.html` |
| Colors and layout | `assets/css/site.css` |
| Screenshots | `assets/img/`, made by `tools/screenshots.py` |

## For a new version of Blite

1. Set `version` in `hugo.toml`.
2. Build Blite in `~/Projects/Blite`, then take the screenshots again (it needs `bwrap` and Brave or Chromium):

        source ~/Projects/Blite/.venv/bin/activate
        tools/screenshots.py

3. With `hugo server` running, `tools/look.py http://localhost:1313/ FOLDER` takes pictures of the page for desktop, dark mode,
   tablet and phone.

## Publishing

`.github/workflows/pages.yml` builds the site and publishes it on GitHub Pages on every push to `main`. The repository's settings
need this once, under Pages: "GitHub Actions" as the source, `brief-editor.org` as the custom domain, and "Enforce HTTPS" when
GitHub has made the certificate. To use a newer Hugo, change both `HUGO_VERSION` and `HUGO_SHA256` in the workflow; the checksum is
in the `checksums.txt` file of Hugo's release.
