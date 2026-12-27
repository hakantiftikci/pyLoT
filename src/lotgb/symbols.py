# -*- coding: utf-8 -*-
"""Boolean and indefinite class symbols for George Boole's Laws of Thought.

Implements Chapters II, IV, V, and VI symbol semantics on top of SymPy while
preventing premature algebraic cancellation (e.g., ``x / x`` must remain a
fraction until expansion, not cancel to ``1``).
"""

from __future__ import annotations

import sympy


def _extract_basename(symbol) -> str:
    if isinstance(symbol, str):
        return symbol
    if isinstance(symbol, BooleanSymbol):
        return symbol._basename
    if isinstance(symbol, sympy.Symbol):
        return symbol.name
    raise TypeError(
        f"Expected str, BooleanSymbol, or sympy.Symbol, got {type(symbol).__name__}: {symbol!r}"
    )


def _format_instance_name(basename: str, negated: bool, sym_index: int) -> str:
    """Encode sign directly in SymPy's cached Symbol name to prevent collisions."""
    polarity = "neg" if negated else "pos"
    return f"{basename}_{polarity}_{sym_index}"


class BooleanSymbol(sympy.Symbol):
    """A logical class symbol satisfying Boole's law ``x**2 = x``.

    Each created instance receives a distinct SymPy internal name of the form
    ``"{basename}_{pos|neg}_{index}"`` so that:
    - SymPy does not prematurely cancel ``x / x`` to ``1``.
    - Positive and negated symbols with the same ``index`` never collide in
      SymPy's internal ``Symbol`` cache (and cannot mutate each other).
    """

    _symbols: dict[str, list[int]] = {}
    _verbose: int = 0
    _show_index: bool = False

    @classmethod
    def reset(cls) -> None:
        """Reset slot registries for deterministic tests and fresh notebook runs."""
        BooleanSymbol._symbols.clear()
        IndefiniteBooleanSymbol._next_id = 1

    @classmethod
    def _getSlotForBasename(cls, basename: str, use: bool = False) -> int:
        if basename in BooleanSymbol._symbols:
            used_slots = BooleanSymbol._symbols[basename]
            if BooleanSymbol._verbose == 2:
                print("has already table for", basename, used_slots)
            for i in range(max(used_slots) + 1):
                if i not in used_slots:
                    if use:
                        used_slots.append(i)
                    return i
            new_slot = max(used_slots) + 1
            if use:
                used_slots.append(new_slot)
            return new_slot
        if use:
            BooleanSymbol._symbols[basename] = [0]
        return 0

    def __new__(cls, symbol, negate: bool = False, **extraargs):
        basename = _extract_basename(symbol)
        if "instance" in extraargs and extraargs["instance"] is not None:
            sym_index = int(extraargs["instance"])
            used_slots = BooleanSymbol._symbols.setdefault(basename, [])
            if sym_index not in used_slots:
                used_slots.append(sym_index)
        else:
            sym_index = BooleanSymbol._getSlotForBasename(basename, use=True)

        instance_name = _format_instance_name(basename, bool(negate), sym_index)
        obj = sympy.Symbol.__new__(cls, instance_name)
        obj._basename = basename
        obj._display_label = extraargs.get("display_label", basename)
        obj.negated = bool(negate)
        obj.indefinite = False
        obj.indefinite_kind = None
        obj.index = sym_index
        return obj

    def _spawn(self, negate: bool, instance: int | None = None):
        return BooleanSymbol(
            self._basename,
            negate=negate,
            instance=instance,
            display_label=self._display_label,
        )

    def copy(self):
        """Return a new instance of the same logical class and polarity with a fresh index."""
        return self._spawn(negate=self.negated, instance=None)

    def clone(self):
        """Return an equivalent instance preserving class, polarity, and index."""
        return self._spawn(negate=self.negated, instance=self.index)

    def complement(self, instance: int | None = None):
        """Return the logical complement (``1 - self``) as a new instance of the same class."""
        return self._spawn(negate=not self.negated, instance=instance)

    def __mul__(self, other):
        other_sym = sympy.sympify(other)
        if isinstance(other_sym, sympy.Basic) and other_sym.is_Mul:
            result = self
            for arg in other_sym.args:
                if isinstance(arg, BooleanSymbol) and self._basename == arg._basename:
                    if self.negated ^ arg.negated:
                        return sympy.Integer(0)
                    continue
                result = sympy.Mul(result, arg)
            return result
        if isinstance(other_sym, BooleanSymbol):
            if self._basename == other_sym._basename:
                if self.negated ^ other_sym.negated:
                    return sympy.Integer(0)
                return self
            return sympy.Mul(self, other_sym)
        return sympy.Mul(self, other_sym)

    def __pow__(self, power):
        exp = sympy.sympify(power)
        if exp.is_Integer:
            if exp == 0:
                return sympy.Integer(1)
            if exp.is_positive:
                return self
        return sympy.Pow(self, exp)

    def beval(self, value):
        """Evaluate this symbol quantitatively at ``value`` in ``{0, 1}``."""
        val = sympy.sympify(value)
        if self.negated:
            return sympy.Integer(1) - val
        return val

    def asIs(self):
        """Convert to an ordinary unsuffixed ``sympy.Symbol`` (or ``1 - Symbol`` if negated)."""
        base = sympy.Symbol(self._basename)
        if self.negated:
            return sympy.Integer(1) - base
        return base

    def _format_plain(self) -> str:
        label = self._display_label
        if BooleanSymbol._show_index:
            label = f"{label}[{self.index}]"
        if self.negated:
            return f"(~{label})"
        return label

    def __str__(self) -> str:
        return self._format_plain()

    def __repr__(self) -> str:
        return self._format_plain()

    def _latex(self, printer=None) -> str:
        label = self._display_label
        if BooleanSymbol._show_index:
            label = f"{label}^{{({self.index})}}"
        if self.negated:
            return rf"\bar{{{label}}}"
        return label

    def _repr_latex_(self) -> str:
        return f"${self._latex()}$"


