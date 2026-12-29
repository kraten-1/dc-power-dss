# -*- coding: utf-8 -*-
"""Embeds io23.json into template.html -> ../index.html (single self-contained file)."""
import os, json
H = os.path.dirname(os.path.abspath(__file__))
t = open(os.path.join(H, "template.html"), encoding="utf-8").read()
d = json.load(open(os.path.join(H, "io23.json"), encoding="utf-8"))
assert "/*__IO_DATA__*/null" in t
out = t.replace("/*__IO_DATA__*/null", json.dumps(d, ensure_ascii=False, separators=(",", ":")))
open(os.path.join(os.path.dirname(H), "index.html"), "w", encoding="utf-8").write(out)
print("index.html written", len(out) // 1024, "KB")
