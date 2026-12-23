"""Where things are. The bodies in between (some 600 MB) go to models/feline-invaders/raw, which stays out of git."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.dirname(os.path.dirname(HERE)); MODEL = os.path.join(KIT, "models", "feline-invaders"); RAW = os.path.join(MODEL, "raw")
SHEET = os.path.join(KIT, "reference", "feline-invaders-logo-sheet.webp"); SITE = os.path.join(os.path.dirname(KIT), "docs")
os.makedirs(RAW, exist_ok=True); os.chdir(RAW)
