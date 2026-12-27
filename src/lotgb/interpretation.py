# -*- coding: utf-8 -*-
"""Interpretation of logical equations and direct Boole solving (Ch. VI)."""

from __future__ import annotations

from dataclasses import dataclass

import sympy

from .expansion import expand_boolean
from .simplification import productSimplification
from .symbols import (
    BooleanSymbol,
    BooleanSubs,
    IndefiniteBooleanSymbol,
    recreateSymbols,
)


@dataclass
class ZeroInterpretation:
    """Form I interpretation of ``V = 0`` (Ch. VI Prop. II, book p. 61).

    Every constituent whose coefficient does not vanish must equal ``0``.
    """

    zero_constituents: list[object]
    nonzero_constituents: list[object]
    terms: list[tuple[list[int], object, object]]


@dataclass
class OneInterpretation:
    """Form II interpretation of ``V = 1`` (Ch. VI §7, book p. 63).

    Constituents with coefficient ``1`` form a disjunctive affirmation.
    """

    affirmation_constituents: list[object]
    zero_constituents: list[object]
    terms: list[tuple[list[int], object, object]]


@dataclass
class SolutionInterpretation:
    """Form III interpretation of ``w = V`` (Ch. VI Prop. III & Theorem §11).

    - ``1`` -> ``included`` (all of the constituent class)
    - ``0`` -> ``excluded`` (none of the constituent class)
    - ``0/0`` (``nan``) -> ``indefinite`` (some, none, or all; paired with a fresh
      ``IndefiniteBooleanSymbol``)
    - any other coefficient failing ``a*(1 - a) == 0`` (including ``oo``, ``zoo``,
      ``2``, ``-1``, ``-1/3``, ...) -> ``constraints`` (constituent ``= 0``)
    """

    included: list[object]
    excluded: list[object]
    indefinite: list[object]
    constraints: list[object]
    indefinite_symbols: list[IndefiniteBooleanSymbol]
    expression: object
    terms: list[tuple[list[int], object, object]]


def _satisfies_duality(coeff) -> bool:
    """Return True iff numerical ``coeff`` satisfies ``a * (1 - a) == 0``."""
    c = sympy.sympify(coeff)
    if c is sympy.nan or getattr(c, "is_infinite", False):
        return False
    return sympy.simplify(c * (sympy.Integer(1) - c)) == 0


def interpret_eq_zero(expr, syms, recreate_symbols: bool = False) -> ZeroInterpretation:
    """Interpret ``expr = 0`` via Form I (Ch. VI Prop. II, book p. 61)."""
    res = expand_boolean(expr, syms, recreate_symbols=recreate_symbols)
    zero_c: list[object] = []
    nonzero_c: list[object] = []
    for _code, constituent, coeff in res.terms:
        if sympy.simplify(coeff) != 0:
            zero_c.append(constituent)
        else:
            nonzero_c.append(constituent)
    return ZeroInterpretation(
        zero_constituents=zero_c,
        nonzero_constituents=nonzero_c,
        terms=res.terms,
    )


def interpret_eq_one(expr, syms, recreate_symbols: bool = False) -> OneInterpretation:
    """Interpret ``expr = 1`` via Form II (Ch. VI §7, book p. 63)."""
    res = expand_boolean(expr, syms, recreate_symbols=recreate_symbols)
    affirm_c: list[object] = []
    zero_c: list[object] = []
    for _code, constituent, coeff in res.terms:
        if sympy.simplify(coeff) == 1:
            affirm_c.append(constituent)
        else:
            zero_c.append(constituent)
    return OneInterpretation(
        affirmation_constituents=affirm_c,
        zero_constituents=zero_c,
        terms=res.terms,
    )


