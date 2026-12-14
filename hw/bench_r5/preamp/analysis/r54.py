"""R5.4 uses the R5.3 RF stage. Add M4.2 insertion loss in a matched system."""
import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def calculate():
    receiver = read(HERE.parents[1] / "limiter/RX_M42/S.csv")
    gain = {
        int(row["Hz"]): 20 * math.log10(math.hypot(float(row["S21_re"]), float(row["S21_im"])))
        for row in receiver
    }
    for row in read(HERE / "probe_band.csv"):
        f = int(row["MHz"]) * 1_000_000
        if f > max(gain):
            continue
        rx = gain[f]
        amp, bypass = row["R5_3_AMP_dB"], row["BYP_dB"]
        # Leave the uncharacterized 30 MHz amplifier gain blank.
        yield (row["MHz"], amp, bypass, f"{rx:.4f}",
               f"{float(amp) + rx:.4f}" if amp else "", f"{float(bypass) + rx:.4f}")


if __name__ == "__main__":
    with (HERE / "r54.csv").open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(("MHz", "AMP_dB", "BYP_dB", "M42_S21_dB", "AMP_M42_dB", "BYP_M42_dB"))
        out.writerows(calculate())
