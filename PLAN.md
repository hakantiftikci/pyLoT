# syncLOT — Diagnosis, Tidy-Up & Continuation Plan

This document summarizes:
1. **Where you left off** (and why AST / TikZ rendering entered the repo ~11 months ago).
2. **A proposed folder tidy-up** (no existing files have been moved or deleted yet).
3. **A phased plan** to fix the bugs found in [THEORY-TO-CODE.md](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/THEORY-TO-CODE.md) and continue implementing Boole's *Laws of Thought*.
4. **Open questions** to confirm with you before making changes.

---

## 1. Where You Left Off (Project Timeline & AST Rendering Mystery)

### Timeline reconstructed from Git history, file timestamps, and notebook outputs

| Date | What happened |
|---|---|
| **Feb 2018** | Initial `LOTGB.py`, `move_LOT_GeorgeBoole.ipynb`, and Gutenberg PDF copy of *Laws of Thought* added. |
| **Nov–Dec 2019** | Ported to Python 3; extracted `LOTGB.py`; created `ProductSimplification_Development.ipynb`, `Mortal`, `Wealth`, `AboutAdditionOperator`, `Satisfiability`, and `Template` notebooks. |
| **Dec 2020** | Saved `CHECK2DECIDE` variant (`LOTGB_CHECK2DECIDE-checkpoint.py`, `move_LOT_GeorgeBoole-UseLib_CHECK2DECIDE-checkpoint.ipynb`). |
| **Dec 2025 – Jan 18, 2026** | Restarted the project; used `AI/compare_notebooks.py` & `AI/render_notebook_diff.py` to compare old notebooks; created `references/`, `pyproject.toml`, `setup.py`. |
| **Jan 24, 2026** | Initial Git commit (`d1c9719`). Same evening (`b517a77`), created `test/discover-structure-of-expressions.ipynb` to inspect SymPy's internal expression tree for the Mortals expression `x*y - x`. |
| **Jan 31, 2026** *(~11 months ago)* | **The AST / TikZ detour.** From `discover-structure-of-expressions.ipynb`, AI-assisted sessions spun off into building a full **SymPy → Graphviz → dot2tex → TikZ → PDF/SVG exporter** (`exprTreeRendering/`, `showast/`, `test/testRendering/`, `.github/workflows/ci.yml`, `garbage/`, `gemini-help/`). `README.md` was overwritten to document only the TikZ exporter. |
| **Feb 1, 2026** *(the next day!)* | **You actually returned to *Laws of Thought*!** You edited `LOTGB.py` (added `copy()`, `clone()`, `IndefiniteBooleanSymbol`, `NullBooleanSymbol`, `recreateSymbols()`, `byproducts`, and `(~x)` formatting) and ran `Example_FromTheBook_Mortal.ipynb`, `Example_FromTheBook_Wealth.ipynb`, and `Example_FromTheBook_AboutAdditionOperator.ipynb`. |
| **Dec 27, 2026** | Committed all pending Jan 31 – Feb 1 work as `15cdbaa` (*"after a long-break commit"*). |

### Answer: Why did you resort to AST rendering?

Your hunch was right — it started **for debugging / understanding SymPy's internal structure of Boole expressions**, not as a random unrelated project:

1. In `test/discover-structure-of-expressions.ipynb`, you took the Mortals expression `expr = Boolean('x')*Boolean('y') - Boolean('x')` to verify how SymPy stores distinct `BooleanSymbol` instances (`x_0`, `x_1`, `y_0`) inside `Add` / `Mul` nodes.
2. You started with `sympy.srepr(expr)`, `sympy.printing.dot.dotprint(expr)`, and `graphviz.Source(dotout)`, and also tried `showast`.
3. Then the experiment called an AI helper (`generatedByAI.sympy_to_tikz_pdf`), which snowballed across two AI sessions (documented in `gemini-help/33fd4ff0...` and `gemini-help/39f0b7c6...`) into a standalone TikZ/PDF/SVG rendering package, unit tests, CI workflow, and a rewritten `README.md`.