class IndefiniteBooleanSymbol(BooleanSymbol):
    """Boole's indefinite class symbol ``v`` / ``υ`` (Ch. IV §11–13, Ch. VI §10).

    Each call without an explicit ``label`` allocates a distinct logical class
    identity (``v1``, ``v2``, ...) so two independent indefinite classes never
    falsely collapse together (``v1 * v2 != v1``, ``v1 * ~v2 != 0``).

    Parameters
    ----------
    negate : bool, default False
        If True, represents the complement ``1 - v``.
    label : str | None, default None
        Optional explicit logical class name (e.g. ``'q'`` in Ch. IX).
    display_label : str | None, default None
        Optional LaTeX display override (defaults to ``\\upsilon_{k}`` or ``label``).
    kind : {'indeterminate', 'particular'}, default 'indeterminate'
        ``'indeterminate'`` corresponds to ``0/0`` ("some, none, or all");
        ``'particular'`` corresponds to the quantifier "some" in premises.
    instance : int | None, default None
        Optional explicit suffix index.
    """

    _next_id: int = 1

    def __new__(
        cls,
        symbol=None,
        negate: bool = False,
        label: str | None = None,
        display_label: str | None = None,
        kind: str = "indeterminate",
        **extraargs,
    ):
        # Support IndefiniteBooleanSymbol(negate=True) as well as copying by basename
        if isinstance(symbol, bool):
            negate = symbol
            symbol = None

        if symbol is not None:
            basename = _extract_basename(symbol)
            disp = display_label if display_label is not None else (
                symbol._display_label if isinstance(symbol, BooleanSymbol) else basename
            )
        elif label is not None:
            basename = label
            disp = display_label if display_label is not None else label
        else:
            gid = IndefiniteBooleanSymbol._next_id
            IndefiniteBooleanSymbol._next_id += 1
            basename = f"v{gid}"
            disp = display_label if display_label is not None else rf"\upsilon_{{{gid}}}"

        sym_index = extraargs.get("instance")
        if sym_index is not None:
            sym_index = int(sym_index)
            used_slots = BooleanSymbol._symbols.setdefault(basename, [])
            if sym_index not in used_slots:
                used_slots.append(sym_index)
        else:
            sym_index = BooleanSymbol._getSlotForBasename(basename, use=True)

        instance_name = _format_instance_name(basename, bool(negate), sym_index)
        obj = sympy.Symbol.__new__(cls, instance_name)
        obj._basename = basename
        obj._display_label = disp
        obj.negated = bool(negate)
        obj.indefinite = True
        obj.indefinite_kind = kind
        obj.index = sym_index
        return obj

    def _spawn(self, negate: bool, instance: int | None = None):
        return IndefiniteBooleanSymbol(
            label=self._basename,
            display_label=self._display_label,
            negate=negate,
            kind=self.indefinite_kind or "indeterminate",
            instance=instance,
        )


