# THEORY-TO-CODE: Mapping George Boole's *Laws of Thought* to `LOTGB.py`

This document compares the implementation in [LOTGB.py](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/LOTGB.py) with George Boole's book *An Investigation of the Laws of Thought* (1854), located at [LOT_GB_Gutenberg-15114-pdf.pdf](file:///c:/TMP/SOURCE/merge-LawsOfThought/syncLOT/references/LOT_GB_Gutenberg-15114-pdf.pdf).

> **Page citation note:** The PDF has 8 front-matter pages before Chapter I, so `PDF page = book page + 8`. Both are listed below as `book p. X (PDF p. Y)`.

---

## 1. Coverage Overview

| Book Chapter | Topic | Status in `syncLOT` | Notes |
|---|---|---|---|
| **Ch. II** | Signs & their laws ($xy = yx$, $x^2 = x$, $x(1-x)=0$, $+$, $-$, $=$, failure of division) | **Partial (with bugs)** | Implemented via `BooleanSymbol`, `__mul__`, `__pow__`, `simplifyProduct`, `productSimplification`. Has Python `int` / `Mul` / `__pow__` bugs. |
| **Ch. III** | Derivation of the laws from operations of the mind | Conceptual | Background theory (no code needed). |
| **Ch. IV** | Division of propositions & indefinite class symbol $v$ | **Partial** | `IndefiniteBooleanSymbol` exists (`\upsilon`), but `v` is not yet used in a proposition-parsing helper. |
| **Ch. V** | Development / expansion ($f(x) = f(1)x + f(0)(1-x)$ and $n$-variable expansion) | **Implemented (with regression)** | `traverseNCube`, `BooleanSubs`, `BooleanExpansion`. Currently has a regression when `recreateSymbol=False`. |
| **Ch. VI** | Interpretation: Form I ($V=0$), Form II ($V=1$), Form III ($w=V$), $0/0$, and $a(1-a) \neq 0 \Rightarrow t=0$ | **Partial (mixed together)** | `solveExpressionForSymbol*` and `BooleanExpansion` cover parts of Form III, but `byproducts` only catches `oo`, not general $a(1-a) \neq 0$ (e.g., $2$, $-1$, $-1/3$). No explicit Form I/II/III interpreter. |
| **Ch. VII** | Elimination ($f(1)f(0)=0$, or product of expansion coefficients) | **Manual in notebooks only** | Done by hand in `Example_FromTheBook_Wealth.ipynb` via `BooleanSubs(E1, R(), 1)*BooleanSubs(E1, R(), 0)` and `sympy.Mul(*factors_)`. No library function yet. |
| **Ch. VIII** | Reduction of systems ($V_1 + c V_2 = 0$, or $V_1^2 + V_2^2 + \dots = 0$) | **Manual in notebooks only** | Done by hand in `Example_FromTheBook_Wealth.ipynb` via `E12 = E1**2 + E2**2`. No library function yet. |
| **Ch. IX** | Methods of abbreviation (Props. I–III) & compound class deduction (§8–9) | **Not yet implemented** | Wealth Example 2 (Ch. IX §7) is attempted in `Example_FromTheBook_Wealth.ipynb` but gets stuck before Prop. I/II/III reductions. |
| **Ch. X** | Conditions of a perfect method | Conceptual / future | — |
| **Ch. XI–XII** | Secondary propositions (propositions about propositions, truth-duration) | **Not yet implemented** | `Example_Satisfiability.ipynb` explores a modern Boolean SAT problem in a related style. |
| **Ch. XIII–XV** | Clarke/Spinoza, Example of Analysis, Aristotelian Logic | **Not yet implemented** | — |
| **Ch. XVI–XXI** | Mathematical theory of Probabilities | **Not yet implemented** | Future stage. |

---

## 2. Central Design Choice: Why Instance Suffixes (`x_0, x_1, ...`) Exist

In ordinary SymPy algebra:
- `x + x` immediately simplifies to `2*x`
- `x / x` immediately cancels to `1`
- `x * (1 - x)` stays as `x*(1 - x)` unless expanded

In Boole's algebra (Ch. II §14–15, book pp. 26–27; Ch. VI §9–10, book pp. 64–66):
- Division cancellation is **not generally valid**: `x = y / y` must **not** simplify to `x = 1`; it must stay `y / y` until expanded into $y + \frac{0}{0}(1 - y) = y + \upsilon\bar{y}$.
- Addition cannot silently drop information: `x + y` carries an implicit disjointness constraint $xy = 0$ (which appears as coefficient `2` when expanded).

