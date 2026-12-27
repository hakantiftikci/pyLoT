# Gemini / Antigravity Assistance Summary

- **Date:** 2026-12-27
- **Repository:** `syncLOT` (George Boole's *An Investigation of the Laws of Thought*, 1854)
- **Baseline Commit:** `15cdbaa` (*"after a long-break commit"*)

## Purpose of Session

The user wanted to:
1. Understand where the project was left off (~11 months earlier) and why AST/TikZ rendering code had entered the repository.
2. Tidy up the repository layout without losing historical work.
3. Audit the existing Python code (`LOTGB.py`) and example notebooks against the copy of Boole's book in [references/LOT_GB_Gutenberg-15114-pdf.pdf](references/LOT_GB_Gutenberg-15114-pdf.pdf).
4. Settle design decisions, fix discovered bugs (including `IndefiniteBooleanSymbol` / `\upsilon`), add automated tests, and replace the heavy TikZ/Graphviz AST detour with a zero-dependency pure-Python inline SVG renderer.

---

## Key Findings

1. **Origin of the AST/TikZ detour:** Started on **2026-01-24** in `discover-structure-of-expressions.ipynb` to inspect SymPy's internal representation of `BooleanSymbol` instances (`x_0`, `x_1`, `y_0`) on the Mortals expression. On **2026-01-31**, earlier AI sessions expanded that experiment into a standalone SymPy → Graphviz → `dot2tex` → TikZ/PDF/SVG exporter, which also overwrote `README.md`. On **2026-02-01**, work returned to `LOTGB.py` and the book examples, hitting several bugs.
2. **Critical & high-severity bugs found and reproduced** (full log in [ASSESS.md](ASSESS.md)):
   - `BooleanSymbol.__new__`: SymPy cache collision mutated `s.negated` in place when two symbols shared the same `instance` index (`x_pos * x_neg` gave `(~x)` instead of `0`).
   - `BooleanSymbol.__mul__`: crashed on Python `int` (`AttributeError: 'int' object has no attribute 'is_Mul'`), `sympy.Mul` (`TypeError: Mul.flatten() missing 1 required positional argument: 'seq'`), and non-`BooleanSymbol` factors in `Mul`.
   - `BooleanSymbol.__pow__`: collapsed `x**0` and `x**-1` to `x` instead of only positive integer powers.
   - `BooleanExpansion`: Feb 1 regression left `recreateSymbol=False` un-negated (`.clone()` instead of complement), causing `Wealth` and `Mortal` expansions to collapse constituents. Also did not apply Boole's Ch. VI §11 rule ($a(1-a) \neq 0 \Rightarrow t = 0$) to finite invalid coefficients (`2`, `-1/3`, etc.).
   - Sequential `BooleanSubs`: substituting `x=0` before `y=0` in `x/y` simplified `0/y -> 0` prematurely instead of `0/0 = nan`.
   - `IndefiniteBooleanSymbol` (`\upsilon`): all instances shared `_basename = r'\upsilon'`, causing independent indefinite classes to collide (`v1 * v2 == v1`, `v1 * ~v2 == 0`, `BooleanSubs` replaced both), and `copy()`/`clone()`/`complement()` downgraded them to plain `BooleanSymbol` with `indefinite=False`.
   - `UnifySymbols`: overwrote each occurrence's `negated` flag and failed on `str`.
   - `productSimplification`: ran `combsimp` before `expand`, requiring two passes.
   - `BooleanExpansionToHTMLTable`: missing/extra `<tr>` tags.
   - `examples/Example_Satisfiability.ipynb`: unpacked 3 values from a 4-tuple return.
   - No `pytest` unit tests existed for `LOTGB.py` (CI only ran TikZ rendering tests).

---

## Summary of Changes Made

### 1. Documentation Created / Updated
- [THEORY-TO-CODE.md](THEORY-TO-CODE.md) — code boxes from the original `LOTGB.py` mapped to Boole's chapters, sections, and book/PDF page numbers.
- [PLAN.md](PLAN.md) — reconstructed timeline, tidy-up proposal, phased roadmap, and settled design questions.
- [ASSESS.md](ASSESS.md) — structured bug & issue log with file name, discovery date (`2026-12-27`), severity, and explanation.
- [TASK.md](TASK.md) — execution checklist tracking each completed item.
- [README.md](README.md) — rewritten for `syncLOT` with installation, quick examples, and test instructions.
- `GEMINI-ANTIGRAVITY-ASSISTANCE.md` — this summary document.

### 2. Repository Reorganization
- Moved old AST/TikZ rendering code & artifacts to `discarded/AST-rendering/`.
- Moved earlier AI session files (`gemini-help/`, `.agent/`, `AI/`) to `discarded/intermediate-AI-assistance/`.
- Moved active notebooks to `examples/` and legacy 2018–2020 notebooks (`move_LOT_*.ipynb`) to `archive/legacy_notebooks/`.
- Expanded [.gitignore](.gitignore) and untracked 23 previously committed cache/checkpoint files (`.ipynb_checkpoints/`, `__pycache__/`, `lotgb.egg-info/`, `test/.ipynb_checkpoints/`) via `git rm --cached` so VS Code commits cleanly. All prior files remain recoverable from commit `15cdbaa`.
- Removed stale `setup.py`; consolidated packaging into [pyproject.toml](pyproject.toml) and updated [pytest.ini](pytest.ini) and [.github/workflows/ci.yml](.github/workflows/ci.yml).

### 3. Refactored Core Package (`src/lotgb/`) + Compatibility Shim ([LOTGB.py](LOTGB.py))
- `src/lotgb/symbols.py` — polarity-encoded SymPy symbol names (`{base}_{pos|neg}_{idx}`), fixed `__mul__`/`__pow__`, `reset()`, `_show_index`, `boolean_subs_many`, fixed `AllSymbols`/`UnifySymbols`/`recreateSymbols`, and independent `IndefiniteBooleanSymbol` with preserved subclass & `indefinite_kind`.
- `src/lotgb/simplification.py` — single-pass `productSimplification` and `Pow`-aware `simplifyProduct`.
- `src/lotgb/expansion.py` — pure `expand_boolean` (Ch. V Prop. II, using simultaneous `xreplace` to preserve `0/0 = nan`) and fixed backward-compatible `BooleanExpansion` 4-tuple wrapper.
- `src/lotgb/interpretation.py` — Form I (`interpret_eq_zero`), Form II (`interpret_eq_one`), Form III (`interpret_solution`), direct Boole `solve_for` ($w = E'/(E' - E)$, keeping fractions uncancelled), and legacy `solveExpressionForSymbol*` wrappers.
- `src/lotgb/elimination.py` — `eliminate` (Ch. VII Prop. I: $f(1)f(0) = 0$).
- `src/lotgb/reduction.py` — `reduce_system` (`'squares'` and `'constants'`, Ch. VIII Props. I & III).
- `src/lotgb/abbreviation.py` — `abbreviate_sum` (Ch. IX Prop. I), `abbreviate_elim_product` (Ch. IX Prop. II), and `deduce_compound_class` (Ch. IX §8–9).
- `src/lotgb/ast_svg.py` — pure-Python, zero-dependency inline SVG AST tree renderer (`expression_to_svg`, implements `_repr_svg_()` for Jupyter/VS Code).
- `src/lotgb/html_utils.py` — fixed balanced HTML rows in `BooleanExpansionToHTMLTable`.
- `LOTGB.py` — thin root shim re-exporting `src/lotgb` for legacy `import LOTGB as LoT` notebooks.

