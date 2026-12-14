"""Replay a measured in-operation current decrease. Never communicates with instruments."""
import argparse
import math

from compare import Case, MODELS, solve


def run(v, before, after, fall90, capacitances, series_r, wire, side):
    values = [v, before, after, fall90, series_r, wire, *capacitances]
    if (not all(map(math.isfinite, values)) or not 0 <= after < before <= 2.5 or
            min(fall90, series_r, wire, *capacitances) <= 0 or v not in (24, 60)):
        raise ValueError("Check units and operating range: 24/60 V, 0 <= after < before <= 2.5 A.")
    # Linear equivalent only. A source-off trace is not a fixed-supply load release.
    full = fall90 / .8
    for c in capacitances:
        for design, u in MODELS:
            if design == "trial":
                continue
            q = Case(design, u, V=v, A=before, remaining_A=after, C_uF=c, edge_us=full, side=side,
                     step_ns=min(20, full*25), esr=series_r, wire_nH=wire)
            r = solve(q)
            yield [c, design, u, *[r.get(k) for k in
                   ("start_V","min_V","peak_V","half_us","RF_Vpk","load_Vpk","load_half_us","D13_Apk","BAT_Apk")]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--volts", type=int, choices=(24,60), required=True)
    parser.add_argument("--before", type=float, required=True)
    parser.add_argument("--after", type=float, required=True)
    parser.add_argument("--fall90-us", type=float, required=True, help="90 to 10 percent of the actual current change")
    parser.add_argument("--cap-uf", type=float, required=True, nargs="+", help="Effective C estimates, not raw unpowered readings")
    parser.add_argument("--esr", type=float, required=True)
    parser.add_argument("--wire-nh", type=float, required=True, help="Per conductor from test fixture to DUT")
    parser.add_argument("--side", choices=("+","-"), default="+")
    args = parser.parse_args()
    print("C_uF,model,uH,start_V,min_V,peak_V,half_us,RF_Vpk,load_Vpk,load_half_us,D13_Apk,BAT_Apk")
    for line in run(args.volts, args.before, args.after, args.fall90_us, args.cap_uf,
                    args.esr, args.wire_nh, args.side):
        print(",".join("" if v is None else f"{v:.8g}" if isinstance(v,float) else str(v) for v in line))
