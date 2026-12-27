# -*- coding: utf-8 -*-
"""Cascaded one-variable-at-a-time Boole expansion (Ch. V Prop. I) with SVG trees.

Connects George Boole's single-variable expansion::

    f(x) = f(1) * x + f(0) * (1 - x)

to modern Shannon expansion, DPLL branching/pruning, and BDD variable ordering.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from html import escape

import sympy

from .ast_svg import ExpressionSVG
from .simplification import productSimplification
from .symbols import BooleanSymbol, boolean_subs_many, unique_basenames


@dataclass
class CascadeNode:
    """A node in a cascaded Boole / Shannon decision tree."""

    var: str | None
    expr: object
    high: CascadeNode | None = None  # var = 1 branch
    low: CascadeNode | None = None   # var = 0 branch
    label: str | None = None
    _x: float = 0.0
    _y: float = 0.0
    _width: float = 0.0

    @property
    def is_leaf(self) -> bool:
        return self.var is None


@dataclass
class CascadeResult:
    """Summary and tree produced by :func:`cascade_expand`."""

    root: CascadeNode
    expanded_expr: object
    steps: int              # number of decision (internal) nodes
    leaves: int             # number of terminal leaves
    variable_order: list[str]
    strategy: str
    mode: str
    is_satisfiable: bool | None
    witness: dict[str, int] | None


def _pick_variable(
    expr,
    remaining: list[str],
    strategy: str,
    choose_var: Callable[[object, list[str]], str] | None,
) -> str:
    if choose_var is not None:
        return choose_var(expr, remaining)

    if strategy == "fixed":
        return remaining[0]

    if strategy == "alphabetical":
        return sorted(remaining)[0]

    if strategy == "most_frequent":
        counts: Counter[str] = Counter()
        for sym in expr.atoms(BooleanSymbol):
            if sym._basename in remaining:
                counts[sym._basename] += 1
        # Deterministic tie-breaking via order in `remaining`
        return max(remaining, key=lambda b: (counts[b], -remaining.index(b)))

    if strategy == "shortest_term":
        # DPLL unit-clause intuition: pick a variable appearing in the smallest term
        terms = list(expr.args) if expr.is_Add else [expr]
        best_size: int | None = None
        best_candidates: list[str] = []
        for term in terms:
            bases = [b for b in unique_basenames(term) if b in remaining]
            if not bases:
                continue
            if best_size is None or len(bases) < best_size:
                best_size = len(bases)
                best_candidates = bases
        if best_candidates:
            # Break ties by frequency across the whole expression
            counts = Counter(
                s._basename for s in expr.atoms(BooleanSymbol) if s._basename in best_candidates
            )
            return max(best_candidates, key=lambda b: (counts[b], -remaining.index(b)))
        return remaining[0]

    raise ValueError(
        f"Unknown strategy {strategy!r}; expected 'fixed', 'alphabetical', "
        "'most_frequent', or 'shortest_term'"
    )


def _simplify_branch(expr, mode: str):
    """Simplify a cofactor expression after substituting one variable."""
    s = productSimplification(expr)
    if mode == "algebraic":
        return s

    if mode == "sat":
        # In inclusive Boolean OR / SAT mode, check if a sum of non-negative terms
        # already contains a strictly positive constant (e.g. `1 + a*b -> 1`).
        if s.is_number:
            if s is sympy.nan or getattr(s, "is_infinite", False):
                return s
            return sympy.Integer(1) if s != 0 else sympy.Integer(0)
        if s.is_Add:
            const_val = sympy.Integer(0)
            has_pos_const = False
            all_nonneg = True
            for arg in s.args:
                if arg.is_number:
                    if arg.is_real and arg > 0:
                        has_pos_const = True
                        const_val += arg
                    elif arg.is_real and arg < 0:
                        all_nonneg = False
                else:
                    # Check sign of numeric coefficient of term
                    coeff = arg.as_coeff_Mul()[0]
                    if not (coeff.is_real and coeff >= 0):
                        all_nonneg = False
            if has_pos_const and all_nonneg:
                return sympy.Integer(1)
        return s

    raise ValueError(f"Unknown mode {mode!r}; expected 'algebraic' or 'sat'")


def _simplify_rational_branch(num, den, mode: str):
    """Simplify numerator and denominator separately to preserve Boole ``0/0``.

    In Boole's algebra (Ch. VI §9, book p. 65), ``0 / y`` must NOT collapse to
    ``0`` while ``y`` can still take the value ``0`` (which yields ``0/0 = nan``).
    """
    n_s = _simplify_branch(num, mode=mode)
    d_s = _simplify_branch(den, mode=mode)
    if n_s.is_number and d_s.is_number:
        if d_s == 0:
            return sympy.nan if n_s == 0 else sympy.zoo
        return n_s / d_s
    if d_s == 1:
        return n_s
    if d_s == 0:
        return sympy.nan if n_s == 0 else sympy.zoo
    return sympy.Mul(n_s, sympy.Pow(d_s, -1, evaluate=False), evaluate=False)


def _is_terminal(expr, remaining: list[str]) -> bool:
    if expr.is_number:
        return True
    if not remaining:
        return True
    present = set(unique_basenames(expr))
    return not any(b in present for b in remaining)


def cascade_expand(
    expr,
    syms=None,
    *,
    strategy: str = "fixed",
    choose_var: Callable[[object, list[str]], str] | None = None,
    mode: str = "algebraic",
    stop_on_sat: bool = False,
) -> CascadeResult:
    """Recursively expand ``expr`` one variable at a time (Boole Ch. V Prop. I).

    Parameters
    ----------
    expr : sympy.Expr
        Boolean expression to expand.
    syms : iterable[BooleanSymbol | str] | None
        Candidate variables to expand over (defaults to all basenames in ``expr``).
    strategy : {'fixed', 'alphabetical', 'most_frequent', 'shortest_term'}
        Heuristic used to select the next branching variable.
    choose_var : callable | None
        Optional custom selector ``choose_var(expr, remaining_basenames) -> str``.
    mode : {'algebraic', 'sat'}
        - ``'algebraic'`` (default): strict Boole arithmetic (preserves ``2``,
          ``-1``, ``nan``, ``zoo``).
        - ``'sat'``: inclusive Boolean OR / SAT simplification (a non-negative
          sum containing a positive constant short-circuits to ``1``).
    stop_on_sat : bool, default False
        If True, behave like a DPLL decision procedure: stop exploring as soon
        as a branch reaches a nonzero constant (recording the partial ``witness``).
    """
    start_expr = _simplify_branch(sympy.sympify(expr), mode=mode)
    if syms is None:
        initial_order = unique_basenames(start_expr)
    else:
        seen: set[str] = set()
        initial_order = []
        for s in syms:
            name = s._basename if isinstance(s, BooleanSymbol) else str(s)
            if name not in seen:
                seen.add(name)
                initial_order.append(name)

    steps = 0
    leaves = 0
    chosen_order: list[str] = []
    witness: dict[str, int] | None = None
    found_sat = False

    def _sub_and_simplify(cur_expr, var: str, val: int):
        if mode == "algebraic":
            num, den = sympy.fraction(cur_expr)
            if den != 1:
                n_val = boolean_subs_many(num, {var: val})
                d_val = boolean_subs_many(den, {var: val})
                return _simplify_rational_branch(n_val, d_val, mode=mode)
        return _simplify_branch(boolean_subs_many(cur_expr, {var: val}), mode=mode)

    def _build(cur_expr, remaining: list[str], assignment: dict[str, int]) -> tuple[CascadeNode, object]:
        nonlocal steps, leaves, witness, found_sat

        # Drop variables no longer appearing in the simplified expression
        present = set(unique_basenames(cur_expr))
        active = [b for b in remaining if b in present]

        if _is_terminal(cur_expr, active):
            leaves += 1
            if cur_expr.is_number and cur_expr != 0:
                if not found_sat:
                    found_sat = True
                    witness = dict(assignment)
            return CascadeNode(var=None, expr=cur_expr), cur_expr

        var = _pick_variable(cur_expr, active, strategy=strategy, choose_var=choose_var)
        if var not in chosen_order:
            chosen_order.append(var)
        steps += 1
        rest = [b for b in active if b != var]

        # Branch var = 1
        hi_expr = _sub_and_simplify(cur_expr, var, 1)
        hi_assign = dict(assignment)
        hi_assign[var] = 1
        hi_node, hi_res = _build(hi_expr, rest, hi_assign)

        # Short-circuit if DPLL-style SAT witness already found
        if stop_on_sat and found_sat:
            lo_node = CascadeNode(var=None, expr=sympy.Symbol("skipped"), label="skipped")
            leaves += 1
            sym_pos = BooleanSymbol(var, negate=False)
            combined = hi_res * sym_pos
            return CascadeNode(var=var, expr=cur_expr, high=hi_node, low=lo_node), combined

        # Branch var = 0
        lo_expr = _sub_and_simplify(cur_expr, var, 0)
        lo_assign = dict(assignment)
        lo_assign[var] = 0
        lo_node, lo_res = _build(lo_expr, rest, lo_assign)

        # Combine into compact Boole form: var * hi_res + (~var) * lo_res
        sym_pos = BooleanSymbol(var, negate=False)
        sym_neg = sym_pos.complement(instance=sym_pos.index)

        if hi_res == 0 and lo_res == 0:
            combined = sympy.Integer(0)
        elif hi_res == lo_res:
            # Redundant decision node (Shannon / ROBDD reduction rule)
            combined = hi_res
        elif hi_res == 0:
            combined = sym_neg * lo_res
        elif lo_res == 0:
            combined = sym_pos * hi_res
        else:
            t_hi = sympy.Mul(hi_res, sym_pos, evaluate=False) if (
                hi_res is sympy.nan or getattr(hi_res, "is_infinite", False)
            ) else hi_res * sym_pos
            t_lo = sympy.Mul(lo_res, sym_neg, evaluate=False) if (
                lo_res is sympy.nan or getattr(lo_res, "is_infinite", False)
            ) else lo_res * sym_neg
            has_spec = (
                hi_res is sympy.nan
                or lo_res is sympy.nan
                or getattr(hi_res, "is_infinite", False)
                or getattr(lo_res, "is_infinite", False)
            )
            combined = sympy.Add(t_hi, t_lo, evaluate=False) if has_spec else t_hi + t_lo

        return CascadeNode(var=var, expr=cur_expr, high=hi_node, low=lo_node), combined

    root, expanded = _build(start_expr, initial_order, {})
    return CascadeResult(
        root=root,
        expanded_expr=expanded,
        steps=steps,
        leaves=leaves,
        variable_order=chosen_order,
        strategy="custom" if choose_var is not None else strategy,
        mode=mode,
        is_satisfiable=found_sat if (stop_on_sat or start_expr.is_number or leaves > 0) else None,
        witness=witness,
    )


def compare_cascade_strategies(
    expr,
    syms=None,
    *,
    mode: str = "algebraic",
    strategies: tuple[str, ...] = ("fixed", "alphabetical", "most_frequent", "shortest_term"),
) -> list[dict[str, object]]:
    """Compare full ``2**n`` expansion against multiple cascade heuristics."""
    s_expr = sympy.sympify(expr)
    all_vars = (
        [s._basename if isinstance(s, BooleanSymbol) else str(s) for s in syms]
        if syms is not None
        else unique_basenames(s_expr)
    )
    n = len(all_vars)
    rows: list[dict[str, object]] = [
        {
            "strategy": "full 2^n expansion",
            "steps": 2**n - 1 if n > 0 else 0,
            "leaves": 2**n,
            "order": ", ".join(all_vars),
            "compact_form": "(all constituents)",
        }
    ]
    for strat in strategies:
        res = cascade_expand(s_expr, syms=syms, strategy=strat, mode=mode)
        rows.append(
            {
                "strategy": strat,
                "steps": res.steps,
                "leaves": res.leaves,
                "order": ", ".join(res.variable_order),
                "compact_form": str(res.expanded_expr),
            }
        )
    return rows


# ---------------------------------------------------------------------------
# Pure-Python inline SVG renderer for CascadeResult decision trees
# ---------------------------------------------------------------------------

def _node_label_and_style(node: CascadeNode) -> tuple[str, str | None, tuple[str, str, str]]:
    if not node.is_leaf:
        sub = str(node.expr)
        if len(sub) > 22:
            sub = sub[:19] + "..."
        return node.var, sub, ("#EEF2FF", "#4F46E5", "#1E1B4B")

    if node.label == "skipped":
        return "skip", None, ("#F8FAFC", "#CBD5E1", "#64748B")
    if node.expr == 0:
        return "0", None, ("#F1F5F9", "#94A3B8", "#334155")
    if node.expr == 1:
        return "1", "SAT", ("#ECFDF5", "#059669", "#064E3B")
    if node.expr is sympy.nan or getattr(node.expr, "is_infinite", False):
        return str(node.expr), type(node.expr).__name__, ("#FAF5FF", "#9333EA", "#581C87")
    return str(node.expr), None, ("#FFFBEB", "#D97706", "#78350F")


def _box_width(node: CascadeNode, show_expr: bool) -> float:
    title, sub, _ = _node_label_and_style(node)
    text_len = max(len(title), len(sub) if (sub and show_expr) else 0)
    return max(52.0 if node.is_leaf else 76.0, text_len * 7.2 + 20.0)


def _layout(
    node: CascadeNode,
    depth: int,
    x_offset: float,
    h_gap: float,
    v_gap: float,
    node_h: float,
    show_expr: bool,
) -> float:
    bw = _box_width(node, show_expr)
    node._y = depth * (node_h + v_gap)

    if node.is_leaf:
        node._width = bw
        node._x = x_offset + bw / 2.0
        return node._width

    cursor = x_offset
    children = [c for c in (node.low, node.high) if c is not None]
    centers: list[float] = []
    for idx, child in enumerate(children):
        cw = _layout(child, depth + 1, cursor, h_gap, v_gap, node_h, show_expr)
        centers.append(child._x)
        cursor += cw + (h_gap if idx < len(children) - 1 else 0.0)

    subtree_w = cursor - x_offset
    node._width = max(bw, subtree_w)
    node._x = (centers[0] + centers[-1]) / 2.0
    if node._x - bw / 2.0 < x_offset:
        node._x = x_offset + bw / 2.0
    return node._width


def _collect(node: CascadeNode, out: list[CascadeNode]) -> None:
    out.append(node)
    if node.low is not None:
        _collect(node.low, out)
    if node.high is not None:
        _collect(node.high, out)


def cascade_to_svg(
    result: CascadeResult,
    *,
    title: str | None = None,
    show_expr: bool = True,
    h_gap: float = 24.0,
    v_gap: float = 52.0,
    node_h: float = 42.0,
    padding: float = 22.0,
    font_family: str = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
) -> ExpressionSVG:
    """Render a :class:`CascadeResult` decision tree as a standalone inline SVG.

    - Solid **green** edge labeled ``1``: branch where ``var = 1``.
    - Dashed **red** edge labeled ``0``: branch where ``var = 0``.
    """
    root = result.root
    _layout(root, depth=0, x_offset=0.0, h_gap=h_gap, v_gap=v_gap, node_h=node_h, show_expr=show_expr)

    nodes: list[CascadeNode] = []
    _collect(root, nodes)

    min_x = min(n._x - _box_width(n, show_expr) / 2.0 for n in nodes)
    max_x = max(n._x + _box_width(n, show_expr) / 2.0 for n in nodes)
    max_y = max(n._y + node_h for n in nodes)

    subtitle = f"strategy={result.strategy} | mode={result.mode} | steps={result.steps} | leaves={result.leaves}"
    header_h = 46.0 if title else 24.0
    total_w = max((max_x - min_x) + 2.0 * padding, len(subtitle) * 6.8 + 2.0 * padding)
    total_h = max_y + 2.0 * padding + header_h

    # Center tree horizontally if subtitle is wider than tree
    tree_w = max_x - min_x
    shift_x = (total_w - tree_w) / 2.0 - min_x
    shift_y = padding + header_h

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.1f}" height="{total_h:.1f}" '
        f'viewBox="0 0 {total_w:.1f} {total_h:.1f}">',
        '<rect x="0" y="0" width="100%" height="100%" fill="none"/>',
    ]

    if title:
        parts.append(
            f'<text x="{total_w / 2.0:.1f}" y="{padding + 12.0:.1f}" text-anchor="middle" '
            f'font-family="{escape(font_family)}" font-size="13.5" font-weight="700" fill="#0F172A">'
            f"{escape(title)}</text>"
        )
        parts.append(
            f'<text x="{total_w / 2.0:.1f}" y="{padding + 30.0:.1f}" text-anchor="middle" '
            f'font-family="{escape(font_family)}" font-size="10.5" fill="#475569">'
            f"{escape(subtitle)}</text>"
        )
    else:
        parts.append(
            f'<text x="{total_w / 2.0:.1f}" y="{padding + 11.0:.1f}" text-anchor="middle" '
            f'font-family="{escape(font_family)}" font-size="10.5" fill="#475569">'
            f"{escape(subtitle)}</text>"
        )

    # Edges
    for node in nodes:
        if node.is_leaf:
            continue
        x1 = node._x + shift_x
        y1 = node._y + shift_y + node_h
        for child, val, stroke, dash, lx_off in (
            (node.low, "0", "#DC2626", ' stroke-dasharray="5,3"', -14.0),
            (node.high, "1", "#059669", "", 14.0),
        ):
            if child is None:
                continue
            x2 = child._x + shift_x
            y2 = child._y + shift_y
            mid_y = (y1 + y2) / 2.0
            parts.append(
                f'<path d="M {x1:.1f} {y1:.1f} C {x1:.1f} {mid_y:.1f}, {x2:.1f} {mid_y:.1f}, '
                f'{x2:.1f} {y2:.1f}" fill="none" stroke="{stroke}" stroke-width="1.6"{dash}/>'
            )
            lx = (x1 + x2) / 2.0 + lx_off * 0.55
            ly = (y1 + y2) / 2.0 + 3.0
            parts.append(
                f'<rect x="{lx - 8:.1f}" y="{ly - 10:.1f}" width="16" height="14" rx="4" '
                f'fill="#FFFFFF" stroke="{stroke}" stroke-width="1"/>'
            )
            parts.append(
                f'<text x="{lx:.1f}" y="{ly + 1:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="10" font-weight="700" '
                f'fill="{stroke}">{val}</text>'
            )

    # Nodes
    for node in nodes:
        bw = _box_width(node, show_expr)
        cx = node._x + shift_x
        cy = node._y + shift_y
        label, sub, (fill, stroke, text_color) = _node_label_and_style(node)
        rx = 20.0 if node.is_leaf else 9.0
        parts.append(
            f'<rect x="{cx - bw / 2.0:.1f}" y="{cy:.1f}" width="{bw:.1f}" height="{node_h:.1f}" '
            f'rx="{rx:.1f}" ry="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>'
        )
        if sub and show_expr:
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + 17.0:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="13" font-weight="700" '
                f'fill="{text_color}">{escape(label)}</text>'
            )
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + 32.0:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="9.5" fill="#475569">'
                f"{escape(sub)}</text>"
            )
        else:
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + node_h / 2.0 + 4.5:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="13" font-weight="700" '
                f'fill="{text_color}">{escape(label)}</text>'
            )

    parts.append("</svg>")
    return ExpressionSVG("\n".join(parts), expr=result.expanded_expr)