### 4. Tests & Notebook Verification
- Added automated test suite under `tests/`:
  - `tests/test_boolean_symbol.py`
  - `tests/test_indefinite_symbol.py`
  - `tests/test_expansion_interpretation.py`
  - `tests/test_ch7_ch8_ch9.py`
- Updated 4-tuple unpacking in [examples/Example_Satisfiability.ipynb](examples/Example_Satisfiability.ipynb).
- Smoke-tested the workflows for **Mortals** (Ch. VI §10), **Clean Beasts** (Ch. VI §6–8), **Addition Operator disjointness** (Ch. II §11, VI §11), **Senior's Wealth Definition** (Ch. VII §12 & Ch. IX §7 Ex. 2), and **Satisfiability**.

---

## Verification

- **Pytest:** `26 passed in 0.70s` via Anaconda Python (`C:/PF/anaconda3/python.exe -m pytest -q` with `PYTHONPATH=src`).
  - *Environment note:* Anaconda's `gmpy2` prints a non-fatal Windows DLL warning (`0xc0000139`) during SymPy import before falling back cleanly; tests pass unaffected.
- **Compatibility shim:** Verified `import LOTGB as LoT` imports cleanly (`version 0.2.0`) and `solve_for(y*(1-x), x)` produces `y_pos_1/y_pos_2`.

---

## Remaining User Follow-Ups

- Close whichever viewer/terminal holds a lock on `garbage/expression.pdf` and the empty `test/` folder, then remove both leftover directories.
- Run `pip install -e ".[dev]"` in your Anaconda environment so `import lotgb` works from any notebook directory without setting `PYTHONPATH=src`.
- Review `git status` and commit.
