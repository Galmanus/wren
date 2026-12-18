"""Seed 2 alone, in a second notebook, with the code cells of the notebook that is already running.

  python build_seed2.py running.ipynb seed2.ipynb
"""
import json, sys

src, dst = sys.argv[1:]
nb = json.load(open(src))
cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
setup, files = cells[0], [c for c in cells if c["source"].startswith("%%writefile")]
study = dict(setup, id="study", source="""import json
OUT = f'{ROOT}/runs'
ONLY = "import run_all; every = run_all.jobs; run_all.jobs = lambda *a: [j for j in every(*a) if j[2] == 2]; run_all.main()"
sh(sys.executable, '-c', ONLY, '--out', OUT, '--seeds', '3', '--hours', '7', '--extra=')""")
assert files and "character.py" in "".join(c["source"][:40] for c in files)
nb["cells"] = [setup, *files, study]
json.dump(nb, open(dst, "w"), indent=1)
print(len(files), "files,", len(nb["cells"]), "cells")
