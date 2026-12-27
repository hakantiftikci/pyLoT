# ASSESS.md — Discovered Bugs, Failure Points & Theoretical Gaps

This log records every bug, regression, failure point, and repository issue discovered during the audit of `syncLOT`.

---

## Core Library Bugs (`LOTGB.py`)

| ID | File | Date Discovered | Severity | Summary & Explanation |
|---|---|---|---|---|
| **B-01** | `LOTGB.py` (`BooleanSymbol.__new__`) | 2026-12-27 | **Critical** | **SymPy symbol cache collision silently flips `negated` in place.** SymPy caches `Symbol` objects by `(cls, name)`. When two `BooleanSymbol` instances share `instanceName` (e.g. `BooleanSymbol('x', negate=False, instance=0)` and `BooleanSymbol('x', negate=True, instance=0)` both use `'x_0'`), SymPy returns the exact same Python object and `__new__` mutates `s.negated = True` on it. Reproduced: `x_pos * x_neg` gave `(~x)` instead of `0`, and `x_pos + x_neg` gave `2*x_0` instead of `1`. |
| **B-02** | `LOTGB.py` (`BooleanSymbol.__mul__`) | 2026-12-27 | **High** | **Crash on Python `int`/numeric operands (`AttributeError`).** Line `if other.is_Mul:` crashes with `AttributeError: 'int' object has no attribute 'is_Mul'` whenever `other` is a plain Python `int`/`float` (e.g. `x * 2` or `expr * 1` inside `recreateSymbols`). Directly crashed `test/Example_FromTheBook_AboutAdditionOperator.ipynb` cell `[12]`. |
| **B-03** | `LOTGB.py` (`BooleanSymbol.__mul__`) | 2026-12-27 | **High** | **Crash on `sympy.Mul` operands (`TypeError`).** Line `other = other.flatten()` raises `TypeError: Mul.flatten() missing 1 required positional argument: 'seq'` in modern SymPy (e.g. `x * (-y)`). `Mul.args` is already flattened. |
| **B-04** | `LOTGB.py` (`BooleanSymbol.__mul__`) | 2026-12-27 | **High** | **Crash on `Mul` containing non-`BooleanSymbol` args (`AttributeError`).** Loop accesses `arg._basename` without checking `isinstance(arg, BooleanSymbol)`. Multiplying by a `Mul` containing an `Integer` (e.g. `-1`) or ordinary `sympy.Symbol` fails. |
| **B-05** | `LOTGB.py` (`BooleanSymbol.__pow__`) | 2026-12-27 | **High** | **Wrong result for non-positive exponents.** Unconditionally returns `self`, so `x**0` returns `x` (should be `1`) and `x**-1` returns `x` (should be `1/x`). Violates Ch. VI fractional algebra ($x/y = x \cdot y^{-1}$). |
| **B-06** | `LOTGB.py` (`BooleanSymbol.__new__`) | 2026-12-27 | **Low** | **`UnboundLocalError` for unsupported input types.** If `symbol` is not `str`, `BooleanSymbol`, or `sympy.Symbol`, `basename` is never assigned. |
| **B-07** | `LOTGB.py` (`BooleanSymbol._symbols`) | 2026-12-27 | **Low** | **Global slot registry never resets.** Suffix indices grow indefinitely across notebook runs and tests (`p_40`, `w_17`, ...), making outputs non-deterministic without a `reset()` method. |
| **B-08** | `LOTGB.py` (`BooleanExpansion`) | 2026-12-27 | **Critical** | **Regression in `recreateSymbol=False` branch (introduced Feb 1, 2026).** When `code[i] == 0` and `recreateSymbol=False`, the code calls `negation = syms[i].clone()` instead of negating the symbol. All constituents collapse to the same positive product. Reproduced in `test/Example_FromTheBook_Wealth.ipynb` cells `[43]` (`-r*s*w/3`) and `[46]` (`24*r*s*w*y`), and in Python on the Mortals example (`x_3*\upsilon_0 + x_3`). |
| **B-09** | `LOTGB.py` (`BooleanExpansion`) | 2026-12-27 | **High** | **Missing Boole Ch. VI §11 constraint rule $a(1 - a) \neq 0 \Rightarrow t = 0$.** Only `expr_.is_infinite` is appended to `byproducts`. Finite invalid coefficients such as `2` (in `x + y`, giving disjointness $xy = 0$) or `-1/3` (in `Wealth.ipynb` cell `[43]`) remain in `expansion` instead of becoming independent constraint equations. Also mixes Form I ($V=0$) and Form III ($w=V$). |
| **B-10** | `LOTGB.py` (`recreateSymbols`) | 2026-12-27 | **High** | **Three defects:** (1) `expr_ = expr * 1` crashes via B-02; (2) `AllSymbols(expr)` is a one-shot `filter` iterator, not deduplicated by basename; (3) `print(...)` runs unconditionally, ignoring `verbose=False`. |
| **B-11** | `LOTGB.py` (`AllSymbols`) | 2026-12-27 | **Low** | **Returns a one-shot `filter` iterator** instead of a reusable collection (`list`/`set`), causing surprising `<filter object at ...>` output and single-use exhaustion. |
| **B-12** | `LOTGB.py` (`UnifySymbols`) | 2026-12-27 | **High** | **Silently flips negation flag & fails on `str`.** Replaces every match with `sym.clone()`, overwriting each occurrence's `s.negated` with `sym.negated`. If `sym` is a `str`, `sym.clone()` raises `AttributeError`. When `syms=None`, `expr.free_symbols` may contain multiple instances of the same basename, causing redundant loops with an arbitrary winner. |
| **B-13** | `LOTGB.py` (`simplifyProduct`, `productSimplification`) | 2026-12-27 | **Medium** | **Wrong ordering requires calling `productSimplification` twice.** Calls `sympy.expand(sympy.combsimp(e))`: pass 1 runs `combsimp` before `expand` creates `Pow(BooleanSymbol, 2)`, leaving squared terms unreduced until pass 2 (seen in `Wealth.ipynb` cells `[15]`–`[17]`). Also ignores `Pow(BooleanSymbol, n)` inside `Mul`, so `x**2 * (~x)` is not simplified to `0`. |
| **B-14** | `LOTGB.py` (`BooleanExpansionToHTMLTable`) | 2026-12-27 | **Low** | **Malformed HTML rows.** `sall` is missing its opening `<tr>` tag, and `snonzero` / `szero` append an extra empty `<tr>` after every row. |
| **B-15** | `LOTGB.py` (`solveExpressionForSymbol*`) | 2026-12-27 | **Medium** | **Inherits `UnifySymbols` bugs and relies on `sympy.solve`.** If target symbol appears negated, B-12 flips its sign. Also duplicates code between `solveExpressionForSymbol` and `solveExpressionForSymbol_`, and does not directly apply Boole's Ch. VI §9 formula $w = E' / (E' - E)$. |

---

## Indefinite Symbol Bugs (`IndefiniteBooleanSymbol`)

| ID | File | Date Discovered | Severity | Summary & Explanation |
|---|---|---|---|---|
| **I-01** | `LOTGB.py` (`IndefiniteBooleanSymbol`) | 2026-12-27 | **Critical** | **All indefinite symbols share one `_basename = r'\upsilon'`.** Independent "some" symbols `v1`, `v2` collide as the same logical class: `v1 * v2` collapses to `v1`, `v1 * (~v2)` collapses to `0`, and `BooleanSubs(v1*x + v2*(~x), v1, 1)` replaces **both** `v1` and `v2`. |
| **I-02** | `LOTGB.py` (`BooleanSymbol.copy/clone/complement`) | 2026-12-27 | **High** | **Subclass & `indefinite` flag lost on copy/clone/complement.** Calling `v1.copy()`, `v1.clone()`, or `v1.complement()` returns a plain `BooleanSymbol` with `indefinite == False` instead of an `IndefiniteBooleanSymbol`. |
| **I-03** | `LOTGB.py` (`IndefiniteBooleanSymbol.__new__`) | 2026-12-27 | **Medium** | **Ignores `**extraargs` (such as `instance=...`).** Prevents cloning an `IndefiniteBooleanSymbol` with a specific index. |
| **I-04** | `LOTGB.py` (`IndefiniteBooleanSymbol`) | 2026-12-27 | **Low** | **Display hides distinct indefinite classes.** Both `v1` and `v2` render identically as `\upsilon`, and no distinction is tracked between indeterminate output $0/0$ (*some, none, or all*) and particular-proposition quantifier *some* (Ch. IV §13 / Ch. XV). |

---

## Notebook, Packaging & Repository Issues

| ID | File | Date Discovered | Severity | Summary & Explanation |
|---|---|---|---|---|
| **N-01** | `test/Example_FromTheBook_AboutAdditionOperator.ipynb` | 2026-12-27 | **High** | Cell `[12]` crashes with `AttributeError: 'int' object has no attribute 'is_Mul'` (caused by **B-02** / **B-10**). |
| **N-02** | `test/Example_FromTheBook_Wealth.ipynb` | 2026-12-27 | **High** | Cells `[43]` and `[46]` produce corrupted expansions (`-r*s*w/3`, `24*r*s*w*y`) due to **B-08**; cell `[43]` also leaves `-1/3` unrouted due to **B-09**; cells `[15]`–`[17]` need two calls to `productSimplification` due to **B-13**. |
| **N-03** | `test/Example_FromTheBook_Mortal.ipynb` | 2026-12-27 | **Medium** | Saved outputs look correct only because they were run before the Feb 1, 2026 regression (**B-08**). Re-running cell `[26]` with current `LOTGB.py` yields `x_3*\upsilon_0 + x_3` instead of `x + \bar{x}*\upsilon`. |
| **N-04** | `test/Example_Satisfiability.ipynb` | 2026-12-27 | **Medium** | Cell `[15]` unpacks 3 values from `BooleanExpansion`, which now returns 4 values (`ValueError: too many values to unpack`). |
| **R-01** | `README.md` | 2026-12-27 | **Medium** | Completely overwritten during Jan 31, 2026 rendering detour; describes `test.generatedByAI` (already deleted) instead of `syncLOT`. |
| **R-02** | `setup.py` / `pyproject.toml` | 2026-12-27 | **Medium** | Duplicate packaging files out of sync (`setup.py` includes vendored `showast`; neither includes `exprTreeRendering`). |
| **R-03** | `.github/workflows/ci.yml` / `test/testRendering/` | 2026-12-27 | **High** | **Zero automated tests for `LOTGB.py`.** CI only tests the TikZ/PDF/SVG rendering detour. |
| **R-04** | `test/run_custom_debug.py`, `test/discarded/` | 2026-12-27 | **Low** | Stale scripts/tests referencing deleted `generatedByAI.py`. |
| **R-05** | `.ipynb_checkpoints/`, `__pycache__/`, `lotgb.egg-info/`, `garbage/`, `.gitignore` | 2026-12-27 | **Medium** | Generated build/cache artifacts committed to Git, including a duplicate 1.36 MB copy of `LOT_GB_Gutenberg-15114-pdf.pdf` inside `.ipynb_checkpoints/`. |
