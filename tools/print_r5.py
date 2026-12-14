"""Print the offline R5 operating sheets from the same HTML used at the bench."""
import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "output/pdf/EMC_R5_Procedure.pdf"


def export(destination):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto((ROOT / "doc/EMC_Map.html").as_uri())
        page.emulate_media(media="print")
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.querySelectorAll('#desk img')).every(e=>e.complete)")
        sheets = page.locator("#desk .dsheet:visible")
        if sheets.count() != 15 or errors:
            raise RuntimeError((sheets.count(), errors))
        pdf = page.pdf(format="A4", prefer_css_page_size=True, print_background=True,
                       outline=True, tagged=True)
        browser.close()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(pdf)
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=DEFAULT)
    export(parser.parse_args().destination)
