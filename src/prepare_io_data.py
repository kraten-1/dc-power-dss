# -*- coding: utf-8 -*-
"""Builds the aggregated (23-sector) Thai IO table used by the DSS from the NESDC 2021 180-sector file.
Follows Chapter 3 section 3.2.4: Z = PURCHASER - WHOLESALE - RETAIL - TRANSPORT - IMPORT (producer-price domestic flows);
x = total input row (210) by column; v = total value added row (209) by column. Units: thousand baht -> million baht."""
import os, json, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(os.path.dirname(HERE)), "ข้อมูล IO สศช", "IO_Thailand_2021_180sectors.xlsx")
GROUPS = [  # (id, English, Thai, [(lo,hi),...])
 ("G01","Agriculture, forestry & fishing","เกษตร ป่าไม้ ประมง",[(1,29)]),
 ("G02","Mining & quarrying","เหมืองแร่",[(30,41)]),
 ("G03","Food, beverages & tobacco","อาหาร เครื่องดื่ม ยาสูบ",[(42,66)]),
 ("G04","Textiles, apparel & leather","สิ่งทอ เครื่องนุ่งห่ม หนัง",[(67,77)]),
 ("G05","Wood, paper & printing","ไม้ กระดาษ การพิมพ์",[(78,83)]),
 ("G06","Chemicals & petroleum products","เคมีภัณฑ์ ปิโตรเลียม",[(84,94)]),
 ("G07","Rubber & plastics","ยางและพลาสติก",[(95,98)]),
 ("G08","Non-metallic minerals","ผลิตภัณฑ์แร่อโลหะ (ซีเมนต์ แก้ว)",[(99,104)]),
 ("G09","Basic & fabricated metals","โลหะขั้นมูลฐานและผลิตภัณฑ์โลหะ",[(105,111)]),
 ("G10","Machinery, electrical & electronics","เครื่องจักร ไฟฟ้า อิเล็กทรอนิกส์",[(112,122),(129,131)]),
 ("G11","Motor vehicles & transport equipment","ยานยนต์และอุปกรณ์ขนส่ง",[(123,128)]),
 ("G12","Other manufacturing","อุตสาหกรรมอื่น",[(132,134)]),
 ("G13","Electricity","ไฟฟ้า",[(135,135)]),
 ("G14","Gas distribution & water supply","ท่อก๊าซและประปา",[(136,137)]),
 ("G15","Construction","ก่อสร้าง",[(138,144)]),
 ("G16","Wholesale & retail trade","ค้าส่งค้าปลีก",[(145,146)]),
 ("G17","Hotels & restaurants","โรงแรมและร้านอาหาร",[(147,148)]),
 ("G18","Transport & storage","ขนส่งและคลังสินค้า",[(149,158)]),
 ("G19","Telecommunications","โทรคมนาคมและไปรษณีย์",[(159,159)]),
 ("G20","Finance & insurance","การเงินและประกันภัย",[(160,162)]),
 ("G21","Real estate & business services","อสังหาริมทรัพย์และบริการธุรกิจ",[(163,164),(168,168)]),
 ("G22","Public admin, education & health","ราชการ การศึกษา สุขภาพ",[(165,165),(167,167),(169,169)]),
 ("G23","Other services","บริการอื่น ๆ",[(166,166),(170,180)]),
]
def build():
    d = pd.read_excel(SRC, header=1, dtype={"ROW": str, "COLUMN": str})
    ids = [f"{i:03d}" for i in range(1, 181)]; ix = {k: i for i, k in enumerate(ids)}
    core = d[d.ROW.isin(ids) & d.COLUMN.isin(ids)].copy()
    core["dom"] = core.PURCHASER - core.WHOLESALE - core.RETAIL - core.TRANSPORT - core.IMPORT
    Z = np.zeros((180, 180)); Z[core.ROW.map(ix), core.COLUMN.map(ix)] = core.dom
    x = np.zeros(180); r = d[(d.ROW == "210") & d.COLUMN.isin(ids)]; x[r.COLUMN.map(ix)] = r.PURCHASER
    v = np.zeros(180); r = d[(d.ROW == "209") & d.COLUMN.isin(ids)]; v[r.COLUMN.map(ix)] = r.PURCHASER
    P = np.zeros((180, len(GROUPS)))
    seen = []
    for g, (_, _, _, rngs) in enumerate(GROUPS):
        for lo, hi in rngs:
            for k in range(lo, hi + 1): P[k - 1, g] = 1; seen.append(k)
    assert sorted(seen) == list(range(1, 181)), "grouping must cover 1..180 exactly once"
    Zg = P.T @ Z @ P / 1000.0; xg = P.T @ x / 1000.0; vg = P.T @ v / 1000.0   # million baht
    return dict(Z180=Z, x180=x, v180=v, Zg=Zg, xg=xg, vg=vg)
if __name__ == "__main__":
    o = build(); e = [i for i, g in enumerate(GROUPS) if g[0] == "G13"][0]
    data = dict(source="NESDC Input-Output Table of Thailand 2021 (180 sectors), aggregated to 23 groups by Build script; units million baht",
                sectors=[dict(id=g[0], en=g[1], th=g[2]) for g in GROUPS], e=e,
                Z=np.round(o["Zg"], 3).tolist(), x=np.round(o["xg"], 3).tolist(), v=np.round(o["vg"], 3).tolist())
    json.dump(data, open(os.path.join(HERE, "io23.json"), "w", encoding="utf-8"), ensure_ascii=False)
    xx = o["xg"]; B = o["Zg"] / xx[:, None]
    print("e", e, "rho", max(abs(np.linalg.eigvals(B))), "Gee", np.linalg.inv(np.eye(23) - B)[e, e], "x_e", xx[e], "VA", o["vg"].sum())
    print("elec intermediate share", o["Zg"][e].sum() / xx[e])
