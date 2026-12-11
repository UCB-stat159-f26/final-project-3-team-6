ENV_NAME = bpd
NBCONVERT = jupyter nbconvert --to notebook --execute --inplace

.PHONY: env all test html clean

env:
	if conda env list | grep -q "^$(ENV_NAME) "; then \
		conda env update -n $(ENV_NAME) -f environment.yml --prune; \
	else \
		conda env create -f environment.yml; \
	fi
	conda run -n $(ENV_NAME) pip install -e .

# Every 01_* notebook runs before any 02_* notebook, so analysis notebooks
# can read processed data written by any dataset's cleaning notebook.
all:
	$(NBCONVERT) notebooks/*/01_*.ipynb
	$(NBCONVERT) notebooks/*/02_*.ipynb
	$(NBCONVERT) main.ipynb

test:
	pytest

html:
	# Use the active Conda environment's Node.js when a shell also loads NVM.
	PATH="$${CONDA_PREFIX:+$$CONDA_PREFIX/bin:}$$PATH" myst build --html

clean:
	rm -rf _build
