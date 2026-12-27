# -*- coding: utf-8 -*-
"""Constituent expansion (Boole, Laws of Thought, Ch. V Props. I–II)."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

import sympy

from .symbols import (
    BooleanSymbol,
    IndefiniteBooleanSymbol,
    boolean_subs_many,
    recreateSymbols,
)


@dataclass
class ExpansionResult:
    """Pure constituent expansion of ``f(x_1, ..., x_n)`` (Ch. V Prop. II)."""

    expr: object
    syms: list[BooleanSymbol]
    expansion: object
    terms: list[tuple[list[int], object, object]]
    constituents: list[object]
    coefficients: list[object]


def traverseNCube(n: int, debug: bool = False) -> list[list[int]]:
    """Generate all ``2**n`` binary assignments in lexicographic order."""
    vertices = [list(bits) for bits in product((0, 1), repeat=n)]
    if debug:
        for v in vertices:
            print(v)
    return vertices


def _normalize_sym(sym) -> BooleanSymbol:
    if isinstance(sym, BooleanSymbol):
        return sym
    return BooleanSymbol(sym, negate=False)


def _make_constituent(syms: list[BooleanSymbol], code: list[int], fresh: bool):
    constituent = sympy.Integer(1)
    for sym, bit in zip(syms, code):
        if bit == 0:
            factor = sym.complement() if fresh else sym.complement(instance=sym.index)
        else:
            factor = sym.copy() if fresh else sym.clone()
        constituent = constituent * factor
    return constituent


def expand_boolean(
    expr,
    syms,
    recreate_symbols: bool = False,
    verbose: bool = False,
) -> ExpansionResult:
    """Compute the pure constituent expansion of ``expr`` over ``syms`` (Ch. V Prop. II).

    Does *not* replace ``0/0`` (``nan``) with ``IndefiniteBooleanSymbol`` or drop
    invalid coefficients — use the Ch. VI functions in ``lotgb.interpretation``
    for Form I, Form II, or Form III interpretation.
    """
    expr = sympy.sympify(expr)
    sym_list = [_normalize_sym(s) for s in syms]
    vertices = traverseNCube(len(sym_list), debug=verbose)

    expansion_terms: list[object] = []
    has_special = False
    terms: list[tuple[list[int], object, object]] = []
    constituents: list[object] = []
    coefficients: list[object] = []

    for code in vertices:
        mapping = {sym: bit for sym, bit in zip(sym_list, code)}
        coeff = boolean_subs_many(expr, mapping)
        if recreate_symbols and isinstance(coeff, sympy.Expr):
            coeff = recreateSymbols(coeff, None, verbose=False)

        constituent = _make_constituent(sym_list, code, fresh=recreate_symbols)

        if verbose:
            print(f"code={code} | constituent={constituent} | coeff={coeff}")

        coeff_sym = sympy.sympify(coeff)
        if coeff_sym is sympy.nan or getattr(coeff_sym, "is_infinite", False):
            has_special = True
            expansion_terms.append(sympy.Mul(coeff_sym, constituent, evaluate=False))
        elif coeff_sym != 0:
            expansion_terms.append(coeff_sym * constituent)

        terms.append((code, constituent, coeff_sym))
        constituents.append(constituent)
        coefficients.append(coeff_sym)

    if not expansion_terms:
        expansion = sympy.Integer(0)
    elif has_special:
        expansion = sympy.Add(*expansion_terms, evaluate=False)
    else:
        expansion = sympy.Add(*expansion_terms)

    return ExpansionResult(
        expr=expr,
        syms=sym_list,
        expansion=expansion,
        terms=terms,
        constituents=constituents,
        coefficients=coefficients,
    )


def BooleanExpansion(expr, syms, recreateSymbol: bool = False, verbose: bool = False):
    """Legacy 4-tuple wrapper: ``(expansion, byproducts, constituents, factors)``.

    Applies Form III interpretation (Ch. VI Prop. III & Theorem §11) for
    numerical coefficients:
    - ``1`` -> included
    - ``0`` -> excluded
    - ``0/0`` (``nan``) -> fresh ``IndefiniteBooleanSymbol``
    - any other number failing ``a*(1 - a) == 0`` (including ``oo``, ``zoo``,
      ``2``, ``-1``, ``-1/3``, etc.) -> appended to ``byproducts``
    Symbolic (non-numeric) coefficients are preserved directly in ``expansion``.
    """
    res = expand_boolean(expr, syms, recreate_symbols=recreateSymbol, verbose=verbose)

    expansion = sympy.Integer(0)
    byproducts: list[object] = []

    for _code, constituent, coeff in res.terms:
        coeff_sym = sympy.sympify(coeff)
        if coeff_sym is sympy.nan:
            expansion = expansion + IndefiniteBooleanSymbol(kind="indeterminate") * constituent
        elif coeff_sym.is_number:
            if getattr(coeff_sym, "is_infinite", False):
                byproducts.append(constituent)
            elif coeff_sym == 0:
                continue
            elif coeff_sym == 1:
                expansion = expansion + constituent
            else:
                # Boole's Theorem (Ch. VI §11): a*(1 - a) != 0 forces constituent = 0
                byproducts.append(constituent)
        else:
            expansion = expansion + coeff_sym * constituent

    return expansion, byproducts, res.constituents, res.coefficients
