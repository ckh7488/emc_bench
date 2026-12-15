"""Print the offline R5 operating sheets from the same HTML used at the bench."""
import argparse
import os
from pathlib import Path

from playwright.sync_api import sync_playwright
from print_known_signal_check import append_to_manual

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "output/pdf/EMC_R5_Procedure.pdf"


def export(destination):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**({"executable_path":os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {"channel":"chrome"}))
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto((ROOT / "doc/EMC_Map.html").as_uri()+"#guide/start")
        page.emulate_media(media="print")
        page.evaluate("document.fonts.ready")
        page.wait_for_function("Array.from(document.querySelectorAll('#desk img')).every(e=>e.complete)")
        sheets = page.locator("#desk .dsheet:visible")
        if sheets.count() != 13 or errors:
            raise RuntimeError((sheets.count(), errors))
        # Chromium drops the interactive #verify fragments when it prints hidden tabs.
        page.locator('#desk .dtip:has(a[href^="#verify/"])').evaluate_all("""tips => {
            for (const tip of tips) {
                const heading = tip.querySelector("b");
                heading.textContent = "부록 A · 알려진 신호 검증";
                const first = tip.querySelector("a");
                for (const [key, label] of [["parts", "A1 준비물"], ["fixture", "A2 무전원 점검"]]) {
                    const link = document.createElement("a");
                    link.href = "known-signal-check.html#" + key;
                    link.textContent = label;
                    first.before(link, " · ");
                }
                for (const link of tip.querySelectorAll('a[href^="#verify/"]')) {
                    const key = link.hash.split("/")[1];
                    link.href = "known-signal-check.html#" + key;
                    link.prepend(key === "lisn" ? "A3 " : "A4 ");
                }
                const selfLink = tip.querySelector('a[href$="EMC_R5_Procedure.pdf"]');
                if (selfLink) {
                    selfLink.nextSibling.remove();
                    selfLink.remove();
                }
            }
        }""")
        pdf = page.pdf(format="A4", prefer_css_page_size=True, print_background=True,
                       outline=True, tagged=True)
        browser.close()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(append_to_manual(pdf))
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", default=DEFAULT)
    export(parser.parse_args().destination)
