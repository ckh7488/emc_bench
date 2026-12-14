"""Run KiCad ERC, DRC with refill and parity, then compare the two netlists with the R1 electrical baseline."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
# R1 reference XML with only the retired mechanical single-pin GND terminal removed.
# All remaining pins, component values and footprint IDs are part of this signature.
ELECTRICAL={2:"e939742bd0b45b1ddb31f4305b2b55a7557b49a20875ae29c0bee3cfe1cce807",
            4:"cf27e46c5b1ef494524f104a40eca8265d74182ad80ec7fd1493598091fdb0fe"}

def check(tmp,k):
    board=f"ISN_{k}P"
    shutil.copytree(HERE/board,tmp/board)
    base=tmp/board/board
    for ext,cmd in [("sch",["erc"]),("pcb",["drc","--schematic-parity","--refill-zones"])]:
        subprocess.run(["kicad-cli",ext,*cmd,"--format","json","--exit-code-violations",
            "-o",tmp/f"{board}_{ext}.json",base.with_suffix(".kicad_"+ext)],check=True)
    xml=tmp/f"{board}.xml"
    subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
        "-o",xml,base.with_suffix(".kicad_sch")],check=True)
    root=ET.parse(xml)
    pins=sorted((z.get("ref"),z.get("pin"),n.get("name")) for n in root.findall("nets/net") for z in n.findall("node"))
    bom=sorted((c.get("ref"),c.findtext("value"),c.findtext("footprint")) for c in root.findall("components/comp"))
    signature=hashlib.sha256(json.dumps([pins,bom],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    assert signature==ELECTRICAL[k], (board,signature)
    print(board,"R1.2 electrical match",len(pins),"pins and",len(bom),"components")

if __name__=="__main__":
    subprocess.run(["kicad-cli","version"],check=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        shutil.copytree(HERE/"Split.pretty",tmp/"Split.pretty")
        for k in (2,4):
            check(tmp,k)
