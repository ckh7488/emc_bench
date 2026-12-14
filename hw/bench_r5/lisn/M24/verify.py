"""M2.4 pickup and M4.2 receiver. Power-side trace parasitics inherited from the earlier model."""
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "M23"))
import model
import robustness as study

rx = here.parents[1] / "limiter/RX_M42"


def receivers():
    response = {}
    model.old.SUB = "RX4"
    for tol in [0, -1, 1]:
        lib = (rx / "RX4.lib").read_text()
        for i in range(1, 5):
            lib = lib.replace(f" c{i} 100n", f" c{i} {100 + tol*5}n")
        model.old.RX = lib
        response[tol] = model.old.rx_response()
    np = model.np
    f, sr, si, tr, ti, *_ = np.loadtxt(rx / "S.csv", delimiter=",", skiprows=1).T
    q = sr + 1j*si
    y, h = response[0]
    assert np.array_equal(f, model.old.F)
    assert max(abs(y - .02*(1-q)/(1+q))) < 1e-7
    assert max(abs(h - (tr+1j*ti)/(1+q))) < 1e-6
    return response


if __name__ == "__main__":
    model.OUT = here / "results"
    study.rx_models = receivers
    if "--stress-only" not in sys.argv:
        study.run(["local56"], 6, dense=True)
    import audit
    audit.rx_models = receivers
    study.DESIGNS = {name: ("J5", pf) for name, pf in [("local56", 5.6), ("trim33", 3.3), ("trim82", 8.2), ("open", 0)]}
    audit.stress()
    print((model.OUT / "joint_stress.csv").read_text())
    rx_data = receivers()
    data = []
    for name, group, c6, tol, opts in list(model.cases())[:5]:
        data.extend(model.evaluate(model.network(add_p=5.6, add_n=5.6, **opts), name, group, c6, tol, rx_data, True))
    model.save("bias.csv", data)

