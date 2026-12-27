# -*- coding: utf-8 -*-
"""Pure-Python, zero-dependency inline SVG renderer for SymPy / Boole AST trees.

Designed specifically for inspecting ``BooleanSymbol`` / ``IndefiniteBooleanSymbol``
expression trees directly inside Jupyter / VS Code notebook output cells — no
Graphviz, ``dot2tex``, or ``pdflatex`` required.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import sympy

from .symbols import BooleanSymbol, IndefiniteBooleanSymbol


@dataclass
class _TreeNode:
    label: str
    sublabel: str | None
    kind: str  # 'op', 'bool_pos', 'bool_neg', 'indef', 'special', 'num', 'sym'
    children: list[_TreeNode] = field(default_factory=list)
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0


_NODE_STYLES: dict[str, tuple[str, str, str]] = {
    # kind: (fill, stroke, text_color)
    "op": ("#EEF2FF", "#4F46E5", "#1E1B4B"),
    "bool_pos": ("#ECFDF5", "#059669", "#064E3B"),
    "bool_neg": ("#FEF2F2", "#DC2626", "#7F1D1D"),
    "indef": ("#FFFBEB", "#D97706", "#78350F"),
    "special": ("#FAF5FF", "#9333EA", "#581C87"),
    "num": ("#F1F5F9", "#64748B", "#0F172A"),
    "sym": ("#F0F9FF", "#0284C7", "#0C4A6E"),
}


class ExpressionSVG:
    """Jupyter-displayable SVG expression tree (implements ``_repr_svg_``)."""

    def __init__(self, svg: str, expr=None):
        self.svg = svg
        self.expr = expr

    def _repr_svg_(self) -> str:
        return self.svg

    def __str__(self) -> str:
        return self.svg

    def save(self, path: str | Path) -> Path:
        out = Path(path)
        out.write_text(self.svg, encoding="utf-8")
        return out


def _build_tree(expr, show_internal_name: bool = True) -> _TreeNode:
    node_expr = sympy.sympify(expr)

    if isinstance(node_expr, IndefiniteBooleanSymbol):
        label = f"~{node_expr._display_label}" if node_expr.negated else node_expr._display_label
        sub = node_expr.name if show_internal_name else None
        return _TreeNode(label=label, sublabel=sub, kind="indef")

    if isinstance(node_expr, BooleanSymbol):
        label = f"~{node_expr._display_label}" if node_expr.negated else node_expr._display_label
        sub = node_expr.name if show_internal_name else None
        kind = "bool_neg" if node_expr.negated else "bool_pos"
        return _TreeNode(label=label, sublabel=sub, kind=kind)

    if node_expr is sympy.nan or getattr(node_expr, "is_infinite", False):
        return _TreeNode(label=str(node_expr), sublabel=type(node_expr).__name__ if show_internal_name else None, kind="special")

    if node_expr.is_number:
        return _TreeNode(label=str(node_expr), sublabel=None, kind="num")

    if isinstance(node_expr, sympy.Symbol):
        return _TreeNode(label=node_expr.name, sublabel="sym" if show_internal_name else None, kind="sym")

    children = [_build_tree(arg, show_internal_name=show_internal_name) for arg in node_expr.args]
    op_label = node_expr.func.__name__
    return _TreeNode(label=op_label, sublabel=None, kind="op", children=children)


def _node_box_width(node: _TreeNode, min_width: float = 54.0, char_width: float = 7.4) -> float:
    text_len = max(len(node.label), len(node.sublabel) if node.sublabel else 0)
    return max(min_width, text_len * char_width + 20.0)


def _compute_layout(
    node: _TreeNode,
    depth: int,
    x_offset: float,
    h_gap: float,
    v_gap: float,
    node_height: float,
) -> float:
    box_w = _node_box_width(node)
    node.y = depth * (node_height + v_gap)

    if not node.children:
        node.width = box_w
        node.x = x_offset + box_w / 2.0
        return node.width

    cursor = x_offset
    child_centers: list[float] = []
    for idx, child in enumerate(node.children):
        cw = _compute_layout(child, depth + 1, cursor, h_gap, v_gap, node_height)
        child_centers.append(child.x)
        cursor += cw + (h_gap if idx < len(node.children) - 1 else 0.0)

    subtree_w = cursor - x_offset
    node.width = max(box_w, subtree_w)
    node.x = (child_centers[0] + child_centers[-1]) / 2.0
    if node.x - box_w / 2.0 < x_offset:
        node.x = x_offset + box_w / 2.0
    return node.width


def _collect_nodes(node: _TreeNode, out: list[_TreeNode]) -> None:
    out.append(node)
    for child in node.children:
        _collect_nodes(child, out)


def expression_to_svg(
    expr,
    show_internal_name: bool = True,
    title: str | None = None,
    h_gap: float = 18.0,
    v_gap: float = 42.0,
    node_height: float = 42.0,
    padding: float = 20.0,
    font_family: str = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
) -> ExpressionSVG:
    """Render a SymPy / ``BooleanSymbol`` expression tree as a standalone inline SVG.

    Returns an :class:`ExpressionSVG` that renders automatically in Jupyter and
    VS Code notebook output cells via ``_repr_svg_``.
    """
    root = _build_tree(expr, show_internal_name=show_internal_name)
    _compute_layout(root, depth=0, x_offset=0.0, h_gap=h_gap, v_gap=v_gap, node_height=node_height)

    nodes: list[_TreeNode] = []
    _collect_nodes(root, nodes)

    min_x = min(n.x - _node_box_width(n) / 2.0 for n in nodes)
    max_x = max(n.x + _node_box_width(n) / 2.0 for n in nodes)
    max_y = max(n.y + node_height for n in nodes)

    title_offset = 28.0 if title else 0.0
    total_w = (max_x - min_x) + 2.0 * padding
    total_h = max_y + 2.0 * padding + title_offset
    shift_x = padding - min_x
    shift_y = padding + title_offset

    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.1f}" height="{total_h:.1f}" '
        f'viewBox="0 0 {total_w:.1f} {total_h:.1f}">',
        '<rect x="0" y="0" width="100%" height="100%" fill="none"/>',
    ]

    if title:
        parts.append(
            f'<text x="{total_w / 2.0:.1f}" y="{padding + 12.0:.1f}" text-anchor="middle" '
            f'font-family="{escape(font_family)}" font-size="13" font-weight="600" fill="#1E293B">'
            f"{escape(title)}</text>"
        )

    # Edges first so nodes sit cleanly on top
    for node in nodes:
        x1 = node.x + shift_x
        y1 = node.y + shift_y + node_height
        for child in node.children:
            x2 = child.x + shift_x
            y2 = child.y + shift_y
            mid_y = (y1 + y2) / 2.0
            parts.append(
                f'<path d="M {x1:.1f} {y1:.1f} C {x1:.1f} {mid_y:.1f}, {x2:.1f} {mid_y:.1f}, '
                f'{x2:.1f} {y2:.1f}" fill="none" stroke="#94A3B8" stroke-width="1.5"/>'
            )

    # Nodes
    for node in nodes:
        bw = _node_box_width(node)
        cx = node.x + shift_x
        cy = node.y + shift_y
        fill, stroke, text_color = _NODE_STYLES[node.kind]
        parts.append(
            f'<rect x="{cx - bw / 2.0:.1f}" y="{cy:.1f}" width="{bw:.1f}" height="{node_height:.1f}" '
            f'rx="8" ry="8" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>'
        )
        if node.sublabel:
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + 17.5:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="13" font-weight="600" '
                f'fill="{text_color}">{escape(node.label)}</text>'
            )
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + 32.5:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="10" fill="#475569">'
                f"{escape(node.sublabel)}</text>"
            )
        else:
            parts.append(
                f'<text x="{cx:.1f}" y="{cy + node_height / 2.0 + 4.5:.1f}" text-anchor="middle" '
                f'font-family="{escape(font_family)}" font-size="13" font-weight="600" '
                f'fill="{text_color}">{escape(node.label)}</text>'
            )

    parts.append("</svg>")
    return ExpressionSVG("\n".join(parts), expr=expr)