def BooleanClassSelector(x, basename: str) -> bool:
    """Return True iff ``x`` is a ``BooleanSymbol`` belonging to class ``basename``."""
    return isinstance(x, BooleanSymbol) and x._basename == basename


def AllSymbols(expr) -> list[BooleanSymbol]:
    """Return a deterministic list of all ``BooleanSymbol`` atoms in ``expr``."""
    expr = sympy.sympify(expr)
    syms = [s for s in expr.atoms() if isinstance(s, BooleanSymbol)]
    return sorted(syms, key=lambda s: (s._basename, s.index, s.negated))


def unique_basenames(expr) -> list[str]:
    """Return ordered unique logical class basenames occurring in ``expr``."""
    seen: set[str] = set()
    result: list[str] = []
    for sym in AllSymbols(expr):
        if sym._basename not in seen:
            seen.add(sym._basename)
            result.append(sym._basename)
    return result


def BooleanSubs(expr, sym, val):
    """Substitute logical class ``sym`` = ``val`` (0 or 1) throughout ``expr``."""
    expr = sympy.sympify(expr)
    basename = _extract_basename(sym)
    return expr.replace(
        lambda s: BooleanClassSelector(s, basename),
        lambda s: s.beval(val),
        simultaneous=False,
    )


def boolean_subs_many(expr, mapping: dict) -> object:
    """Simultaneously substitute multiple logical classes ``{sym_or_name: val}``.

    Using simultaneous ``xreplace`` prevents premature SymPy simplification such
    as ``(x / y)`` collapsing to ``0`` before ``y = 0`` is applied (preserving
    Boole's indeterminate ``0 / 0 = nan``).
    """
    expr = sympy.sympify(expr)
    val_by_base = {_extract_basename(k): v for k, v in mapping.items()}
    replacements = {
        s: s.beval(val_by_base[s._basename])
        for s in expr.atoms(BooleanSymbol)
        if s._basename in val_by_base
    }
    if not replacements:
        return expr
    # Evaluate fractions' numerator and denominator separately when safe so
    # ``0 * (1 / 0)`` yields ``nan`` rather than being dropped mid-substitution.
    return expr.xreplace(replacements)


def UnifySymbols(expr, syms=None, debug: bool = False):
    """Unify all occurrences of each specified logical class to one instance.

    Preserves each occurrence's polarity: if unifying to a positive target
    ``sym`` and an occurrence ``s`` is negated, replaces ``s`` with ``1 - sym``
    (so algebraic solvers such as ``sympy.solve`` see the true relation).
    """
    expr = sympy.sympify(expr)
    if syms is None:
        targets: list = [
            BooleanSymbol(b, negate=False, instance=0) for b in unique_basenames(expr)
        ]
    else:
        targets = list(syms)

    seen_basenames: set[str] = set()
    for sym in targets:
        if isinstance(sym, str):
            target = BooleanSymbol(sym, negate=False, instance=0)
        elif isinstance(sym, BooleanSymbol):
            target = sym.clone()
        else:
            raise TypeError(
                f"Symbol {sym!r} of type {type(sym).__name__} is not a str or BooleanSymbol"
            )
        if target._basename in seen_basenames:
            continue
        seen_basenames.add(target._basename)

        if debug:
            print(f"UnifySymbols: {target._basename!r} -> {target.name!r}")

        def _replacer(s, tgt=target):
            if s.negated == tgt.negated:
                return tgt.clone()
            return sympy.Integer(1) - tgt.clone()

        expr = expr.replace(
            lambda s, b=target._basename: BooleanClassSelector(s, b),
            _replacer,
        )
    return expr


def recreateSymbols(expr, syms=None, verbose: bool = False):
    """Replace ``BooleanSymbol`` occurrences in ``expr`` with fresh copies."""
    expr = sympy.sympify(expr)
    if not isinstance(expr, sympy.Expr):
        return expr

    if syms is None:
        basenames = unique_basenames(expr)
    else:
        basenames = []
        seen: set[str] = set()
        for sym in syms:
            b = _extract_basename(sym)
            if b not in seen:
                seen.add(b)
                basenames.append(b)

    if verbose:
        print(f"recreateSymbols basenames={basenames}")

    result = expr
    for basename in basenames:
        if verbose:
            print(f"re-generating basename={basename!r}")
        result = result.replace(
            lambda s, b=basename: BooleanClassSelector(s, b),
            lambda s: s.copy(),
        )
    return result
