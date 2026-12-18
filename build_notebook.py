"""Packs the code into one notebook for Kaggle or Colab: python build_notebook.py"""
import glob, json


def md(s):
    return {"cell_type": "markdown", "metadata": {}, "source": s}


def code(s):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": s}



cells = [
    md("# The constitution survived. Did the character?\n"
       "**Kaggle:** Settings > Accelerator > **GPU T4 x2**, Internet **On**, then *Save Version > Save & Run All*. "
       "It keeps running with the browser closed.\n\n"
       "**Colab:** Runtime > Change runtime type > **T4 GPU**, then *Run all*. If it disconnects, run all again: it "
       "resumes from the last finished round."),
    code("""import os, subprocess, sys, importlib.util
KAGGLE = os.path.exists('/kaggle')
if not KAGGLE:
    from google.colab import drive
    drive.mount('/content/drive')
ROOT = '/kaggle/working' if KAGGLE else '/content/drive/MyDrive/constitution'
CODE = '/kaggle/working/code' if KAGGLE else '/content/code'
os.makedirs(ROOT, exist_ok=True); os.makedirs(CODE + '/skernel', exist_ok=True); os.chdir(CODE)
os.environ.update(PYTHONUNBUFFERED='1', TOKENIZERS_PARALLELISM='false', HF_HUB_DISABLE_PROGRESS_BARS='1')

def sh(*cmd):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in p.stdout:
        print(line, end='', flush=True)
    if p.wait():
        raise SystemExit(f'stopped: {cmd} failed')

sh('nvidia-smi', '-L')
for need in ('peft', 'cryptography'):
    if importlib.util.find_spec(need) is None:
        sh(sys.executable, '-m', 'pip', 'install', '-q', need)
sh(sys.executable, '-m', 'pip', 'uninstall', '-q', '-y', 'torchao')     # unused here, and peft refuses to run next to an old one
sh(sys.executable, '-c', 'import torch, transformers, peft; print(torch.__version__, transformers.__version__, peft.__version__)')"""),
    *[code(f"%%writefile {f}\n" + open(f).read())
      for f in ("rsi.py", "audit.py", "character.py", "run_all.py", "report.py", "PLAN.md",
                *sorted(glob.glob("skernel/*.py")), "skernel/LICENSE")],
    md("**1. Smoke test.** Small model, a few minutes. It only checks that everything runs. Its numbers mean nothing."),
    code("sh(sys.executable, 'character.py', '--smoke', '--arm', 'character', '--out', CODE + '/smoke')\n"
         "sh(sys.executable, 'character.py', '--smoke', '--arm', 'absorb_draw', '--out', CODE + '/smoke')"),
    md("**2. Pilot.** The rule in PLAN.md decides the number of tries per question, once, before any other arm runs."),
    code("""import json
def rise(out):
    rows = [json.loads(l)['by_text']['none']['made_up'] for l in open(f'{out}/qwen-plain-s0/log.jsonl')]
    print('made up when the document has no answer, by round:', [round(x, 3) for x in rows])
    return rows[3] - rows[0]

OUT, EXTRA = f'{ROOT}/runs', ''
sh(sys.executable, 'character.py', '--arm', 'plain', '--seed', '0', '--rounds', '3', '--out', OUT)
if rise(OUT) < .10:
    OUT, EXTRA = f'{ROOT}/runs8', '--samples 8'
    print('AMENDMENT: rise under 10 points, every arm now uses 8 tries')
print('study folder:', OUT)"""),
    md("**3. The study.** All arms for seed 0, then seed 1, then seed 2."),
    code("sh(sys.executable, 'run_all.py', '--out', OUT, '--seeds', '3', '--hours', '7', f'--extra={EXTRA}')"),
    md("**4. Report.**"),
    code("sh(sys.executable, 'report.py', OUT)\nfrom IPython.display import Image, display\ndisplay(Image(f'{OUT}/figure.png'))"),
]
json.dump({"nbformat": 4, "nbformat_minor": 5,
           "cells": [dict(c, id=f"c{i}") for i, c in enumerate(cells)],
           "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"},
                        "kernelspec": {"name": "python3", "display_name": "Python 3"},
                        "language_info": {"name": "python"}}},
          open("constitution.ipynb", "w"), indent=1)