`LOTGB.py` prevents SymPy from cancelling symbols automatically by giving every created `BooleanSymbol('x')` a unique internal SymPy name (`x_0`, `x_1`, `x_2`, ...) while keeping `_basename = 'x'` for printing and logical identity.

**Trade-off:** This preserves `x_1 / x_0` cleanly, **but** forces the library to maintain custom versions of every SymPy operation (`UnifySymbols`, `recreateSymbols`, `BooleanSubs`, `solveExpressionForSymbol`, `simplifyProduct`). It is also the root reason you needed `sympy.srepr(...)`, `dotprint(...)`, and expression-tree rendering to see which `x_i` instance sat inside an expression.

---

## 3. Code-to-Theory Examination (`LOTGB.py`)

### 3.1 `BooleanSymbol` — Class Identity & Unique Instances

**Relevant theory — Ch. II §3, §6 (book pp. 18, 20; PDF pp. 26, 28):**
A literal symbol $x$ is an arbitrary mark with a fixed interpretation inside a discourse, representing a class of individuals (including "universe" $1$ and "nothing" $0$). Complement $\bar{x} = 1 - x$ represents the class of all things *not* in $x$ (Ch. IV §1, Ch. V §10).

```python
class BooleanSymbol(sympy.Symbol):
    _symbols = {}
    _verbose = 0

    @classmethod
    def _getSlotForBasename(cls, basename, use=False):
        if basename in BooleanSymbol._symbols:
            usedSlots = BooleanSymbol._symbols[basename]
            for i in range(max(usedSlots)+1):
                if usedSlots.count(i) == 0:
                    if use:
                        usedSlots.append(i)
                    return i
            newSlot = max(usedSlots)+1
            if use:
                usedSlots.append(newSlot)
            return newSlot
        else:
            if use:
                BooleanSymbol._symbols[basename] = [0]
            return 0

    def __new__(cls, symbol, negate=False, **extraargs):
        if isinstance(symbol, str):
            basename = symbol
        elif isinstance(symbol, BooleanSymbol):
            basename = symbol._basename
        elif isinstance(symbol, sympy.Symbol):
            basename = symbol.name
        ...
        if 'instance' in extraargs:
            symIndex = extraargs['instance']
        else:
            symIndex = BooleanSymbol._getSlotForBasename(basename, True)

        instanceName = '%s_%d' % (basename, symIndex)
        s = sympy.Symbol.__new__(cls, instanceName)
        s._basename = basename
        s.negated = negate
        s.indefinite = False
        s.index = symIndex
        return s

    def copy(self):
        return BooleanSymbol(self._basename, self.negated)

    def clone(self):
        return BooleanSymbol(self._basename, self.negated, instance=self.index)

    def complement(self):
        return BooleanSymbol(self._basename, not self.negated)

    def asIs(self):
        "non-sufixed/ordinary sympy symbol version of self, !!find better name!"
        if self.negated:
            return sympy.Number(1) - sympy.Symbol(self._basename)
        else:
            return sympy.Symbol(self._basename)
```

**Evaluation:**
- **Matches theory:** Stores basename and negation cleanly; `negated=True` represents $1 - x = \bar{x}$.
- **Subtle issue 1:** `_symbols` is a global class dictionary that never resets, so indices grow endlessly across notebook cells (`p_40`, `w_17`, ...). Adding a `reset()` classmethod helps tests and notebooks stay deterministic.
- **Subtle issue 2:** Two `BooleanSymbol('x', negate=True, instance=0)` and `BooleanSymbol('x', negate=False, instance=0)` share the exact same SymPy name `'x_0'`. Because SymPy caches/compares `Symbol` objects by `.name` (and `Symbol.__eq__` compares `.name`), a negated and non-negated symbol with the same `instance` index can collide in SymPy dicts/sets (`free_symbols`, `subs`). Encoding negation into the internal name (e.g. `x_pos_0` / `x_neg_0`) avoids this collision entirely.
- **Subtle issue 3:** In `clone()`, the `extraargs` check is fine, though `sympy.Symbol` also defines `__copy__` / `xreplace` caching conventions; verifying `negated` is preserved on `sympy.Symbol` operations is important. Also `asIs()` returns `1 - Symbol(basename)` when negated, which is mathematically correct for Ch. II/V.
- **Subtle issue 4:** If `symbol` is an unsupported type in `__new__`, `basename` is unbound (`UnboundLocalError`). Raising `TypeError` explicitly is cleaner.

---

### 3.2 `BooleanSymbol.__mul__` — Logical Combination, Idempotence & Contradiction

