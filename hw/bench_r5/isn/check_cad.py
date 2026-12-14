"""Run KiCad ERC, DRC with refill and parity, then compare the two netlists with R1."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
# From ISN_R1/check/ISN_{2,4}P.xml. Includes every net assignment, component value and footprint.
R1={2:"2c82b47b7c917c3f5f450eda10bad17a5cdc822cab6f8daa7dd0cc6e2eb10254",
    4:"9b0acc7fec77df4de8493f2a894ada3dd393f76db4f96536caf052cca7797e2d"}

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
    assert signature==R1[k], (board,signature)
    print(board,"R1 match",len(pins),"pins and",len(bom),"components")

if __name__=="__main__":
    subprocess.run(["kicad-cli","version"],check=True)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        shutil.copytree(HERE/"Split.pretty",tmp/"Split.pretty")
        for k in (2,4):
            check(tmp,k)
