"""Pair each page of the original scan with the corresponding Russian page."""
import pymupdf as pdf

from build import HEIGHT, WIDTH, box
from manual import DEST, SOURCE
from pdft.overlay import Overlay


def build_review():
    output = DEST.with_name("WM-100_review_ZH-RU.pdf")
    header = 28
    gap = 10
    right_x = WIDTH + gap
    proof = Overlay(None)
    with pdf.open(SOURCE) as original, pdf.open(DEST) as translated:
        if len(original) != len(translated):
            raise ValueError("The scan and its translation have different page counts")
        for i, original_page in enumerate(original):
            n = i + 1
            page = proof.doc.new_page(width=2 * WIDTH + gap, height=HEIGHT + header)
            page.draw_rect((0, 0, page.rect.width, header), color=None, fill=(.92, .94, .94))
            page.draw_rect((WIDTH, header, right_x, page.rect.height), color=None, fill=(.92, .94, .94))
            for x, label in [(0, "Китайский оригинал"), (right_x, "Русский перевод")]:
                box(page, proof.arch, (x + 14, 5, x + WIDTH - 14, header),
                    f"<b>{label}</b>　·　Страница {n} из {len(original)}", 11)
            original_page.remove_rotation()
            page.show_pdf_page(pdf.Rect(0, header, WIDTH, header + HEIGHT), original, i)
            if translated[i].get_contents():
                page.show_pdf_page(pdf.Rect(right_x, header, right_x + WIDTH, header + HEIGHT), translated, i)
        # Links copied after page creation can point forwards through the proof.
        for i, source_page in enumerate(translated):
            for link in source_page.get_links():
                if link["kind"] == pdf.LINK_GOTO:
                    rect = link["from"] + (right_x, header, right_x, header)
                    proof.doc[i].insert_link({"kind": pdf.LINK_GOTO, "from": rect, "page": link["page"]})
        proof.doc.set_toc(translated.get_toc())
    proof.doc.set_metadata({"title": "XMachine WM-100 — китайский оригинал и русский перевод"})
    temp = output.with_suffix(".building.pdf")
    proof.save(temp)
    proof.doc.close()
    temp.replace(output)
    print(output)


if __name__ == "__main__":
    build_review()
