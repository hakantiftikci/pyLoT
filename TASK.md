# TASK.md — syncLOT Execution Checklist

> Date started: 2026-12-27  
> Based on settled decisions in [PLAN.md](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/PLAN.md) and findings in [THEORY-TO-CODE.md](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/THEORY-TO-CODE.md) and [ASSESS.md](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/ASSESS.md).

## Phase 1 — Documentation & Repository Tidy-Up
- [x] Create `TASK.md`
- [x] Create `ASSESS.md` with all discovered bugs/failure points
- [x] Update `.gitignore` for Python, Jupyter, pytest, packaging, and LaTeX/Graphviz outputs
- [x] Move AST/TikZ rendering clutter into `discarded/AST-rendering/` *(note: `garbage/expression.pdf` was locked by an open viewer so the file was left in place until closed; empty `test/` folder also had an external handle)*
- [x] Move old AI meta files (`gemini-help/`, `.agent/`, `AI/`) into `discarded/intermediate-AI-assistance/`
- [x] Remove tracked cache/checkpoint artifacts (`.ipynb_checkpoints/`, `__pycache__/`, `lotgb.egg-info/`, `.aux`, `.log`, etc.)
- [x] Move active Boole notebooks from `test/` into `examples/`
- [x] Move legacy 2018–2020 `move_LOT_*.ipynb` notebooks into `archive/legacy_notebooks/`

## Phase 2 — Core Package (`src/lotgb/`) & Bug Fixes
- [x] Create `src/lotgb/` package structure (`__init__.py`, `symbols.py`, `simplification.py`, `expansion.py`, `interpretation.py`, `elimination.py`, `reduction.py`, `abbreviation.py`, `ast_svg.py`, `html_utils.py`)
- [x] Keep thin root compatibility shim `LOTGB.py` re-exporting public API for older notebooks
- [x] Fix `BooleanSymbol.__new__`: encode sign in SymPy internal name (`_pos_`/`_neg_`) to stop cache collision & in-place `negated` mutation; raise `TypeError` on invalid symbol input
- [x] Fix `BooleanSymbol.__mul__`: `sympy.sympify(other)`, remove `other.flatten()`, guard `isinstance(arg, BooleanSymbol)`
- [x] Fix `BooleanSymbol.__pow__`: only collapse positive integer powers ($n \ge 1$) to `self`
- [x] Add `BooleanSymbol.reset()` and `_show_index` display toggle
- [x] Fix `IndefiniteBooleanSymbol`:
  - [x] Unique independent class identity per call (with optional `label=`)
  - [x] Preserve subclass & `extraargs` in `copy()`, `clone()`, `complement()`
  - [x] Track `indefinite_kind` (`'indeterminate'` vs `'particular'`)
  - [x] Clean LaTeX rendering (`\upsilon_{1}`, `\upsilon_{2}`, ...)
- [x] Fix `AllSymbols` (return list instead of one-shot `filter` iterator)
- [x] Fix `UnifySymbols` (preserve each occurrence's `negated` flag, support `str`, deduplicate basenames when `syms=None`)
- [x] Fix `recreateSymbols` (no `expr * 1` crash, deduplicated basenames, respect `verbose`)
- [x] Fix `productSimplification` / `simplifyProduct` (expand first, then collapse `Pow(BooleanSymbol, Integer >= 1)` in a single pass; handle `Pow` inside `Mul`)
- [x] Fix `BooleanExpansion` (restore negation when `recreateSymbol=False`, keep backward-compatible 4-tuple return)
- [x] Fix `expand_boolean` simultaneous substitution via `xreplace` (prevents `0 / y -> 0` before `y = 0` gives `0/0 = nan`)
- [x] Fix `BooleanExpansionToHTMLTable` (fix missing/extra `<tr>` tags)

## Phase 3 — Ch. V–IX Core Boole Algebra Tools
- [x] `expand_boolean(expr, syms)` returning structured `ExpansionResult` (Ch. V Prop. II)
- [x] `interpret_eq_zero(expr, syms)` — Form I denials (Ch. VI Prop. II)
- [x] `interpret_eq_one(expr, syms)` — Form II disjunctive affirmations (Ch. VI Prop. II §7)
- [x] `interpret_solution(expr, syms)` — Form III with full $a(1-a) \neq 0$ constraint routing (Ch. VI Prop. III & Theorem §11)
- [x] `solve_for(expr, sym, rhs=0)` — direct Boole formula $w = E' / (E' - E)$ (Ch. VI §9 eq. 2), keeping numerator & denominator uncancelled (and cancelling shared constant `-1`)
- [x] `eliminate(expr, syms)` — $f(1)f(0) = 0$ recursive elimination (Ch. VII Prop. I)
- [x] `reduce_system(equations, method='squares')` — $\sum V_i^2 = 0$ and $V_1 + \sum c_i V_i = 0$ (Ch. VIII Props. I & III)
- [x] Ch. IX abbreviation tools: `abbreviate_sum` (Prop. I), `abbreviate_elim_product` (Prop. II), `deduce_compound_class` (§8–9)

## Phase 4 — Pure-Python Inline SVG AST Renderer
- [x] Implement `src/lotgb/ast_svg.py` (zero external dependencies — pure Python SVG tree layout for SymPy / `BooleanSymbol` expressions, displaying pretty labels + internal SymPy names, with Jupyter `_repr_svg_()` support)

## Phase 5 — Tests, Packaging, CI & Notebook Verification
- [x] Write comprehensive `tests/` suite (`test_boolean_symbol.py`, `test_indefinite_symbol.py`, `test_expansion_interpretation.py`, `test_ch7_ch8_ch9.py`)
- [x] Update `pyproject.toml` (single modern packaging config for `src/lotgb/`), `pytest.ini`, and remove stale `setup.py`
- [x] Update `.github/workflows/ci.yml` to run `pytest` on `tests/`
- [x] Rewrite `README.md` accurately for `syncLOT`
- [x] Fix `examples/Example_Satisfiability.ipynb` 4-tuple unpacking and smoke-test all example flows (Mortals, Clean Beasts, Addition Operator, Wealth Ch. VII & Ch. IX, SAT)
- [x] Run full `pytest` suite — 26/26 passed!
- [ ] User follow-up: close locked viewer/handle on `garbage/expression.pdf` and empty `test/` folder, delete them, and commit changes (plus `pip install -e ".[dev]"` in your Anaconda environment).
