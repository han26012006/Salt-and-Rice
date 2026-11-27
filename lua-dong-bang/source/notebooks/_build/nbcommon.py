"""Shared pieces for the notebook builders (setup cell finds the Final Project folder in Colab or locally)."""
import nbformat as nbf

SETUP = r"""
import os, sys, glob, json, warnings, textwrap
from pathlib import Path
try:
    from google.colab import drive  # type: ignore
    drive.mount('/content/drive')
    hits = (glob.glob('/content/drive/MyDrive/Final Project/P12_salt_and_rice.pdf')
            + glob.glob('/content/drive/MyDrive/*/Final Project/P12_salt_and_rice.pdf')
            + glob.glob('/content/drive/Shareddrives/*/*/Final Project/P12_salt_and_rice.pdf'))
except ImportError:
    starts = [Path(os.environ.get('P12_BASE', Path.cwd())), *Path.cwd().parents]
    hits = [str(p / 'P12_salt_and_rice.pdf') for p in starts if (p / 'P12_salt_and_rice.pdf').exists()]
if not hits:
    raise FileNotFoundError('Final Project folder not found (see README) or set P12_BASE.')
BASE = Path(hits[0]).parent
DATA, CLEAN, DER, NB, FIG = BASE/'data', BASE/'data'/'clean', BASE/'data'/'derived', BASE/'notebooks', BASE/'report'/'figures'
FIG.mkdir(parents=True, exist_ok=True); DER.mkdir(parents=True, exist_ok=True)
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from matplotlib.collections import PatchCollection
from matplotlib.lines import Line2D
sys.path.insert(0, str(NB)); import house_style as hs
hs.use_house_style(); warnings.filterwarnings('ignore', category=FutureWarning)
SEED = 2026
print('BASE =', BASE)
"""


class Book:
    def __init__(self):
        self.cells = []

    def md(self, s):
        self.cells.append(nbf.v4.new_markdown_cell(s.strip("\n")))

    def code(self, s):
        self.cells.append(nbf.v4.new_code_cell(s.strip("\n")))

    def write(self, path):
        nb = nbf.v4.new_notebook(); nb.cells = self.cells
        nb.metadata = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'},
                       'language_info': {'name': 'python'}}
        nbf.write(nb, path); print('wrote', path, len(self.cells), 'cells')
