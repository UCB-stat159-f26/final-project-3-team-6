# Berkeley Police Transparency Data Analysis

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/UCB-stat159-f26/final-project-3-team-6/main)

**Website:** <https://ucb-stat159-f26.github.io/final-project-3-team-6/>

This project analyzes publicly available data from the
Berkeley Police Transparency Hub to better understand
police activity, geographic patrol areas, arrest outcomes,
and community traffic concerns.

Using reproducible data cleaning, statistical analysis,
and visualizations, we examine patterns across four
datasets and discuss the implications and limitations
of our findings.

## Data

All data comes from the [Berkeley Police Transparency Hub](https://bpd-transparency-initiative-berkeleypd.hub.arcgis.com/search).

| Dataset | Owner |
|---|---|
| Use of Force | Vir |
| Police Beats | Vincent |
| Calls for Service | Ayush |
| Community Traffic Concern Survey | Ayush |

## Running the analysis

```bash
make env                 # create or update the `bpd` conda environment
conda activate bpd
make all                 # run every notebook
make test                # run the test suite
make html                # build the website locally into _build/html
```

## Repository structure

```
data/
  raw/                  # files as downloaded from the Hub
  processed/            # cleaned outputs written by the 01_* notebooks
figures/<dataset>/      # saved figures, reused by main.ipynb
notebooks/<dataset>/
  01_<dataset>_cleaning.ipynb
  02_<dataset>_analysis.ipynb
src/bpd/                # importable package (`from bpd import arrests`)
  paths.py              # DATA_RAW, DATA_PROCESSED, FIGURES
  <dataset>.py          # functions for each dataset
tests/test_<dataset>.py
main.ipynb              # main narrative, no heavy computation
contributions.ipynb     # author contributions and reflections
myst.yml                # website config and table of contents
```

`make all` runs every `01_*` notebook before any `02_*` notebook, so an analysis notebook can use processed data from any dataset.

## Team workflow

To keep merge conflicts to a minimum:

- **Edit only the files you own.** Each dataset has its own notebooks, module in `src/bpd/`, test file, and figure folder.
- **Shared notebooks** (`main.ipynb`, `contributions.ipynb`) already have one section per person. Edit only your own cells, and pull right before you edit them.
- **Shared config** (`environment.yml`, `Makefile`, `myst.yml`): keep changes small and merge them quickly. The website table of contents already lists every notebook, so it shouldn't need edits.
- **Branch per task**, e.g. `vir/arrests-cleaning`. Open a PR into `main` and have a teammate review it.
- Save processed data to `data/processed/<dataset>_*.csv` and figures to `figures/<dataset>/` so file names never collide.
- Set random seeds for anything stochastic.

## License

Code is BSD 3-Clause; text and figures are CC BY 4.0. See [LICENSE](LICENSE).