**Relevant theory — Ch. II §6–9, eqs. (1)–(2) (book pp. 20–23; PDF pp. 28–31):**
- Juxtaposition $xy$ represents the class of objects belonging to both $x$ and $y$.
- Commutative law: $xy = yx$ (eq. 1).
- Fundamental law (idempotence / law of duality): $x^2 = x$, or $x(1 - x) = 0$ (eq. 2).
- Consequence for negated symbols: $x \cdot \bar{x} = x(1 - x) = 0$, and $\bar{x} \cdot \bar{x} = \bar{x}$.

```python
    def __mul__(self, other):
        if other.is_Mul:
            result = self
            other = other.flatten()
            for i in range(len(other.args)):
                arg = other.args[i]
                if self._basename == arg._basename:
                    if self.negated ^ arg.negated:
                        return sympy.Rational(0)
                    else:
                        continue
                else:
                    result *= arg
            return result
        elif isinstance(other, BooleanSymbol):
            if self._basename == other._basename:
                if self.negated ^ other.negated:
                    return sympy.Rational(0)
                else:
                    return self
            else:
                return sympy.Mul(self, other)
        else:
            return sympy.Mul(self, other)
```

**Evaluation — 3 real bugs reproduced on current SymPy:**
1. **`AttributeError: 'int' object has no attribute 'is_Mul'`**
   When `other` is a Python `int` (for example `x * 2`, or `expr * 1` inside `recreateSymbols`), `other.is_Mul` crashes. This is the exact crash in `Example_FromTheBook_AboutAdditionOperator.ipynb` cell `[12]`.
   *Fix:* Call `other = sympy.sympify(other)` first (or check `isinstance(other, sympy.Basic) and other.is_Mul`).
2. **`TypeError: Mul.flatten() missing 1 required positional argument: 'seq'`**
   When `other` is a `sympy.Mul` (for example `x * (-y)`), `other.flatten()` fails in modern SymPy because `Mul.flatten` is a classmethod taking a sequence. A `Mul` instance's `.args` is already flattened.
   *Fix:* Remove `other = other.flatten()` and iterate directly over `other.args`.
3. **`AttributeError: 'Integer' object has no attribute '_basename'`**
   When `other` is a `Mul` containing a non-`BooleanSymbol` factor (such as `-1` in `-y` or a plain `sympy.Symbol`), `arg._basename` crashes.
   *Fix:* Guard with `if isinstance(arg, BooleanSymbol) and self._basename == arg._basename:`.

---

### 3.3 `BooleanSymbol.__pow__` — Idempotence for Positive Integer Powers

**Relevant theory — Ch. II §9, eq. (2) (book p. 22; PDF p. 30):**
For any class symbol $x$ and any positive integer $n \ge 1$,
$$x^n = x.$$
However, this law does **not** say $x^0 = x$ or $x^{-1} = x$. In Ch. VI §8–10 (fractions such as $\frac{x}{y} = x \cdot y^{-1}$), $y^{-1}$ is the reciprocal $\frac{1}{y}$, not $y$! And by algebra convention, $x^0 = 1$.

```python
    def __pow__(self, pow):
        # any integer power is equal to self
        return self
        """
        if pow.is_Integer and pow.is_positive:
            return self
        else:
            return sympy.Pow(self, pow)
        """
```

**Evaluation — bug reproduced:**
- `x**0` currently returns `x` instead of `1`.
- `x**-1` currently returns `x` instead of `1/x`!
- The commented-out lines right below `return self` actually have the correct logic (also sympify `pow` first so Python `int` powers work: `pow_ = sympy.sympify(pow)`).

---

### 3.4 `BooleanSymbol.beval` — Quantitative Valuation at $\{0, 1\}$

**Relevant theory — Ch. II §15 (book pp. 26–27; PDF pp. 34–35) and Ch. V §6–10 (book pp. 50–53; PDF pp. 58–61):**
Because $x^2 = x$ has only the numerical roots $0$ and $1$, any logical expression can be evaluated as an ordinary quantitative algebra in which each symbol takes values in $\{0, 1\}$. If a symbol represents $\bar{x} = 1 - x$, then setting $x = v$ gives $1 - v$.

```python
    def beval(self, value):
        if self.negated:
            return sympy.Number(1) - sympy.Number(value)
        else:
            return sympy.Number(value)
```

**Evaluation:**
- **Matches theory exactly.**
- Works cleanly for `value` in `{0, 1}`, and also keeps Boole's symbolic evaluation safe using SymPy `Number` objects (avoiding raw Python `int` division quirks).

---

### 3.5 Printing Methods (`__str__`, `__repr__`, `_repr_latex_`, `_latex`)

