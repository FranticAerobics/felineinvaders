"""Free sets and props for Gravy's frames, all CC0 from polyhaven.com, no account needed. They land in raw/sets, which stays out of the repo.

    python3 fetch_sets.py
"""
import json
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "models" / "gravy" / "raw" / "sets"
SKIES = {"warm_bar": "4k", "cobblestone_street_night": "4k", "leadenhall_market": "4k"}
THINGS = {"hamburger_buns": "2k", "wooden_cutting_board": "2k", "wooden_crate_01": "2k", "wooden_crate_02": "2k", "wicker_basket_01": "2k", "yellow_onion": "1k", "sweet_potato": "1k", "food_apple_01": "1k"}
GROUNDS = {"cobblestone_floor_08": "4k", "wood_table_001": "4k", "cobblestone_floor_04": "4k"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch"}), timeout=120).read()


def save(url, to, size=None):
    if to.exists() and (size is None or to.stat().st_size == size): return
    to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(get(url)); print(to.relative_to(OUT), round(to.stat().st_size / 1e6, 1), "MB", flush=True)


def files(name): return json.loads(get(f"https://api.polyhaven.com/files/{name}"))


if __name__ == "__main__":
    for k, size in SKIES.items(): f = files(k)["hdri"][size]["hdr"]; save(f["url"], OUT / f"{k}.hdr", f["size"])
    for k, size in THINGS.items():
        f = files(k)["blend"][size]["blend"]; save(f["url"], OUT / k / f"{k}.blend", f["size"])
        for path, g in f.get("include", {}).items(): save(g["url"], OUT / k / path, g["size"])
    for k, size in GROUNDS.items():
        f = files(k)
        for part, name in (("Diffuse", "col"), ("Rough", "rough"), ("nor_gl", "nor"), ("Displacement", "disp"), ("AO", "ao")):
            if part in f: g = f[part][size]["jpg"]; save(g["url"], OUT / k / f"{name}.jpg", g["size"])
