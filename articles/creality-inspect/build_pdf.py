from __future__ import annotations

import os
from pathlib import Path

from markdown_it import MarkdownIt
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Creality Inspect — руководство.md"
HTML = ROOT / "Creality Inspect — руководство.html"
OUT = ROOT / "out"
PDF = OUT / "Creality Inspect — руководство.pdf"

CSS = r"""
@page { size: A4; margin: 16mm 15mm 18mm; }
* { box-sizing: border-box; }
html { background: #fff; }
body {
  font-family: Arial, Helvetica, sans-serif;
  color: #202124;
  font-size: 10.5pt;
  line-height: 1.42;
  max-width: 190mm;
  margin: 0 auto;
}
h1, h2, h3, h4, h5, h6 {
  line-height: 1.18;
  break-after: avoid;
  page-break-after: avoid;
  font-weight: 700;
}
h1 { font-size: 25pt; margin: 0 0 18pt; }
h2 { font-size: 18pt; margin: 22pt 0 9pt; border-bottom: 1px solid #c9cdd2; padding-bottom: 3pt; }
h3 { font-size: 15pt; margin: 18pt 0 7pt; }
h4 { font-size: 12.5pt; margin: 15pt 0 5pt; }
h5, h6 { font-size: 11.5pt; margin: 12pt 0 4pt; }
p { margin: 6pt 0; orphans: 3; widows: 3; }
ul, ol { margin: 5pt 0 8pt 18pt; padding-left: 13pt; }
li { margin: 2pt 0; }
strong { font-weight: 700; }
code { font-family: Arial, Helvetica, sans-serif; font-size: 0.95em; background: #f1f3f4; padding: 0 2pt; }
a { color: inherit; text-decoration: none; }
table { border-collapse: collapse; width: 100%; margin: 9pt 0 13pt; break-inside: avoid; page-break-inside: avoid; font-size: 9.3pt; }
thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
th, td { border: 0.5pt solid #aeb4bb; padding: 4pt 5pt; vertical-align: top; }
th { background: #eef1f4; font-weight: 700; }
img { display: block; max-width: 100%; max-height: 235mm; height: auto; width: auto; margin: 10pt auto; break-inside: avoid; page-break-inside: avoid; }
.caption { color: #555; font-size: 9pt; font-style: italic; margin: -4pt 0 10pt; break-before: avoid; }
blockquote { border-left: 3pt solid #c9cdd2; padding-left: 9pt; margin-left: 0; }
"""


def find_chromium() -> str:
    explicit = os.environ.get("PLAYWRIGHT_CHROMIUM")
    if explicit and Path(explicit).is_file():
        return explicit
    candidates = sorted(
        Path.home().glob(
            "Library/Caches/ms-playwright/chromium-*/chrome-mac-arm64/"
            "Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"
        ),
        reverse=True,
    )
    if candidates:
        return str(candidates[0])
    raise FileNotFoundError("Playwright Chromium executable not found")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    md = MarkdownIt("commonmark", {"html": True, "breaks": False}).enable("table")
    body = md.render(source)
    body = body.replace(
        '<p>Подпись к рисунку',
        '<p class="caption">Подпись к рисунку',
    )
    body = body.replace('</p>\n<p class="caption">', '</p>\n<p class="caption">')
    document = f'''<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Creality Inspect — руководство</title>
<style>{CSS}</style>
</head>
<body>{body}</body>
</html>
'''
    HTML.write_text(document, encoding="utf-8")

    executable = find_chromium()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=executable)
        page = browser.new_page()
        page.goto(HTML.as_uri(), wait_until="load", timeout=120_000)
        page.wait_for_function(
            """() => Array.from(document.images).every((img) => img.complete && img.naturalWidth > 0)""",
            timeout=120_000,
        )
        page.pdf(
            path=str(PDF),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
            display_header_footer=True,
            header_template='<div></div>',
            footer_template=(
                '<div style="font: 8px Arial; color: #666; width: 100%; '
                'text-align: center"><span class="pageNumber"></span> / '
                '<span class="totalPages"></span></div>'
            ),
            margin={"top": "16mm", "right": "15mm", "bottom": "18mm", "left": "15mm"},
        )
        browser.close()
    print(f"saved {HTML}")
    print(f"saved {PDF}")


if __name__ == "__main__":
    main()
