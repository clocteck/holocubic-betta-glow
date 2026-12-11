"""Rebuild BettaGlow's assets in a scratch directory using Chrome, Node, Python, numpy, Pillow and opencv-python."""
import concurrent.futures
import pathlib
import shutil
import subprocess
import sys
import tempfile
import urllib.request

src = pathlib.Path(__file__).resolve().parent
package = src.parent / "package"
revision = "6c0676c400026191ac5aa0d95ca3976239c7658c"
base = f"https://raw.githubusercontent.com/chaseleantj/deskworlds/{revision}/"
files = ["LICENSE", "vendor/three.core.js", "vendor/three.module.js"]
files += ["scenes/bettascape/src/" + n + ".js" for n in ("render", "behaviour", "food", "rig", "shaders")]

with tempfile.TemporaryDirectory() as work:
    folder = pathlib.Path(work)
    def fetch(name):
        with urllib.request.urlopen(base + name, timeout=60) as r:
            (folder / pathlib.Path(name).name).write_bytes(r.read())
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(fetch, files))
    shutil.copy(src / "render.cjs", folder)
    subprocess.run([shutil.which("npm"), "install", "--no-audit", "--no-fund", "playwright-core@1.65.2"], cwd=folder, check=True)
    for color in ("pink", "reef"):
        subprocess.run(["node", "render.cjs", color], cwd=folder, check=True)
        subprocess.run([sys.executable, str(src / "pack.py")], cwd=folder, check=True)
        shutil.copy(folder / "betta.pack", package / (color + ".pack"))
        shutil.copy(folder / "main.png", package / ("pink.png" if color == "pink" else "main.png"))
    shutil.copy(folder / "LICENSE", package / "LICENSE")


subprocess.run([sys.executable, str(src / "variants.py")], check=True)
for script in ("bridges.py", "strips.py"):
    subprocess.run([sys.executable, str(src / script)], check=True)
