"""Rebuild the four-page WM-100 pilot from the local scan and editable text."""
from html import escape
from io import BytesIO
from pathlib import Path

import pymupdf as pdf

from pdft.overlay import CSS, Overlay, hex2rgb
from content import HOME_INTRO, HOME_MODES, HOME_TOOLS, MACHINE_PARTS, SPECIFICATIONS, WARNINGS


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "WM-100_pilot_RU.pdf"
WIDTH, HEIGHT = 612, 792  # Letter, the size of all four selected source pages.
LEFT, RIGHT = 46, WIDTH - 46


def box(page, archive, bounds, markup, size, *, color="#20252a", align="left", leading=1.22):
    """Draw a text box at the requested size. Return its used height for flowing paragraphs."""
    rect = pdf.Rect(bounds)
    style = f"font-size:{size}pt;line-height:{leading};color:{color};text-align:{align}"
    spare, _ = page.insert_htmlbox(rect, f'<div style="{style}">{markup}</div>',
                                   css=CSS, archive=archive, scale_low=1)
    if spare < 0:
        raise ValueError(f"Text exceeds {bounds} on pilot page {page.number + 1}: {markup}")
    return rect.height - spare


def page_frame(doc, archive, source_number, section, color):
    page = doc.new_page(width=WIDTH, height=HEIGHT)
    box(page, archive, (LEFT, 24, RIGHT, 49), f"<b>XMACHINE</b>　/　{section}", 10,
        color="#616974")
    edge = 0 if source_number % 2 else WIDTH - 5
    page.draw_rect((edge, 45, edge + 5, 194), color=None, fill=hex2rgb(color))
    page.draw_line((LEFT, 745), (RIGHT, 745), color=hex2rgb("#d2d7da"), width=0.6)
    box(page, archive, (LEFT, 753, 335, 776), f"WM-100　·　Страница {source_number} исходного PDF",
        9, color="#616974")
    box(page, archive, (490, 751, RIGHT, 777), f"<b>{source_number - 2:02}</b>", 11,
        align="right")
    return page


def table(page, archive, top, headings, rows, *, first_width, size=10.4, padding=3.2):
    def cell(text):
        return escape(text).replace("\n", "<br>")

    markup = ['<table style="width:100%;border-collapse:collapse"><tr>']
    for label, width in zip(headings, (first_width, 100 - first_width)):
        markup.append(f'<td style="width:{width}%;padding:5pt;background-color:#dbe0e6">'
                      f'<b>{cell(label)}</b></td>')
    markup.append("</tr>")
    for index, row in enumerate(rows):
        bg = "#f4f6f7" if index % 2 == 0 else "#ffffff"
        style = (f"vertical-align:middle;padding:{padding}pt 5pt;background-color:{bg};"
                 "border-bottom:0.5pt solid #d6dade")
        markup.append("<tr>" + "".join(f'<td style="{style}">{cell(v)}</td>' for v in row) + "</tr>")
    markup.append("</table>")
    box(page, archive, (LEFT, top, RIGHT, 733), "".join(markup), size, leading=1.12)


def crop(page, target, image, region):
    """Place only the original illustration pixels. All crops use the upright 200 dpi image."""
    data = BytesIO()
    image.crop(region).save(data, format="PNG")
    page.insert_image(pdf.Rect(target), stream=data.getvalue())


def warnings_page(page, archive):
    cx, cy = LEFT + 10, 86
    diamond = [(cx, cy-9), (cx+9, cy), (cx, cy+9), (cx-9, cy), (cx, cy-9)]
    page.draw_polyline(diamond, color=None, fill=hex2rgb("#b52a57"))
    box(page, archive, (cx-6, cy-7, cx+6, cy+9), "<b>!</b>", 10, color="#ffffff",
        align="center")
    box(page, archive, (LEFT+27, 70, RIGHT, 109), "<b>Важные предупреждения</b>", 23)
    y = 131
    for title, text in WARNINGS:
        y += box(page, archive, (LEFT, y, RIGHT, 730), f"<b>{escape(title)}</b>", 13,
                 color="#a82a51") + 3
        y += box(page, archive, (LEFT, y, RIGHT, 730), escape(text), 11.6, leading=1.32) + 15


