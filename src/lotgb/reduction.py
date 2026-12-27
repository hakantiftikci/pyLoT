# -*- coding: utf-8 -*-
"""Reduction of systems of logical equations to a single equation (Ch. VIII)."""

from __future__ import annotations

import sympy

from .simplification import productSimplification


def reduce_system(
    equations,
    method: str = "squares",
    simplify: bool = True,
):
    """Reduce a system ``V_1 = 0, V_2 = 0, ...`` to one equivalent equation ``V = 0``.

    Methods
    -------
    ``'squares'`` (default, Ch. VIII Prop. III, book p. 92)
        Forms ``V_1**2 + V_2**2 + ... = 0``. No arbitrary constants needed.
    ``'constants'`` (Ch. VIII Prop. I, book p. 88)
        Forms ``V_1 + c_1*V_2 + c_2*V_3 + ... = 0`` using ordinary SymPy constants.
    """
    eqs = [sympy.sympify(eq) for eq in equations]
    if not eqs:
        return sympy.Integer(0)

    if method == "squares":
        combined = sympy.Integer(0)
        for eq in eqs:
            term = eq ** 2
            if simplify:
                term = productSimplification(term)
            combined = combined + term
        return productSimplification(combined) if simplify else combined

    if method == "constants":
        combined = eqs[0]
        for idx, eq in enumerate(eqs[1:], start=1):
            c = sympy.Symbol(f"c_{idx}")
            combined = combined + c * eq
        return productSimplification(combined) if simplify else combined

    raise ValueError(f"Unknown reduction method {method!r}; expected 'squares' or 'constants'")
