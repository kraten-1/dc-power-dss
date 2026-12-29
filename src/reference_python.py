# -*- coding: utf-8 -*-
"""Independent numpy reference implementation of the DSS model (used only to test the JavaScript)."""
import os, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
IO = json.load(open(os.path.join(H, "io23.json"), encoding="utf-8"))
Z = np.array(IO["Z"]); x = np.array(IO["x"]); v = np.array(IO["v"]); e = IO["e"]; ids = [s["id"] for s in IO["sectors"]]
n = len(x); A = Z / x[None, :]; B = Z / x[:, None]; G = np.linalg.inv(np.eye(n) - B); L = np.linalg.inv(np.eye(n) - A); ratio = v / x
CAPEX = {"G15": (.30, .05), "G10": (.35, .60), "G19": (.10, .20), "G21": (.10, .025), "G12": (.10, .20), "G20": (.05, 0.0)}
SC = {"S0": ("IT", 350.0), "S1": ("TWH", 6.0), "S2": ("IT", 3400.0), "S3": ("GROSS", 8800.0)}
def energy(sc, pue, lf):
    b, val = sc; return val * pue * lf * 8760 / 1e6 if b == "IT" else (val * lf * 8760 / 1e6 if b == "GROSS" else val)
def itmw(sc, pue, lf):
    b, val = sc; return val if b == "IT" else (val / pue if b == "GROSS" else val * 1e6 / (pue * lf * 8760))
def run(scn="S2", theta=0.5, pue=1.5, lf=0.6, eother=6/0.022, base="x", inc="total", cost=750000/3400, ny=6, dom=1.0, custom=None):
    sc = custom if custom else SC[scn]
    E, E0 = energy(sc, pue, lf), energy(SC["S0"], pue, lf)
    dE = max(E - E0, 0) if inc == "inc" else E
    sig = min(theta * dE / eother, 1.0)
    bs = x[e] if base == "x" else Z[e].sum()
    dxe = -sig * bs; dx = dxe / G[e, e] * G[e]; dva = dx * ratio
    it, it0 = itmw(sc, pue, lf), itmw(SC["S0"], pue, lf); dmw = max(it - it0, 0) if inc == "inc" else it
    df = np.zeros(n)
    for g, (sh, im) in CAPEX.items(): df[ids.index(g)] += dmw * cost * sh * min(1, (1 - im) * dom)
    plus = ((L @ df) * ratio).sum()
    return dict(E=E, sigma=sig, loss=dva.sum(), plus=plus, net=plus / ny + dva.sum(), top=int(np.argsort(dva + (np.arange(n) == e) * 1e18)[0]), dva=dva.tolist())
CASES = [dict(), dict(scn="S0"), dict(scn="S1", theta=1.0), dict(scn="S3", theta=0.25, pue=1.21, lf=0.8), dict(scn="S2", theta=1.0),
         dict(scn="S2", theta=0.5, base="S", inc="inc"), dict(scn="CUSTOM", custom=("TWH", 12.0), theta=0.7), dict(scn="CUSTOM", custom=("GROSS", 2000.0), theta=0.3, pue=1.8, lf=0.5, dom=0.6, ny=10),
         dict(scn="S3", theta=1.0, eother=60.0)]
out = []
for c in CASES:
    r = run(**{k: v for k, v in c.items()})
    c2 = dict(c); 
    if "custom" in c2: c2["customBasis"], c2["customValue"] = c2.pop("custom")
    out.append(dict(case=c2, **r))
json.dump(out, open(os.path.join(H, "reference_cases.json"), "w"), indent=0)
r = run(theta=1.0); print("default S2 theta=1:", r["E"], r["sigma"], r["loss"] / 1000, "bn  (180-sector file: -75.47)")
r = run(scn="S3", theta=1.0); print("S3 theta=1:", r["loss"] / 1000, "(file -130.38)")
r = run(scn="S2", theta=0.5); print("S2 theta=.5:", r["loss"] / 1000, "(file -37.74)", "plus", r["plus"] / 1000, "net/yr", r["net"] / 1000)