### Exact stage where you stopped on the LoT implementation

You were **right at the boundary between Ch. VI (Interpretation), Ch. VII (Elimination), and Ch. IX §7 (Wealth Example 2)**, with three bugs blocking the Feb 1 notebooks:

1. **`Example_FromTheBook_AboutAdditionOperator.ipynb` cell `[12]`** crashed with `AttributeError: 'int' object has no attribute 'is_Mul'` when calling `BooleanExpansion(x + y, [x, y], recreateSymbol=True)`.
2. **`Example_FromTheBook_Wealth.ipynb` cells `[43]` and `[46]`** produced broken expansions (`-r*s*w/3` and `24*r*s*w*y`) because the Feb 1 edit accidentally changed `recreateSymbol=False` to call `.clone()` instead of `.complement()`.
3. **`Example_FromTheBook_Wealth.ipynb` cell `[43]`** also returned fractional invalid coefficients (`-1/3`) that `BooleanExpansion` did not route into `byproducts` (missing Boole's Ch. VI §11 rule: any coefficient with $a(1 - a) \neq 0$ forces its constituent to $0$).

Meanwhile, **`README.md`**, **`setup.py`**, and **CI (`pytest`)** currently reflect only the TikZ rendering detour — there are **zero** pytest unit tests for `LOTGB.py` itself.

---

## 2. Proposed Folder Tidy-Up Plan

> Nothing below has been moved or deleted yet. We will apply this only after you confirm.

### Current issues in the repo layout
- **Committed generated/cache noise:** `.ipynb_checkpoints/` (including a duplicate 1.36 MB copy of the PDF!), `__pycache__/`, `lotgb.egg-info/`, `garbage/`, `.aux`/`.log`/`.pdf`/`.svg`/`.dot`/`.tex` build outputs.
- **Misplaced / legacy files:** `test/` mixes active LoT example notebooks, legacy 2018–2020 `move_LOT_*.ipynb` notebooks, AST experiments, and TikZ rendering tests.
- **Stale docs & packaging:** `README.md` describes `test.generatedByAI` (which no longer exists); `test/run_custom_debug.py` is stale; `setup.py` includes `showast` instead of keeping packaging focused on `lotgb`.
- **Two AI meta directories:** `AI/` (notebook diff tools from Jan 18) and `gemini-help/` + `.agent/workflows/mirror-artifacts.md` (old session logs).

### Proposed target structure

```text
syncLOT/
├── LOTGB.py                          # Core Boole library (later optionally src/lotgb/ package)
├── pyproject.toml                    # Single packaging config (update/remove setup.py if redundant)
├── pytest.ini
├── LICENSE
├── README.md                         # Rewritten for syncLOT (Laws of Thought)
├── THEORY-TO-CODE.md                 # Theory ↔ code evaluation (this session)
├── PLAN.md                           # This plan
├── references/
│   └── LOT_GB_Gutenberg-15114-pdf.pdf
├── examples/                         # Active Boole example notebooks (moved from test/)
│   ├── Example_FromTheBook_Mortal.ipynb
│   ├── Example_FromTheBook_Wealth.ipynb
│   ├── Example_FromTheBook_AboutAdditionOperator.ipynb
│   ├── Example_Satisfiability.ipynb
│   └── Example_FromTheBook_Template.ipynb
├── tests/                            # REAL pytest unit tests for LOTGB.py (new!)
│   ├── test_boolean_symbol.py
│   ├── test_expansion.py
│   ├── test_simplification.py
│   └── test_book_examples.py         # Mortal, Wealth, Addition, Clean Beasts, etc.
├── development/                      # Active algorithm scratch notebooks
│   ├── ProductSimplification_Development.ipynb
│   ├── generators_experiment.ipynb
│   └── HTML_tables.ipynb
├── archive/                          # Historical notebooks & old scripts (kept, out of root/tests)
│   ├── legacy_notebooks/
│   │   ├── move_LOT_GeorgeBoole.ipynb
│   │   ├── move_LOT_GeorgeBoole-UseLib.ipynb
│   │   ├── move_LOT_GeorgeBoole-UseLib_CHECK2DECIDE.ipynb
│   │   └── move_LOT_GeorgeBoole-UseLib_older.ipynb
│   └── notebook_diff_tools/          # Old AI/compare_notebooks.py etc. (or delete)
└── extras/                           # OPTIONAL — only if you want to KEEP AST/TikZ rendering
    ├── exprTreeRendering/
    ├── showast/
    ├── discover-structure-of-expressions.ipynb
    └── testRendering/                # Excluded from default pytest, or run explicitly
```

### Items proposed to remove from Git tracking & add to `.gitignore`
- `__pycache__/`, `*.pyc`, `*.pyo`
- `.ipynb_checkpoints/` (also frees the duplicate 1.36 MB PDF)
- `.pytest_cache/`
- `*.egg-info/` (`lotgb.egg-info/`)
- `garbage/` (temporary `.dot`, `.tex`, `.pdf`, `.aux`, `.log` scratch outputs)
- Generated `.aux`, `.log`, `.pdf`, `.svg`, `.dot`, `.tex` files inside `test/testRendering/`
- `test/discarded/` and `test/run_custom_debug.py` (obsolete references to `generatedByAI`)

*(Note: removing tracked files with `git rm` keeps them recoverable in Git history commit `15cdbaa`, so nothing is permanently lost.)*

---

## 3. Phased Execution Plan

### Phase 1 — Tidy up repository & docs (after your approval)
1. Expand `.gitignore` for Python, Jupyter, pytest, packaging, and LaTeX/Graphviz build artifacts.
2. Untrack/remove cache & generated files (`.ipynb_checkpoints/`, `__pycache__/`, `lotgb.egg-info/`, `garbage/`, stale `test/discarded/`).
3. Move notebooks into `examples/` and `archive/legacy_notebooks/`.
4. Isolate or remove the AST/TikZ rendering modules (`exprTreeRendering/`, `showast/`, `test/testRendering/`, `gemini-help/`, `AI/`) according to your decision in Section 4.
5. Rewrite `README.md` so it accurately describes **syncLOT** (George Boole's *Laws of Thought*) with quick usage examples, and update `.github/workflows/ci.yml` & `pyproject.toml` so CI tests `LOTGB.py`.

### Phase 2 — Fix bugs in `LOTGB.py` & add pytest suite
Fix every confirmed bug documented in [THEORY-TO-CODE.md](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/THEORY-TO-CODE.md):
1. `BooleanSymbol.__mul__`: handle Python ints/numbers (`sympy.sympify`), remove broken `other.flatten()`, guard `isinstance(arg, BooleanSymbol)`.
2. `BooleanSymbol.__pow__`: only collapse positive integer powers ($n \ge 1$) to `self`; return `1` for $n=0$ and `sympy.Pow(self, pow)` for negative/other powers.
3. `BooleanExpansion`:
   - Fix the `recreateSymbol=False` regression (`syms[i].complement()` or negated clone instead of `.clone()`).
   - Separate pure expansion (Ch. V Prop. II) from interpretation (Ch. VI Forms I, II, III), or add an explicit mode so `a(1-a) != 0` (like `2`, `-1`, `-1/3`) is routed to `byproducts` in Form III (`w = V`), and all `a != 0` are extracted in Form I (`V = 0`).
   - Stop unconditional `print(...)` inside `recreateSymbols`.
   - Fix `recreateSymbols` (`expr * 1` crash and non-deduplicated iterator).
4. `UnifySymbols`:
   - Preserve each occurrence's `negated` flag instead of overwriting it with `sym.negated`.
   - Handle `str` input properly and deduplicate basenames when `syms=None`.
5. `productSimplification` / `simplifyProduct`:
   - Run `expand()` *before* collapsing `Pow(BooleanSymbol, Integer >= 1)` so a **single call** always suffices.
   - Handle `Pow(BooleanSymbol, n)` inside `Mul` terms (so `x**2 * (~x) = 0`).
6. `BooleanExpansionToHTMLTable`: fix missing/extra `<tr>` tags.
7. Write `tests/` covering all the above + regression tests from the book's worked examples:
   - Mortals (Ch. VI §10: $y(1-x)=0 \implies x = y + \upsilon\bar{y}$)
   - Clean Beasts (Ch. VI §6 & §8: Form I, Form II, Form III)
   - Addition Operator disjointness (Ch. II §11 & VI §11: $x + y \implies xy = 0$)
   - Senior's Wealth Definition (Ch. VII §12 & Ch. IX §7 Ex. 2)
   - Satisfiability example

### Phase 3 — Re-run & verify all example notebooks
- Update `Example_FromTheBook_Mortal.ipynb`, `Example_FromTheBook_Wealth.ipynb`, `Example_FromTheBook_AboutAdditionOperator.ipynb`, and `Example_Satisfiability.ipynb` so every cell runs top-to-bottom cleanly and matches the book's equations.

### Phase 4 — Complete core *Laws of Thought* methods (Ch. VI–IX)
Implement clean, tested functions matching the book:
1. `solve_for(expr, sym)` using Boole's direct formula $w = \frac{E'}{E' - E}$ (Ch. VI §9, eq. 2).
2. `interpret_eq_zero`, `interpret_eq_one`, `interpret_solution` (Ch. VI §5–12).
3. `eliminate(expr, syms)` using $f(1)f(0) = 0$ (Ch. VII Prop. I).
4. `reduce_system(equations, method='squares')` using $\sum V_i^2 = 0$ or $V_1 + \sum c_i V_i = 0$ (Ch. VIII Props. I & III).
5. Ch. IX abbreviation helpers (Props. I–III and §8–9 compound class deduction).

### Phase 5 — Choose next book chapter
Once Ch. II–IX are solid and tested, pick the next target:
- **Option A:** More Ch. IX worked examples (Aristotle's Nicomachean Ethics §6, Annelida §11, Ex. 5).
- **Option B:** Ch. XI–XII *Secondary Propositions* (truth-duration algebra, hypotheticals/disjunctives, SAT).
- **Option C:** Ch. XVI+ *Theory of Probabilities*.

---

## 4. Unclear Points / Decisions Needed From You

Before I touch or move any existing files, please let me know your preferences on:

1. **What should we do with the AST / TikZ rendering code** (`exprTreeRendering/`, `showast/`, `test/testRendering/`, `test/discover-structure-of-expressions.ipynb`)?
   - **(a) Keep isolated in `extras/`** (out of the main LoT code and default tests), or
   - **(b) Remove from HEAD** (still recoverable from Git commit `15cdbaa` if ever needed), or
   - **(c) Move to a separate Git repo / branch**?
2. **What should we do with `gemini-help/`, `.agent/workflows/mirror-artifacts.md`, and `AI/`?**
   - **(a) Remove from HEAD** (keep repo clean; history stays in Git), or
   - **(b) Archive under `archive/`**?
3. **Should we keep `LOTGB.py` as a single file for now** (easier while iterating with notebooks) **or split it into a `src/lotgb/` package?**
   - Recommended: keep `LOTGB.py` as a single module through Phase 2–4, then split only if it grows large.
4. **In `BooleanSymbol`, are you open to encoding negation into SymPy's internal name** (e.g. `x_pos_0` / `x_neg_0`) to prevent negated vs non-negated collisions when indices match?
5. **Do you want `BooleanExpansion` to remain backwards-compatible** with the 4-tuple `(expansion, byproducts, constituents, factors)`, or add a cleaner API alongside it (e.g. `expand_boolean` + `interpret_*`)?
6. **What should our next *Laws of Thought* milestone be after Phase 2–3** — finish Ch. VII–IX examples (including Wealth Ex. 2), or jump to Ch. XI–XII (Secondary Propositions)?
