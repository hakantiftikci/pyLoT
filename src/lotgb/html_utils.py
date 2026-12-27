# -*- coding: utf-8 -*-
"""HTML formatting helpers for Jupyter notebooks."""

from __future__ import annotations

import sympy


def _build_table(caption: str, rows: list[tuple[object, object]]) -> str:
    lines = [
        "<table>",
        f"<caption>{caption}</caption>",
        "<tr><th>factor</th><th>constituent</th></tr>",
    ]
    for factor, constituent in rows:
        lines.append(
            f"<tr><td>${sympy.latex(factor)}$</td>"
            f"<td>${sympy.latex(constituent)}$</td></tr>"
        )
    lines.append("</table>")
    return "\n".join(lines)


def BooleanExpansionToHTMLTable(constituents, factors, debug: bool = False):
    """Return ``(nonzero_html, zero_html, all_html)`` tables for expansion pairs."""
    nonzero_rows: list[tuple[object, object]] = []
    zero_rows: list[tuple[object, object]] = []
    all_rows: list[tuple[object, object]] = []

    for factor, constituent in zip(factors, constituents):
        if debug:
            print("-" * 25)
            print(factor, "<->", constituent)
        all_rows.append((factor, constituent))
        if factor != 0:
            nonzero_rows.append((factor, constituent))
        else:
            zero_rows.append((factor, constituent))

    return (
        _build_table("nonzero constituents", nonzero_rows),
        _build_table("zero constituents", zero_rows),
        _build_table("all constituents", all_rows),
    )
