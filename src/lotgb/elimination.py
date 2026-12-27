# -*- coding: utf-8 -*-
"""Elimination of middle terms (Boole, Laws of Thought, Ch. VII Prop. I)."""

from __future__ import annotations

import sympy

from .simplification import productSimplification
from .symbols import BooleanSubs


def eliminate(expr, syms, simplify: bool = True):
    """Eliminate one or more logical symbols from ``expr = 0`` (Ch. VII Prop. I).

    For a single symbol ``x``, Boole proves (book pp. 75–78) that eliminating ``x``
    from ``f(x) = 0`` produces::

        f(1) * f(0) = 0

    For multiple symbols, applies the rule successively (equivalently multiplying
    all coefficients of the constituent expansion over ``syms``).
    """
    if not isinstance(syms, (list, tuple, set)):
        sym_list = [syms]
    else:
        sym_list = list(syms)

    result = sympy.sympify(expr)
    for sym in sym_list:
        f_one = BooleanSubs(result, sym, 1)
        f_zero = BooleanSubs(result, sym, 0)
        result = f_one * f_zero
        if simplify:
            result = productSimplification(result)
    return result
