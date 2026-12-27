"""Where things are. What is measured on the way goes to models/gravy/raw/likeness; only outline.npz and coat.npz, next to form.py, are kept."""
import sys
from pathlib import Path

GRAVY = Path(__file__).resolve().parents[1]; KIT = GRAVY.parents[1]; sys.path.insert(0, str(GRAVY))
WORK = str(KIT / "models/gravy/raw/likeness") + "/"; ORIGINALS = str(KIT.parent / "reliaburger/slides/originals") + "/"; COAT = str(GRAVY / "coat.npz"); OUTLINE = str(GRAVY / "outline.npz")
Path(WORK).mkdir(parents=True, exist_ok=True)
