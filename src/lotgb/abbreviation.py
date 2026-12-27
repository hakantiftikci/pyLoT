# -*- coding: utf-8 -*-
"""Methods of abbreviation and compound-class deduction (Ch. IX)."""

from __future__ import annotations

import sympy

from .expansion import expand_boolean
from .interpretation import solve_for
from .simplification import productSimplification
from .symbols import BooleanSymbol, unique_basenames


def _term_to_signature(term) -> tuple[sympy.Number, frozenset[tuple[str, bool]]]:
    """Extract ``(numeric_coeff, {(basename, negated), ...})`` from a monomial."""
    t = sympy.sympify(term)
    if t.is_number:
        return t, frozenset()
    if isinstance(t, BooleanSymbol):
        return sympy.Integer(1), frozenset({(t._basename, t.negated)})
    if t.is_Mul:
        coeff = sympy.Integer(1)
        factors: set[tuple[str, bool]] = set()
        for arg in t.args:
            if isinstance(arg, BooleanSymbol):
                factors.add((arg._basename, arg.negated))
            elif arg.is_number:
                coeff = coeff * arg
            else:
                raise ValueError(f"Term {term!r} is not a pure class term with numeric coefficient")
        return coeff, frozenset(factors)
    raise ValueError(f"Term {term!r} is not a pure class term with numeric coefficient")


def _rebuild_term(factors: frozenset[tuple[str, bool]]):
    if not factors:
        return sympy.Integer(1)
    result = sympy.Integer(1)
    for basename, negated in sorted(factors):
        result = result * BooleanSymbol(basename, negate=negated, instance=0)
    return result


def abbreviate_sum(expr):
    """Apply Ch. IX Prop. I (book p. 100) to a sum of positive class terms.

    In any equation ``V = 0`` where ``V`` is a sum of class terms with strictly
    positive numeric coefficients:
    1. Replace every positive coefficient with ``1``.
    2. Reject any term divisible by (i.e. containing all factors of) another term.
    """
    e = productSimplification(expr)
    if e == 0:
        return sympy.Integer(0)

    raw_terms = list(e.args) if e.is_Add else [e]
    factor_sets: list[frozenset[tuple[str, bool]]] = []
    for term in raw_terms:
        coeff, fset = _term_to_signature(term)
        if not coeff.is_real or coeff <= 0:
            raise ValueError(
                f"Ch. IX Prop. I requires strictly positive numeric coefficients, got {coeff} in {term!r}"
            )
        factor_sets.append(fset)

    # Sort smallest factor set first so absorbing terms come before absorbed terms
    factor_sets.sort(key=lambda fs: (len(fs), sorted(fs)))
    kept: list[frozenset[tuple[str, bool]]] = []
    for fset in factor_sets:
        if any(existing.issubset(fset) for existing in kept):
            continue
        kept.append(fset)

    result = sympy.Integer(0)
    for fset in kept:
        result = result + _rebuild_term(fset)
    return result


def abbreviate_elim_product(factors):
    """Apply Ch. IX Prop. II (book p. 101) to a product of positive-term sums.

    Pulls out terms common to (or divisible by a term in) another factor, adding
    them directly outside the remaining product. Returns ``pulled_sum + Mul(*reduced)``
    (equivalent in elimination equations ``... = 0``).
    """
    if len(factors) < 2:
        return factors[0] if factors else sympy.Integer(1)

    parsed: list[list[frozenset[tuple[str, bool]]]] = []
    for f in factors:
        simp = abbreviate_sum(f)
        terms = list(simp.args) if simp.is_Add else [simp]
        parsed.append([_term_to_signature(t)[1] for t in terms])

    # Pairwise reduction following Prop. II: reject terms in factor j divisible by any term in factor i
    pulled: list[frozenset[tuple[str, bool]]] = []
    changed = True
    while changed:
        changed = False
        for i in range(len(parsed)):
            for j in range(i + 1, len(parsed)):
                fi, fj = parsed[i], parsed[j]
                if not fi or not fj:
                    continue
                common = [t for t in fi if t in fj]
                if common:
                    for t in common:
                        fi.remove(t)
                        fj.remove(t)
                        pulled.append(t)
                    changed = True
                    continue
                div_j = [tj for tj in fj if any(ti.issubset(tj) for ti in fi)]
                if div_j:
                    for t in div_j:
                        fj.remove(t)
                        pulled.append(t)
                    changed = True
                    continue
                div_i = [ti for ti in fi if any(tj.issubset(ti) for tj in fj)]
                if div_i:
                    for t in div_i:
                        fi.remove(t)
                        pulled.append(t)
                    changed = True

    remaining_product = sympy.Integer(1)
    for term_list in parsed:
        if not term_list:
            remaining_product = sympy.Integer(0)
            break
        factor_sum = sympy.Integer(0)
        for fset in term_list:
            factor_sum = factor_sum + _rebuild_term(fset)
        remaining_product = remaining_product * factor_sum

    pulled_sum = sympy.Integer(0)
    for fset in pulled:
        pulled_sum = pulled_sum + _rebuild_term(fset)

    combined = pulled_sum + remaining_product
    return combined


def deduce_compound_class(equation, target_expr, elim_syms, simplify: bool = True):
    """Apply Ch. IX §8–9 General Problem (book pp. 108–110) directly.

    Given ``equation = 0`` and a compound class ``phi(x, y, ...) = target_expr``
    whose symbols ``elim_syms`` are to be eliminated, expands both in ``elim_syms``
    and forms::

        E * t + E' * (1 - t) = 0

    where ``E`` is the product of coefficients whose constituent has coefficient
    ``1`` in ``target_expr``, and ``E'`` multiplies the remaining coefficients.

    Returns ``(target_symbol, reduced_equation, solution_expr)``.
    """
    syms = list(elim_syms)
    eq_exp = expand_boolean(equation, syms)
    tgt_exp = expand_boolean(target_expr, syms)

    e_one = sympy.Integer(1)
    e_zero = sympy.Integer(1)

    for (_code_eq, _c_eq, coeff_eq), (_code_t, _c_t, coeff_t) in zip(
        eq_exp.terms, tgt_exp.terms
    ):
        t_val = sympy.simplify(coeff_t)
        if t_val == 1:
            e_one = e_one * coeff_eq
        elif t_val == 0:
            e_zero = e_zero * coeff_eq
        else:
            raise ValueError(
                f"Target expression {target_expr!r} is not a class term (got coefficient {t_val})"
            )

    if simplify:
        e_one = productSimplification(e_one)
        e_zero = productSimplification(e_zero)

    # Pick a fresh symbol name not already used in the equation
    used = set(unique_basenames(equation)) | set(unique_basenames(target_expr))
    t_name = "t_target" if "t" in used else "t"
    t_sym = BooleanSymbol(t_name, negate=False)
    reduced_eq = e_one * t_sym + e_zero * t_sym.complement(instance=t_sym.index)
    solution = solve_for(reduced_eq, t_sym, rhs=0)
    return t_sym, reduced_eq, solution