**Relevant theory — Ch. II §2–3; Ch. IV–VI notation:**
Boole writes $x$ and $1 - x$ (later abbreviated $\bar{x}$ in Ch. VIII–IX, e.g., book p. 91 / PDF p. 99).

```python
    def __str__(self):
        if self.negated:
            return f"(~{self._basename})"
        else:
            return self._basename

    def __repr__(self):
        if self.negated:
            return f"(~{self._basename})"
        else:
            return self._basename

    def _repr_latex_(self):
        if self.negated:
            return r'$\bar{{{_symbol_}}}$'.format(_symbol_=self._basename)
        else:
            return '$' + self._basename + '$'

    def _latex(self, printer=None):
        if self.negated:
            return r'\bar{{{_symbol_}}}'.format(_symbol_=self._basename)
        else:
            return self._basename
```

**Evaluation:**
- **Matches book notation nicely** (`\bar{x}` in LaTeX, `(~x)` in plain text).
- **Usability note:** Because `__repr__` hides `self.index`, two distinct instances `x_0` and `x_1` print identically as `x` (and two distinct indefinite symbols `\upsilon_0` and `\upsilon_1` print identically as `\upsilon`). That's nice for final presentation, but confusing during debugging (though `sympy.srepr(expr)` reveals `x_0`, `x_1`). A toggle like `_show_index = False` would be very handy.

---

### 3.6 `IndefiniteBooleanSymbol` and `NullBooleanSymbol`

**Relevant theory — Ch. IV §1–3, Ch. VI §10 (book pp. 65–66; PDF pp. 73–74), Ch. II §6 (book p. 20; PDF p. 28):**
- The coefficient $\frac{0}{0}$ represents a perfectly indefinite class — *"some, none, or all"* — and may be replaced by an uncompounded class symbol $v$ (Boole writes $v$, $q$) satisfying $v(1 - v) = 0$.
- The symbol $0$ represents *Nothing* (the empty class).

```python
class IndefiniteBooleanSymbol(BooleanSymbol):
    def __new__(cls, negate=False, **extraargs):
        s = BooleanSymbol.__new__(cls, r'\upsilon', negate)
        s.indefinite = True
        return s

class NullBooleanSymbol(BooleanSymbol):
    pass
```

**Evaluation:**
- `IndefiniteBooleanSymbol` fits Boole's $v$ well (and creating a fresh instance per `0/0` occurrence is *mathematically correct*, because two `0/0` coefficients in the same expansion denote *independent* arbitrary subclasses!).
- Note one small bug/quirk: in `__new__`, `**extraargs` is accepted but not forwarded, and `r'\upsilon'` creates a LaTeX name literally containing a backslash, which renders nicely as $\upsilon$ in MathJax.
- `NullBooleanSymbol` is an unused empty stub (`pass`). Either remove it or give it clear semantics (in Boole, `sympy.Integer(0)` already plays the role of Nothing).

---

### 3.7 `BooleanClassSelector` & `AllSymbols`

```python
def BooleanClassSelector(x, basename):
    checkClass = isinstance(x, BooleanSymbol)
    if checkClass:
        if (x._basename == basename):
            return True
        else:
            return False
    else:
        return False

def AllSymbols(expr):
    return filter(lambda s: isinstance(s, BooleanSymbol), expr.atoms())
```

**Evaluation:**
- Clean and correct helpers for selecting all instances belonging to the same logical class $x$ regardless of their `x_i` suffix.
- Small improvement: `AllSymbols(expr)` returns a one-shot `filter` iterator. Returning a `list` or `set` (or a `unique_basenames(expr)` helper) prevents subtle bugs when iterated twice or printed directly (as seen in `recreateSymbols` printing `<filter object at ...>`).

---

### 3.8 `UnifySymbols` & `recreateSymbols`

```python
def UnifySymbols(expr, syms, debug=False):
    if syms == None:
        syms = expr.free_symbols
    for sym in syms:
        if isinstance(sym, str):
            basename = sym
        elif isinstance(sym, BooleanSymbol):
            basename = sym._basename
        else:
            print(f"Warning: Symbol {sym} is not a string or BooleanSymbol")
        expr = expr.replace(lambda s: BooleanClassSelector(s, basename), lambda s: sym.clone())
    return expr

def recreateSymbols(expr, syms=None, verbose=False):
    expr_ = expr * 1
    if syms == None:
        syms = AllSymbols(expr)
    print(f"{syms=}")
    for sym in syms:
        print(f"re-generating {sym=}")
        expr_ = expr_.replace(lambda s: BooleanClassSelector(s, sym._basename), lambda s: s.copy())
    return expr_
```

