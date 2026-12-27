# -*- coding: utf-8 -*-
"""syncLOT — Python implementation of George Boole's *Laws of Thought* (1854)."""

from .abbreviation import (
    abbreviate_elim_product,
    abbreviate_sum,
    deduce_compound_class,
)
from .ast_svg import ExpressionSVG, expression_to_svg
from .cascade import (
    CascadeNode,
    CascadeResult,
    cascade_expand,
    cascade_to_svg,
    compare_cascade_strategies,
)
from .elimination import eliminate
from .expansion import BooleanExpansion, ExpansionResult, expand_boolean, traverseNCube
from .html_utils import BooleanExpansionToHTMLTable
from .interpretation import (
    OneInterpretation,
    SolutionInterpretation,
    ZeroInterpretation,
    interpret_eq_one,
    interpret_eq_zero,
    interpret_solution,
    solveExpressionForSymbol,
    solveExpressionForSymbol_,
    solve_for,
)
from .reduction import reduce_system
from .simplification import productSimplification, simplifyProduct
from .symbols import (
    AllSymbols,
    BooleanClassSelector,
    BooleanSubs,
    BooleanSymbol,
    IndefiniteBooleanSymbol,
    UnifySymbols,
    boolean_subs_many,
    recreateSymbols,
    unique_basenames,
)

__version__ = "0.2.0"

__all__ = [
    # Symbols (Ch. II, IV)
    "BooleanSymbol",
    "IndefiniteBooleanSymbol",
    "BooleanClassSelector",
    "AllSymbols",
    "unique_basenames",
    "BooleanSubs",
    "boolean_subs_many",
    "UnifySymbols",
    "recreateSymbols",
    # Simplification (Ch. II)
    "simplifyProduct",
    "productSimplification",
    # Expansion (Ch. V)
    "traverseNCube",
    "ExpansionResult",
    "expand_boolean",
    "BooleanExpansion",
    # Interpretation & solving (Ch. VI)
    "ZeroInterpretation",
    "OneInterpretation",
    "SolutionInterpretation",
    "interpret_eq_zero",
    "interpret_eq_one",
    "interpret_solution",
    "solve_for",
    "solveExpressionForSymbol",
    "solveExpressionForSymbol_",
    # Elimination (Ch. VII)
    "eliminate",
    # Reduction (Ch. VIII)
    "reduce_system",
    # Abbreviation & compound deduction (Ch. IX)
    "abbreviate_sum",
    "abbreviate_elim_product",
    "deduce_compound_class",
    # Display helpers
    "BooleanExpansionToHTMLTable",
    "ExpressionSVG",
    "expression_to_svg",
    # Cascade expansion (Ch. V Prop. I / SAT decision trees)
    "CascadeNode",
    "CascadeResult",
    "cascade_expand",
    "cascade_to_svg",
    "compare_cascade_strategies",
]
