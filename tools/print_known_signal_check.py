"""Render the known-signal procedure and append it to the R5 manual."""
import io
import os
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "output/pdf/EMC_Known_Signal_Check.pdf"
SECTIONS = ["parts", "fixture", "lisn", "isn", "signals", "run"]


def render():
    with sync_playwright() as pw:
        options = {"executable_path": os.environ["CHROMIUM"]} if os.environ.get("CHROMIUM") else {"channel": "chrome"}
        browser = pw.chromium.launch(**options)
        page = browser.new_page(offline=True)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto((ROOT/"doc/known-signal-check.html").as_uri())
        page.emulate_media(media="print")
        page.evaluate("document.fonts.ready")
        assert page.locator(".sheet").evaluate_all("xs=>xs.map(x=>x.id)") == SECTIONS and not errors, errors
        pdf = page.pdf(format="A4", prefer_css_page_size=True, print_background=True)
        browser.close()
    reader = PdfReader(io.BytesIO(pdf))
    assert len(reader.pages) == 6, f"Appendix overflow: {len(reader.pages)} pages"
    writer = PdfWriter()
    writer.append(reader)
    # Browser print resolves repository-relative links to this workstation's file URLs.
    for p in writer.pages:
        for ref in list(p.get("/Annots", [])):
            item = ref.get_object()
            if str(item.get("/A", {}).get("/URI", "")).startswith("file:"):
                p["/Annots"].remove(ref)
    output = io.BytesIO()
    writer.write(output)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(output.getvalue())
    return output.getvalue()


def append_to_manual(base):
    writer = PdfWriter()
    writer.append(io.BytesIO(base))
    appendix_start = len(writer.pages)
    if appendix_start != 13:
        raise ValueError(f"Expected 13 procedure pages before appendix A, got {appendix_start}")
    writer.append(io.BytesIO(render()), outline_item="부록 A · 알려진 신호 검증")
    # Printed HTML links must not point back to the authoring workstation.
    for index, page in enumerate(writer.pages[:appendix_start]):
        linked = set()
        for ref in list(page.get("/Annots", [])):
            item = ref.get_object()
            uri = str(item.get("/A", {}).get("/URI", ""))
            if "known-signal-check.html" in uri:
                key = uri.partition("#")[2] or "parts"
                target = writer.pages[appendix_start + SECTIONS.index(key)]
                linked.add(key)
                item[NameObject("/A")] = DictionaryObject({
                    NameObject("/S"): NameObject("/GoTo"),
                    NameObject("/D"): ArrayObject([target.indirect_reference, NameObject("/Fit")])})
            elif uri.startswith("file:"):
                page["/Annots"].remove(ref)
        if index in (0, 2) and linked != set(SECTIONS[:4]):
            raise ValueError(f"Check appendix links on page {index+1}: {linked}")
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


if __name__ == "__main__":
    render()
    print(TARGET)