def interpret_solution(
    expr,
    syms,
    recreate_symbols: bool = False,
    verbose: bool = False,
) -> SolutionInterpretation:
    """Interpret the RHS ``V`` of ``w = V`` via Form III (Ch. VI Prop. III & §11)."""
    res = expand_boolean(expr, syms, recreate_symbols=recreate_symbols, verbose=verbose)
    included: list[object] = []
    excluded: list[object] = []
    indefinite: list[object] = []
    constraints: list[object] = []
    indef_syms: list[IndefiniteBooleanSymbol] = []
    expression = sympy.Integer(0)

    for _code, constituent, coeff in res.terms:
        c = sympy.sympify(coeff)
        if c is sympy.nan:
            v = IndefiniteBooleanSymbol(kind="indeterminate")
            indefinite.append(constituent)
            indef_syms.append(v)
            expression = expression + v * constituent
        elif c.is_number:
            if getattr(c, "is_infinite", False):
                constraints.append(constituent)
            elif c == 0:
                excluded.append(constituent)
            elif c == 1:
                included.append(constituent)
                expression = expression + constituent
            elif not _satisfies_duality(c):
                constraints.append(constituent)
            else:
                included.append(constituent)
                expression = expression + constituent
        else:
            # Symbolic coefficient (not fully expanded over all symbols yet)
            expression = expression + c * constituent

    return SolutionInterpretation(
        included=included,
        excluded=excluded,
        indefinite=indefinite,
        constraints=constraints,
        indefinite_symbols=indef_syms,
        expression=expression,
        terms=res.terms,
    )


def solve_for(expr, sym, rhs=0, simplify_parts: bool = True):
    """Solve ``expr = rhs`` for class symbol ``sym`` using Boole's formula (Ch. VI §9).

    Expanding ``V = expr - rhs`` with respect to ``w = sym`` yields::

        E * w + E' * (1 - w) = 0   =>   w = E' / (E' - E)

    where ``E = V|_{w=1}`` and ``E' = V|_{w=0}``. Common symbolic factors between
    numerator and denominator are **never** cancelled (Ch. VI §9, book p. 65).
    """
    v_expr = sympy.sympify(expr) - sympy.sympify(rhs)
    e_one = BooleanSubs(v_expr, sym, 1)
    e_zero = BooleanSubs(v_expr, sym, 0)

    if simplify_parts:
        e_one = productSimplification(e_one)
        e_zero = productSimplification(e_zero)

    num = e_zero
    den = e_zero - e_one
    if simplify_parts:
        den = productSimplification(den)

    # Boole Ch. VI §9 (book p. 65): constant factor -1 may be cancelled from both sides.
    if getattr(num, "could_extract_minus_sign", lambda: False)() and getattr(
        den, "could_extract_minus_sign", lambda: False
    )():
        num = -num
        den = -den

    # Ensure numerator and denominator never share SymPy symbol instances so
    # Boole fractions such as x / x are never prematurely cancelled to 1.
    num = recreateSymbols(num)
    den = recreateSymbols(den)

    if den == 0:
        if num == 0:
            return sympy.nan
        return sympy.zoo
    if num == 0:
        return sympy.Integer(0) / den

    return sympy.Mul(num, sympy.Pow(den, -1, evaluate=False), evaluate=False)


def solveExpressionForSymbol(expr, sym, rhs=0, verbose: bool = False):
    """Legacy wrapper returning ``(equation, {sym: solution})`` using ``solve_for``."""
    v_expr = sympy.sympify(expr) - sympy.sympify(rhs)
    target = sym if isinstance(sym, BooleanSymbol) else BooleanSymbol(sym)
    sol = solve_for(v_expr, target, rhs=0)
    if verbose:
        print(f"Equation: {v_expr}")
        print(f"Solution ({target}): {sol}")
    return v_expr, {target: sol}


def solveExpressionForSymbol_(expr, sym, rhs=0, verbose: bool = False):
    """Legacy wrapper returning only the solution expression for ``sym``."""
    _eq, sol_dict = solveExpressionForSymbol(expr, sym, rhs=rhs, verbose=verbose)
    return next(iter(sol_dict.values()))
