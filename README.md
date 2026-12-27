# SymPy → TikZ exporter (examples)

Small utilities to convert SymPy expressions into TikZ drawings and (optionally) PDFs.

## Quick example

1. Enable debug logging (optional):

```python
import logging
logging.basicConfig(level=logging.DEBUG)
# Show debug messages from this module specifically
logging.getLogger('test.generatedByAI').setLevel(logging.DEBUG)
```

2. Use the helper script to generate `.tex` files (no PDF compile):

```
# Run with your Python executable (example with conda Python used in this repo):
C:/PF/anaconda3/python.exe test\run_custom_debug.py
```

3. Or call the function directly from Python:

```python
from test.generatedByAI import sympy_to_tikz_pdf
import sympy
x, y = sympy.symbols('x y')
expr = (x**2 + y) / (x - 1)
# Generate styled TikZ .tex (skip PDF compile for quick iteration)
sympy_to_tikz_pdf(expr, filename='expression_custom', fill='gray!8', font_cmd=r"\\sffamily\\normalsize", drop_shadow=True, compile_pdf=False)

# One-line quick example (same as in module docstring):
# sympy_to_tikz_pdf(sympy.sympify('(x**2 + y)/(x - 1)'), filename='expression_custom', fill='gray!8', compile_pdf=False)

# Tips:
# - Enable debug logging (shows internal messages for dot2tex/pdflatex):
#     import logging
#     logging.basicConfig(level=logging.DEBUG)
#     logging.getLogger('test.generatedByAI').setLevel(logging.DEBUG)
# - Fast iteration: pass `compile_pdf=False` to `sympy_to_tikz_pdf` to skip running `pdflatex` while you adjust styles.
# - View the PDF after generation: pass `view=True` (cross-platform; uses `os.startfile` on Windows, `open` on macOS and `xdg-open` on Linux).
```

4. To produce a PDF from the `.tex` file, run:

```
pdflatex expression_custom.tex
```

## Dependencies

- `dot2tex` (Python package/tool)
- Graphviz (`dot` executable)
- TeX distribution (`pdflatex` for PDF compilation)

Make sure these are on your PATH. If you're using conda, run the script with the environment's Python executable (example above).

## Notes

- Styling options available in `sympy_to_tikz_pdf`: `fill`, `font_cmd`, `shape`, `drop_shadow`, and `extra_preamble` for further customization.
- Debug messages are emitted via Python's `logging` (use `logging.DEBUG` to see them).
- When `view=True`, the exporter first tries to display PDFs inline via `IFrame`. On some notebook UIs (notably VS Code's webview) this can render as a blank/black area; in that case the exporter falls back to embedding the PDF as a base64 data-URI and, if that also fails, opens the PDF in the system viewer. You can force the data-URI fallback by passing `force_data_uri=True` to `sympy_to_tikz_pdf` (useful when embedding issues are reproducible).
- The exporter strips explicit node shape tokens emitted by `dot2tex` (for example `ellipse` or `circle`) from `node[...]` option lists; the user-provided `shape` parameter (applied via `\tikzset`) therefore takes precedence over dot2tex defaults.

- SVG output support: set `out_format='svg'` in `sympy_to_tikz_pdf` to obtain an SVG instead of a PDF. When `out_format='svg'` the exporter generates a PDF as an intermediate step and then attempts to convert it to SVG using one of the converters available on your PATH (tried in order): `pdf2svg`, `pdftocairo` (Poppler), and `inkscape`. Inline notebook display will render the produced SVG directly. Note: conversion requires one of these tools to be installed locally; CI tests mock converters for safety. Example usage:

```python
# Generate and view an SVG (requires an installed converter on PATH)
sympy_to_tikz_pdf(expr, filename='expr', out_format='svg', compile_pdf=True, view=True)
```

Tip: You can request a transparent background for SVG output by passing `transparent_background=True`. This asks TikZ to use a background rectangle with `fill=none`, and most SVG converters will preserve transparency (example: `sympy_to_tikz_pdf(expr, out_format='svg', transparent_background=True, view=True)`).

### Installing converters 🔧

Short, common install commands for the tools the exporter tries (ensure the installed executables are on your PATH):

- `pdf2svg`
  - Ubuntu/Debian: `sudo apt install pdf2svg`
  - macOS (Homebrew): `brew install pdf2svg` (if available via your taps)
  - Windows: `conda install -c conda-forge pdf2svg` or download a Windows binary and add it to your PATH

- `pdftocairo` (from Poppler)
  - Ubuntu/Debian: `sudo apt install poppler-utils`
  - macOS: `brew install poppler`
  - Windows: `conda install -c conda-forge poppler` or download Poppler binaries and add to PATH

- `inkscape` (CLI)
  - Ubuntu/Debian: `sudo apt install inkscape`
  - macOS: `brew install --cask inkscape`
  - Windows: download and install from https://inkscape.org or use `conda install -c conda-forge inkscape`

After installing, open a new terminal (or restart your shell/IDE) so the PATH changes take effect.

### Windows PATH troubleshooting ⚠️

- If you've installed a converter with an installer or manually added a binaries folder to your PATH, make sure you restart your terminal or IDE so the new PATH is picked up.
- From a fresh Command Prompt or PowerShell, run `where pdf2svg` or `where inkscape` to verify the executable is discoverable. If the command is not found, the converter's install directory is not on your PATH.
- If you installed via Conda, activate the environment first (`conda activate <env>`) before running Python and confirm the converter is available from that environment.
- On Windows 10/11 you can add a folder to the system PATH via Settings → System → About → Advanced system settings → Environment Variables, then sign out/sign in or restart your shell.

If problems persist, try running the converter directly from its installation folder to verify it works, or reinstall via Conda (`conda install -c conda-forge pdf2svg inkscape poppler`) so the binaries are available on PATH.

## Continuous Integration (CI) ✅

This repository includes a GitHub Actions workflow that runs the test suite with `pytest` across **Ubuntu**, **Windows**, and **macOS**. The workflow installs the project with development dependencies (`pip install .[dev]`) and runs `pytest -q` for fast, cross-platform feedback.

## Demo Notebook 📓

A minimal demo notebook demonstrating inline viewing is available at `test/view_demo.ipynb`. The notebook shows how to generate `.tex` files without requiring LaTeX (use `compile_pdf=False`) and includes an optional (commented) cell that compiles and views the PDF when `dot2tex`, `dot`, and `pdflatex` are available on your PATH.

Quick snippet (force data-URI inline rendering):

```python
# Force embedding the PDF as a base64 data-URI (useful in VS Code notebooks)
from test.generatedByAI import sympy_to_tikz_pdf
sympy_to_tikz_pdf(expr, filename='view_demo', compile_pdf=False, view=True, force_data_uri=True)
```

Deprecated or historical tests have been moved to `test/discarded/` to keep the test suite focused while preserving history for reference.

