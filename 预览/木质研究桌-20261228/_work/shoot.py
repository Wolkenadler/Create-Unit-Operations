# -*- coding: utf-8 -*-
"""本地验证用：无头 Chrome 截图（swiftshader WebGL）。不属于预览页面的一部分。"""
import os
import sys
import subprocess
import tempfile
import shutil
from urllib.parse import quote

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(os.path.dirname(HERE), "index.html")
CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"
OUTDIR = os.path.join(HERE, "shots")
os.makedirs(OUTDIR, exist_ok=True)


def url(query):
    return "file:///" + quote(PAGE.replace("\\", "/"), safe="/:") + "?" + query


def shot(name, query, w=1600, h=1000, budget=9000):
    prof = tempfile.mkdtemp(prefix="chrome-desk-")
    out = os.path.join(OUTDIR, name + ".png")
    cmd = [CHROME, "--headless=new", "--user-data-dir=" + prof, "--no-first-run",
           "--hide-scrollbars", "--force-device-scale-factor=1",
           "--window-size=%d,%d" % (w, h),
           "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
           "--virtual-time-budget=%d" % budget,
           "--run-all-compositor-stages-before-draw",
           "--screenshot=" + out, url(query)]
    r = subprocess.run(cmd, capture_output=True, timeout=180)
    shutil.rmtree(prof, ignore_errors=True)
    ok = os.path.exists(out)
    print(("OK  " if ok else "FAIL") + " " + name + " -> " + out,
          "" if ok else r.stderr.decode("utf-8", "ignore")[-400:])


if __name__ == "__main__":
    shots = [
        ("a_persp", "form=A&view=persp", 1600, 1000),
        ("a_top", "form=A&view=top", 1600, 1000),
        ("a_front", "form=A&view=front", 1600, 1000),
        ("a_side", "form=A&view=side", 1600, 1000),
        ("a_back", "form=A&view=back", 1600, 1000),
        ("a_bottom", "form=A&view=bottom", 1600, 1000),
        ("a_topdetail", "form=A&view=topdetail", 1600, 1000),
        ("a_frontdetail", "form=A&view=frontdetail", 1600, 1000),
        ("a_sidedetail", "form=A&view=sidedetail", 1600, 1000),
        ("a_plinth", "form=A&view=persp&scene=plinth", 1600, 1000),
        ("a_close", "form=A&view=persp&az=3.9&el=0.72&dist=2.6&ty=0.62", 1600, 1000),
        ("a_west", "form=A&view=persp&az=0.72&el=0.42&dist=3.2&ty=0.5", 1600, 1000),
        ("a_south", "form=A&view=persp&az=0&el=0.36&dist=3.2&ty=0.5", 1600, 1000),
        ("narrow", "form=A&view=persp", 430, 900),
    ]
    only = sys.argv[1:]
    for s in shots:
        if only and s[0] not in only:
            continue
        shot(*s)