**Evaluation — 4 concrete bugs:**
1. In `UnifySymbols`, if `sym` is a `str`, `sym.clone()` crashes with `AttributeError: 'str' object has no attribute 'clone'`.
2. In `UnifySymbols`, `sym.clone()` uses **`sym`'s** `negated` flag instead of **`s`'s** `negated` flag! If `expr` contains `(~x)` and you pass `sym = BooleanSymbol('x', negate=False)`, `UnifySymbols` **silently flips `(~x)` into `x`!** That breaks logical meaning completely!
   *Fix:* Replace with `BooleanSymbol(sym._basename, negate=s.negated, instance=sym.index)` (or even better, avoid `negated` collision by encoding sign in SymPy name, or replace negated `s` with `1 - sym.clone()` when unifying for `sympy.solve`!).
3. In `UnifySymbols(expr, None)`, `expr.free_symbols` may contain *multiple* instances with the same `_basename` (`x_0`, `x_1`), so it loops over the same basename multiple times and picks an arbitrary winner.
4. In `recreateSymbols`:
   - `expr * 1` crashes with `AttributeError: 'int' object has no attribute 'is_Mul'` when `expr` is a single `BooleanSymbol`.
   - `print(...)` runs unconditionally even when `verbose=False`.
   - `AllSymbols(expr)` is a `filter` iterator, not deduplicated by `_basename`.

---

### 3.9 `solveExpressionForSymbol` & `solveExpressionForSymbol_`

