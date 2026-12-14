"""Check r1_input.npz against the original R1 ZIP or write an independent copy with --out."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np

R1_SHA256="80068479411cb802d3fbfbbbf31c06bf5f411bbab9fd7aa6b8519ed5d1aa37e8"
HERE=Path(__file__).resolve().parent

def extract(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==R1_SHA256, "Expected ISN_R1.zip"
    with ZipFile(archive) as z:
        def read(path):
            return io.BytesIO(z.read("ISN_R1/sim/"+path))
        tab=list(csv.DictReader(io.TextIOWrapper(read("results/nominal.csv"),encoding="utf-8")))
        result={}
        for k in (2,4):
            c=np.genfromtxt(read(f"results/test_{k}.csv"),delimiter=",",names=True)
            keys=list(c.dtype.names[9:])
            assert len(keys)==24 and np.array_equal(c["case"],np.arange(1920))
            result["keys"]=np.array(keys)
            result[f"p{k}"]=np.stack([c[i] for i in keys])
            result[f"pass{k}"]=c["passes"].astype(bool)
            for model in ("WE4","LT4"):
                tag=f"{k}_{model}"
                with np.load(read(f"data/R1_{tag}.npz"),allow_pickle=False) as matrix:
                    f=matrix["f"]
                    assert np.array_equal(f,result.get("F",f))
                    result["F"]=f
                    result[tag]=matrix["y"]
                nominal=next(row for row in tab if row["rear"]==model and row["pairs"]==str(k))
                result["ref"+tag]=np.array(list(nominal.values())[2:],float)
                dm=np.loadtxt(read(f"data/dm_{tag}_base.csv"),delimiter=",",skiprows=1)
                keep=np.isin(dm[:,0],[1.5e5,1e6,10e6,30e6,62.5e6,80e6,100e6,125e6,250e6])
                result["dm"+tag]=dm[keep,:3]
    return {"F":result.pop("F"),**result}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    arrays=extract(args.archive)
    if args.out:
        np.savez_compressed(args.out,**arrays)
    else:
        with np.load(HERE/"r1_input.npz",allow_pickle=False) as source:
            assert set(source)==set(arrays)
            for key,array in arrays.items():
                assert np.array_equal(array,source[key]),key
        print("All",len(arrays),"input arrays match the R1 archive.")
