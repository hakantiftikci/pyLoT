# -*- coding: utf-8 -*-
"""Product and idempotence simplification for Boole's algebra (Ch. II §7–9)."""

from __future__ import annotations

import sympy

from .symbols import BooleanSymbol


def _collapse_boolean_pow(expr):
    """Collapse ``Pow(BooleanSymbol, n)`` for integer ``n >= 0``."""
    if isinstance(expr, sympy.Pow):
        base, exp = expr.args
        if isinstance(base, BooleanSymbol) and exp.is_Integer:
            if exp == 0:
                return sympy.Integer(1)
            if exp.is_positive:
                return base
    return expr


def simplifyProduct(P, verbose: int = 0):
    """Simplify a monomial product using ``x*x = x`` and ``x*(~x) = 0``.

    Handles both bare ``BooleanSymbol`` factors and positive integer powers
    ``Pow(BooleanSymbol, n)`` produced by ``sympy.expand``.
    """
    P = sympy.sympify(P)
    if verbose > 0:
        print("*" * 30)
        print("simplifyProduct called with:", P)

    if isinstance(P, sympy.Pow):
        return _collapse_boolean_pow(P)

    if not P.is_Mul:
        return P

    logical_symbols: list[BooleanSymbol] = []
    rest_of_factors = []

    for arg in P.args:
        collapsed = _collapse_boolean_pow(arg)
        if isinstance(collapsed, BooleanSymbol):
            logical_symbols.append(collapsed)
        else:
            rest_of_factors.append(collapsed)

    if not logical_symbols:
        return sympy.Mul(*rest_of_factors)

    grouped: dict[str, tuple[list[BooleanSymbol], list[BooleanSymbol]]] = {}
    for sym in logical_symbols:
        negs, poss = grouped.setdefault(sym._basename, ([], []))
        if sym.negated:
            negs.append(sym)
        else:
            poss.append(sym)

    result = sympy.Integer(1)
    for basename, (negs, poss) in grouped.items():
        if verbose > 0:
            print(f"processing {basename}: neg={negs}, pos={poss}")
        if negs and poss:
            return sympy.Integer(0)
        if negs:
            result = result * negs[0]
        elif poss:
            result = result * poss[0]

    return sympy.Mul(result, *rest_of_factors)


def productSimplification(e, verbose: int = 0):
    """Expand and apply Boolean idempotence/contradiction rules in a single pass.

    Unlike the legacy order (``expand(combsimp(e))``), this expands first and
    then collapses ``Pow(BooleanSymbol, n)`` and ``Mul`` nodes so that calling
    it once is always sufficient.
    """
    e = sympy.sympify(e)
    expanded = sympy.expand(e)
    collapsed = expanded.replace(
        lambda node: isinstance(node, sympy.Pow),
        _collapse_boolean_pow,
    )
    simplified = collapsed.replace(
        lambda node: node.is_Mul,
        lambda *args: simplifyProduct(sympy.Mul(*args), verbose=verbose),
    )
    return sympy.expand(simplified) if simplified.is_Add else simplified