**Relevant theory — Ch. VI §8–9, eqs. (1)–(2) (book pp. 63–65; PDF pp. 71–73):**
Given any logical equation connecting $w$ and other symbols $x, y, z, \dots$, expand it with respect to $w$:
$$E w + E'(1 - w) = 0 \implies w = \frac{E'}{E' - E}$$
where:
- $E = f(w = 1)$
- $E' = f(w = 0)$
- **Crucial rule (Ch. VI §9, book p. 65):** *"we are not permitted to reject common factors in numerator and denominator, unless they are mere numerical constants."*

```python
def solveExpressionForSymbol(expr, sym, rhs=0, verbose=False):
    sym_ = BooleanSymbol(sym)
    e_ = UnifySymbols(expr - sympy.Number(rhs), [sym_])
    sol_ = sympy.solve([e_], sym_)
    return e_, sol_

def solveExpressionForSymbol_(expr, sym, rhs=0, verbose=False):
    sym_ = BooleanSymbol(sym)
    e_ = UnifySymbols(expr - sympy.Number(rhs), [sym_])
    sol_ = sympy.solve([e_], sym_)
    return sol_[sym_]
```

**Evaluation:**
- Works nicely on simple linear equations like the Mortals example ($y x - x = 0 \implies y = x_1 / x_0$, keeping `x_1` and `x_0` distinct so SymPy does not cancel them!).
- **Limitation 1 (theoretical):** Inherits the `UnifySymbols` bug above — if the target symbol `sym` appears negated (e.g. $\bar{y}$) inside `expr`, `UnifySymbols` flips its sign instead of writing `1 - y`!
- **Limitation 2 (theoretical):** Because it relies on `sympy.solve`, if `expr` is nonlinear in `sym` (not yet reduced to first degree via idempotence $w^2 = w$), `sympy.solve` may return multiple roots instead of using Boole's direct formula $w = \frac{E'}{E' - E}$ (eq. 2, Ch. VI §9). Using Boole's own formula $E = f(1), E' = f(0) \implies w = E' / (E' - E)$ directly avoids needing `UnifySymbols` and `sympy.solve` at all!
- **Limitation 3:** Also check whether `sympy.solve` cancels common factors if two symbols happen to share the same instance index (`x_0 / x_0 -> 1`). In `Wealth.ipynb` cell `[41]`, `r_4, s_6, w_1` are reused across numerator and denominator, which is risky (cell `[41]` didn't cancel only because numerator and denominator were sums).
- **Code cleanliness:** `solveExpressionForSymbol_` duplicates `solveExpressionForSymbol` instead of calling it.

---

### 3.10 `traverseNCube` & `BooleanSubs`

**Relevant theory — Ch. V §10–11, Propositions I & II (book pp. 52–55; PDF pp. 60–63):**
To expand $f(x_1, \dots, x_n)$, we iterate over all $2^n$ assignments $(b_1, \dots, b_n) \in \{0, 1\}^n$. For each assignment, each factor of the constituent is $x_i$ if $b_i = 1$ or $(1 - x_i) = \bar{x}_i$ if $b_i = 0$, and the coefficient is $f(b_1, \dots, b_n)$.

```python
def traverseNCube(n, debug=False):
    L = []
    for i in range(2**n):
        l = []
        bitExtractor = 1
        for j in range(n):
            bitDecimal = i & bitExtractor
            bitExtractor = bitExtractor << 1
            l.insert(0, bitDecimal >> j)
        L.append(l)
    return L

def BooleanSubs(expr, sym, val):
    if isinstance(sym, BooleanSymbol):
        sym = sym._basename
    return expr.replace(lambda s: BooleanClassSelector(s, sym), lambda s: s.beval(val), simultaneous=False)
```

**Evaluation:**
- **Matches theory.** Note that `itertools.product([0, 1], repeat=n)` produces the exact same output as `traverseNCube(n)` in one line (keeping `traverseNCube` as a wrapper is fine if you prefer its name).
- Note on `BooleanSubs`: In `Example_FromTheBook_Mortal.ipynb`, you tested `0/0` → `nan` and `1/0` → `oo`/`zoo`. In SymPy, replacing `x_1` and `x_0` with `0` in `x_1/x_0` via `.replace(..., simultaneous=False)` works correctly for `x/x`, because SymPy evaluates `0/0` to `nan` once both are replaced. (Worth testing `zoo` as well as `oo` — in SymPy `1/0` is `sympy.zoo` (complex infinity), which satisfies `sympy.zoo.is_infinite == True`.)

---

### 3.11 `BooleanExpansion` — Constituent Expansion & Special Coefficients

**Relevant theory — Ch. V §10–11 (book pp. 52–55; PDF pp. 60–63) & Ch. VI §5–12 (book pp. 61–68; PDF pp. 69–76):**

1. **Expansion theorem (Ch. V Prop. II):**
   $$f(x, y) = f(1,1)xy + f(1,0)x\bar{y} + f(0,1)\bar{x}y + f(0,0)\bar{x}\bar{y}$$
2. **Interpretation of Form I ($V = 0$, Ch. VI Prop. II, p. 61):**
   Equate to $0$ **every** constituent whose coefficient does **not vanish** ($a \neq 0$).
3. **Interpretation of Form III ($w = V$, Ch. VI Prop. III & Theorem §11, pp. 65–68):**
   - $a = 1$: take the whole class $t$
   - $a = 0$: take none of the class $t$
   - $a = \frac{0}{0}$ (`nan`): take an indefinite part $\upsilon t$ (*some, none, or all*)
   - **Any other coefficient** $a$ **failing** $a(1 - a) = 0$ (including $\frac{1}{0} = \infty$, $2$, $-1$, $-\frac{1}{3}$, $\frac{2}{3}$, etc.): equate the constituent to $0$ ($t = 0$, an independent relation / byproduct)!

   So $w = A + 0B + \frac{0}{0}C + a D$ (with $a(1-a) \neq 0$) splits into:
   $$w = A + \upsilon C, \qquad D = 0.$$

```python
        for i in range(len(code)):
            expr_ = BooleanSubs(expr_, syms[i], code[i])
            if recreateSymbol:
                if isinstance(expr_, sympy.Expr):
                    expr_ = recreateSymbols(expr_, None, verbose=False)
            if code[i] == 0:
                if recreateSymbol:
                    negation = syms[i].complement()
                else:
                    negation = syms[i].clone()      # <-- REGRESSION BUG!
                constituent = constituent * negation
            else:
                if recreateSymbol:
                    asisCopy = syms[i].copy()
                else:
                    asisCopy = syms[i].clone()
                constituent = constituent * asisCopy
        ...
        if expr_.is_number:
            if expr_.is_infinite:
                byproducts.append(constituent)
            elif expr_ is sympy.nan:
                expansion += (IndefiniteBooleanSymbol() * constituent)
            else:
                expansion += (expr_ * constituent)
        else:
            expansion += (expr_ * constituent)
```

**Evaluation — 3 major issues found:**
1. **Critical regression (`recreateSymbol=False`):**
   When `code[i] == 0` and `recreateSymbol=False`, the line `negation = syms[i].clone()` **forgot to negate** the symbol! (Before the Feb 1, 2026 edit, it called `syms[i].complement()`.)
   - Reproduced directly in `Example_FromTheBook_Wealth.ipynb` cell `[43]` (all 8 constituents became `r*s*w`, summing to `-r*s*w/3`) and cell `[46]` (all 16 constituents became `r*s*w*y`, summing to `24*r*s*w*y`)!
   - Also reproduced in Python on the Mortals example: `recreateSymbol=False` returns `(x_3*\upsilon_0 + x_3, [], [x, x], [nan, 1])` instead of `x + \bar{x}*\upsilon`.
2. **Missing Boole Theorem (Ch. VI §11) check $a(1 - a) = 0$:**
   Only `expr_.is_infinite` is routed to `byproducts`. Any finite invalid coefficient such as `-1/3` (in `Wealth.ipynb` cell `[43]`) or `2` (in `AboutAdditionOperator.ipynb`: $x + y$ evaluated at $x=1, y=1$) is left inside `expansion` instead of producing the byproduct $xy = 0$!
   *Note:* For a **symbolic** expression $V$ (like $E_{12}$ expanded in `Wealth.ipynb` cell `[28]`), coefficients are still expressions in remaining symbols (`w + y`, `r*s - 2*r*s*w + w + y`, etc.), not numbers — so the `else:` branch correctly keeps them as `expr_ * constituent`.
3. **Mixing Form I ($V = 0$), Form II ($V = 1$), and Form III ($w = V$):**
   `BooleanExpansion` itself should purely implement **Ch. V Prop. II** (returning the mathematical expansion, constituents, and coefficients), and separate functions should interpret that expansion as:
   - `interpret_eq_zero` (Form I, Ch. VI §5): all constituents with $a \neq 0$
   - `interpret_eq_one` (Form II, Ch. VI §7): all constituents with $a = 1$ (complement of Form I)
   - `interpret_solution` (Form III, Ch. VI §10–12): `1` → included, `0` → excluded, `nan` → $\upsilon$, anything with $a(1-a) \neq 0$ → `byproducts` ($t = 0$)
4. **API mismatch:** `Example_Satisfiability.ipynb` cell `[15]` still unpacks 3 values instead of the new 4-tuple `(expansion, byproducts, constituents, factors)`.

---

### 3.12 `simplifyProduct` & `productSimplification`

**Relevant theory — Ch. II §7–9, eqs. (1)–(2) (book pp. 20–23; PDF pp. 28–31):**
Within any monomial product:
- Repeated identical class symbols collapse: $xx = x$, $\bar{x}\bar{x} = \bar{x}$, $x^n = x$ ($n \ge 1$).
- Complementary class symbols annihilate the product: $x\bar{x} = 0$.

```python
def simplifyProduct(P, verbose=0):
    if P.is_Mul:
        result = sympy.Number(1)
        logicalSymbols = list(filter(lambda x: isinstance(x, BooleanSymbol), P.args))
        basesymbols = set(map(lambda f: f._basename, logicalSymbols))
        restOfSymbols = list(filter(lambda x: not isinstance(x, BooleanSymbol), P.args))
        for basesymbol in basesymbols:
            Psub_neg = list(filter(lambda q: ((q._basename == basesymbol) & (q.negated == True)), logicalSymbols))
            Psub_pos = list(filter(lambda q: ((q._basename == basesymbol) & (q.negated == False)), logicalSymbols))
            newfactor = sympy.Number(1)
            if len(Psub_neg) > 0:
                newfactor *= Psub_neg[0]
            if len(Psub_pos) > 0:
                newfactor *= Psub_pos[0]
            result *= newfactor
        return (result * sympy.Mul(*restOfSymbols))
    else:
        return P

def productSimplification(e, verbose=0):
    e = sympy.expand(sympy.combsimp(e))
    return e.replace(sympy.Mul, lambda *args: simplifyProduct(sympy.Mul(*args), verbose))
```

**Evaluation:**
- **Core logic matches theory** (group by `_basename`, keep one copy if only positive or only negative, return `0` if both appear).
- **Why two calls were needed in `Wealth.ipynb` cells `[15]`–`[17]`:**
  `sympy.expand(sympy.combsimp(e))` calls `combsimp` *before* `expand`.
  1. Pass 1: `expand()` produces `Pow(p_0, 2)`, `Pow(w_0, 2)`, etc. (bypassing `__pow__`). `simplifyProduct` only filters `isinstance(x, BooleanSymbol)`, so it puts `Pow(p_0, 2)` into `restOfSymbols` untouched!
  2. Pass 2: `combsimp()` runs *on the already-expanded `Pow(p_0, 2)`* and collapses it to `p_0`.
  *Fix:* Run `sympy.expand(e)` first, and explicitly collapse `Pow(BooleanSymbol, Integer >= 1)` to its base symbol inside `simplifyProduct` (and standalone `Pow` nodes).
- **Edge case:** In `restOfSymbols`, if an expression contains `Pow(BooleanSymbol('x'), 2)` alongside `BooleanSymbol('x', negate=True)`, `simplifyProduct` currently misses the contradiction `x**2 * (~x) = 0`! Handling `Pow` directly fixes this too.
- **Note on non-cancelling fractions:** `sympy.combsimp` may try to simplify algebraic expressions in ways you don't want on rational forms like `x_1 / x_0` — so only apply `productSimplification` to polynomial equations, not rational solutions.

---

### 3.13 `BooleanExpansionToHTMLTable`

```python
        if factors[i] != 0:
            ...
            snonzero += "</tr>"
            snonzero += "<tr>"   # extra empty row opener
        if factors[i] == 0:
            ...
            szero += "</tr>"
            szero += "<tr>"      # extra empty row opener
        sall += "<td>$%s$</td>" % (sympy.latex(factors[i]))   # missing opening <tr>
        ...
        sall += "</tr>"
```

**Evaluation:**
- Pure display helper for notebooks (used in `Example_Satisfiability.ipynb`).
- Minor HTML bug: `sall` is missing its opening `<tr>`, while `snonzero` and `szero` append an extra empty `<tr>` after every row.

---

## 4. Key Missing Operations from *Laws of Thought*

Adding these small, clean functions would close the gap between `LOTGB.py` and Chapters VI–IX of the book:

1. **Direct Boole Solver (Ch. VI §9, eq. 2, book p. 64; PDF p. 72):**
   Given `V = 0` and symbol `w`, compute $E = V|_{w=1}$ and $E' = V|_{w=0}$, return $w = \frac{E'}{E' - E}$ (with option to keep fresh symbols uncancelled).
2. **Interpretation Functions (Ch. VI §5–12, book pp. 61–68; PDF pp. 69–76):**
   - `interpret_eq_zero(expr, syms)` → Form I denials ($t = 0$ for all $a \neq 0$)
   - `interpret_eq_one(expr, syms)` → Form II affirmations ($t$ for all $a = 1$)
   - `interpret_solution(expr, syms)` → Form III (`definition`, `independent_relations` for all $a(1-a) \neq 0$)
3. **Elimination (Ch. VII Prop. I, book pp. 75–78; PDF pp. 83–86):**
   - `eliminate(expr, syms)`: computes $f(1)f(0) = 0$ recursively (or multiplies all coefficients of the constituent expansion in `syms`), followed by `productSimplification`.
4. **System Reduction (Ch. VIII Prop. I & III, book pp. 88–93; PDF pp. 96–101):**
   - `reduce_system(equations, method='squares')`: returns $\sum V_i^2 = 0$ (Prop. III) or $V_1 + \sum c_i V_i = 0$ (Prop. I).
5. **Abbreviation Rules (Ch. IX Props. I–III & §8–9, book pp. 100–110; PDF pp. 108–118):**
   - Prop. I: drop positive class terms divisible by another positive term; normalize positive coefficients to `1`.
   - Prop. II: factor common/divisible terms during elimination multiplication.
   - Prop. III: decompose elimination by retained symbol $t$ ($E t + E'(1-t) = 0$).
   - §8–9: direct rule to express any compound class $\phi(x, y)$ (such as `tp` in Wealth Ex. 2) in terms of remaining symbols.
6. **Secondary Propositions (Ch. XI–XII, book pp. 124–142; PDF pp. 132–150):**
   Future milestone after Ch. IX is solid.

---

## 5. Current State of Example Notebooks

| Notebook | Book Reference | Last State | Root Cause of Failure / Inconsistency |
|---|---|---|---|
| `Example_FromTheBook_Mortal.ipynb` | Ch. VI §10 (pp. 65–66) | **Saved output OK, but breaks if re-run** | Saved output on Jan 31 used old `complement()` before Feb 1 edit broke `recreateSymbol=False`. |
| `Example_FromTheBook_Wealth.ipynb` | Ch. VII §12 (p. 80) & Ch. IX §7 (pp. 106–108) | **Broken at cells `[43]` and `[46]`** | `recreateSymbol=False` bug makes all constituents identical (`-r*s*w/3`, `24*r*s*w*y`), plus missing `a(1-a) != 0` handling for `-1/3`. Also needs 2× `productSimplification` at cells `[15]`–`[17]`. |
| `Example_FromTheBook_AboutAdditionOperator.ipynb` | Ch. II §11, Ch. VI §11 (disjointness of $x+y$) | **Crashes at cell `[12]`** | `AttributeError: 'int' object has no attribute 'is_Mul'` inside `recreateSymbols` (`expr * 1`). Also needs `a(1-a) != 0` check to catch coefficient `2` $\to xy = 0$. |
| `Example_Satisfiability.ipynb` | Modern SAT (related to Ch. XI–XII) | **Out of sync with `LOTGB.py`** | Cell `[15]` unpacks 3 values from `BooleanExpansion`, which now returns 4. |
| `Example_FromTheBook_Template.ipynb` | Template | Minimal boilerplate | OK. |