def machine_page(page, archive, scan):
    box(page, archive, (LEFT, 70, RIGHT, 111), "<b>1.1　Индикация и управление станком</b>", 21)
    page.draw_line((LEFT, 121), (RIGHT, 121), color=hex2rgb("#d2d7da"), width=0.6)
    box(page, archive, (LEFT, 139, RIGHT, 185),
        "<b>1.1.1　Устройство и технические характеристики станка</b>", 15,
        color="#5e7427")
    crop(page, (68, 195, 544, 526), scan, (255, 641, 1320, 1491))
    table(page, archive, 558, ("Поз.", "Наименование"), MACHINE_PARTS, first_width=22,
          size=12, padding=6)


def specs_page(page, archive):
    box(page, archive, (LEFT, 57, RIGHT, 93), "<b>Технические характеристики</b>", 20)
    table(page, archive, 98, ("Параметр", "Значение"), SPECIFICATIONS, first_width=49,
          size=10, padding=3.0)


def home_screen(page, archive, scan, top):
    # Local coordinates match the 200 dpi screen crop, before scaling to the PDF.
    screen = scan.crop((190, 688, 1372, 1436))
    scale = (RIGHT - LEFT) / 1170

    def rect(x0, y0, x1, y1):
        return pdf.Rect(LEFT + (x0-6)*scale, top + (y0-8)*scale,
                        LEFT + (x1-6)*scale, top + (y1-8)*scale)

    def fill(bounds, color):
        page.draw_rect(rect(*bounds), color=None, fill=hex2rgb(color))

    def image_region(region):
        crop(page, rect(*region), screen, region)

    fill((6, 8, 1176, 740), "#262829")
    image_region((18, 19, 1167, 62))  # Status icons, logo, clock.
    for i, (name, description, _) in enumerate(HOME_MODES):
        x = (14, 401, 788)[i]
        fill((x, 71, x+380, 510), "#414244")
        image_region((x, 195, x+380, 509))
        box(page, archive, rect(x+15, 92, x+374, 142), f"<b>{name}</b>", 11.6,
            color="#ffffff")
        box(page, archive, rect(x+15, 144, x+372, 191), description, 8,
            color="#e1e3e5")
    crop(page, rect(285, 96, 365, 128), screen, (195, 113, 275, 145))  # PRO badge.
    fill((545, 307, 628, 345), "#597342")
    box(page, archive, rect(545, 313, 628, 345), "<b>Quick Mill</b>", 7,
        color="#ffffff", align="center")
    for i, (name, _) in enumerate(HOME_TOOLS):
        x = 14 + i*291
        fill((x, 518, x+287, 733), "#393a3b")
        icon = (x+101, 563, x+177, 639)
        image_region(icon)
        box(page, archive, rect(x+4, 653, x+282, 710), f"<b>{name}</b>", 10,
            color="#ffffff", align="center")


def home_page(page, archive, scan):
    box(page, archive, (LEFT, 71, RIGHT, 113), "<b>Главный экран</b>", 23)
    box(page, archive, (LEFT, 127, RIGHT, 209), HOME_INTRO, 12, leading=1.34)
    home_screen(page, archive, scan, 212)
    names = [(en, ru) for en, _, ru in HOME_MODES] + HOME_TOOLS
    table(page, archive, 557, ("Кнопка на схеме", "Назначение"), names, first_width=40,
          size=10.3, padding=2.8)
    box(page, archive, (LEFT, 710, RIGHT, 738),
        "Подписи на схеме переведены с китайского.", 9, color="#616974")


def main():
    overlay = Overlay(None)
    doc, archive = overlay.doc, overlay.arch
    with pdf.open(ROOT / "source.pdf") as src:
        warnings_page(page_frame(doc, archive, 5, "Техника безопасности", "#d78246"), archive)
        machine_page(page_frame(doc, archive, 13, "Описание станка", "#879f44"), archive,
                     src[12].get_pixmap(dpi=200).pil_image())
        specs_page(page_frame(doc, archive, 14, "Описание станка", "#879f44"), archive)
        home_page(page_frame(doc, archive, 51, "Интерфейс станка", "#5185af"), archive,
                  src[50].get_pixmap(dpi=200).pil_image())
    doc.set_toc([[1, title, i] for i, title in enumerate(
        ["Важные предупреждения", "Устройство станка", "Технические характеристики", "Главный экран"], 1)])
    doc.set_metadata({"title": "XMachine WM-100 — пилот перевода руководства пользователя"})
    OUT.parent.mkdir(exist_ok=True)
    overlay.save(OUT)
    doc.close()


if __name__ == "__main__":
    main()
