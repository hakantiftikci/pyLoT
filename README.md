# syncLOT

A Python / SymPy implementation of George Boole's symbolic logic from *An Investigation of the Laws of Thought* (1854).

A copy of the book is kept in [references/LOT_GB_Gutenberg-15114-pdf.pdf](references/LOT_GB_Gutenberg-15114-pdf.pdf).

## Project Layout

```text
syncLOT/
├── src/lotgb/                  # Core library package
│   ├── symbols.py              # BooleanSymbol, IndefiniteBooleanSymbol, BooleanSubs, UnifySymbols
│   ├── simplification.py       # simplifyProduct, productSimplification (x^2 = x, x*~x = 0)
│   ├── expansion.py            # traverseNCube, expand_boolean (Ch. V), BooleanExpansion wrapper
│   ├── interpretation.py       # Form I/II/III interpreters & direct solve_for (Ch. VI)
│   ├── elimination.py          # eliminate: f(1)f(0) = 0 (Ch. VII)
│   ├── reduction.py            # reduce_system: V1^2 + V2^2 = 0 / constants (Ch. VIII)
│   ├── abbreviation.py         # Ch. IX Props. I–II & compound class deduction (§8–9)
│   ├── ast_svg.py              # Pure-Python inline SVG AST renderer (no external deps)
│   └── html_utils.py           # HTML tables for constituent expansions
├── LOTGB.py                    # Compatibility shim for legacy `import LOTGB as LoT` notebooks
├── examples/                   # Active example notebooks from the book & SAT
├── development/                # Exploratory algorithm notebooks
├── tests/                      # Automated pytest suite
├── references/                 # George Boole's Laws of Thought PDF
├── archive/legacy_notebooks/   # Historical 2018–2020 notebooks
├── discarded/                  # Archived experiments (AST/TikZ rendering, old AI logs)
├── PLAN.md                     # Diagnosis, tidy-up & continuation plan
├── THEORY-TO-CODE.md           # Code ↔ book theory mapping
├── ASSESS.md                   # Discovered bugs & failure points log
└── TASK.md                     # Execution checklist
```

## Installation

```bash
pip install -e ".[dev]"
```

Requires Python >= 3.10 and `sympy`. No Graphviz, `dot2tex`, or LaTeX installation is required for the core library or the inline SVG AST renderer.

## Example Notebooks (`examples/`)

Converted, pre-executed notebooks using the new `lotgb` framework (with MathJax equations, HTML constituent tables, and pure-Python inline SVG AST trees) sit alongside the original notebooks for easy comparison:

- [00_Template_lotgb.ipynb](examples/00_Template_lotgb.ipynb) — starter template
- [01_Mortals_lotgb.ipynb](examples/01_Mortals_lotgb.ipynb) — Ch. VI §10 & Ch. VII §10 Ex. 1 (*"All men are mortal"*, eliminating `v`, solving `x = y/y`, showing internal indices)
- [02_CleanBeasts_lotgb.ipynb](examples/02_CleanBeasts_lotgb.ipynb) — Ch. VI §6–8 (Forms I, II, and III, `1/0 = zoo` and `0/0 = nan`)
- [03_AdditionOperator_lotgb.ipynb](examples/03_AdditionOperator_lotgb.ipynb) — Ch. II §11 & Ch. VI §11 (coefficient `2` producing disjointness $xy = 0$)
- [04_Wealth_lotgb.ipynb](examples/04_Wealth_lotgb.ipynb) — Ch. VII §12 & Ch. IX §7 Ex. 2 (step-by-step Ch. VIII/IX derivation + direct `deduce_compound_class`)
- [05_Satisfiability_lotgb.ipynb](examples/05_Satisfiability_lotgb.ipynb) — Boolean SAT via Form I (`interpret_eq_zero`) + HTML truth tables
- [06_CascadeExpansion_SAT_lotgb.ipynb](examples/06_CascadeExpansion_SAT_lotgb.ipynb) — cascaded one-variable-at-a-time expansion (Ch. V Prop. I), DPLL heuristics, short-circuiting, and inline SVG decision trees

## Quick Example: Mortals (Ch. VI §10)

```python
from lotgb import BooleanSymbol, solve_for, interpret_solution, expression_to_svg

BooleanSymbol.reset()
x = lambda: BooleanSymbol("x")  # mortal beings
y = lambda: BooleanSymbol("y")  # men

# Premise: "Men who are not mortal do not exist" -> y(1 - x) = 0
eq = y() * (1 - x())

# Reverse definition of mortals in terms of men: x = y / y (uncancelled)
rhs = solve_for(eq, x())

# Interpret: x = y + \upsilon_1 * (~y)
sol = interpret_solution(rhs, [y()])
print(sol.included)    # [y]
print(sol.indefinite)  # [(~y)]
print(sol.expression)  # y + \upsilon_{1}*(~y)

# Pure-Python inline SVG tree (renders automatically in Jupyter / VS Code)
expression_to_svg(rhs, title="x = y / y")
```

## Quick Example: Senior's Wealth Definition (Ch. VII §12 & Ch. IX §7)

```python
from lotgb import BooleanSymbol, eliminate, deduce_compound_class, solve_for, interpret_solution

BooleanSymbol.reset()
w, s, t, p, r = (lambda n=n: BooleanSymbol(n) for n in "wstpr")
e1 = w() - s() * t() * (p() + r() * BooleanSymbol("p", negate=True))

# Eliminate r (Ch. VII)
e1_no_r = eliminate(e1, [r()])
print(interpret_solution(solve_for(e1_no_r, w()), [s(), t(), p()]))

# Deduce compound class y = tp in terms of w, s, r (Ch. IX §7–9)
y_sym, red_eq, y_sol = deduce_compound_class(e1, t() * p(), [t(), p()])
print(interpret_solution(y_sol, [w(), s(), r()]))
```

## Running Tests

```bash
pytest -v
```

## AI Assistance

The 2026-12-27 audit, repository tidy-up, `src/lotgb/` refactor, bug fixes, Ch. VI–IX additions, inline SVG AST renderer, and pytest suite were completed with Gemini (Antigravity) assistance. See [GEMINI-ANTIGRAVITY-ASSISTANCE.md](GEMINI-ANTIGRAVITY-ASSISTANCE.md) for a concise summary, along with [THEORY-TO-CODE.md](THEORY-TO-CODE.md), [ASSESS.md](ASSESS.md), [PLAN.md](PLAN.md), and [TASK.md](TASK.md).

## License

MIT — see [LICENSE](LICENSE).
