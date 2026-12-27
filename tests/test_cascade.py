import pytest
import sympy

from lotgb import (
    BooleanSubs,
    BooleanSymbol,
    boolean_subs_many,
    cascade_expand,
    cascade_to_svg,
    compare_cascade_strategies,
)


@pytest.fixture(autouse=True)
def reset_symbols():
    BooleanSymbol.reset()


def test_cascade_algebraic_matches_truth_table_clean_beasts():
    x = lambda: BooleanSymbol("x")
    y = lambda: BooleanSymbol("y")
    z = lambda: BooleanSymbol("z")
    expr = x() - y() * z()

    res = cascade_expand(expr, [x(), y(), z()], strategy="fixed", mode="algebraic")
    for xv in (0, 1):
        for yv in (0, 1):
            for zv in (0, 1):
                orig = boolean_subs_many(expr, {"x": xv, "y": yv, "z": zv})
                casc = boolean_subs_many(res.expanded_expr, {"x": xv, "y": yv, "z": zv})
                assert orig == casc


def test_cascade_sat_heuristic_beats_fixed_order():
    # d OR (a AND b AND (c OR (d AND NOT a)))
    S = BooleanSymbol
    a, b, c, d = S("a"), S("b"), S("c"), S("d")
    expr = d + a * b * (c + d * S("a", negate=True))

    fixed = cascade_expand(expr, [a, b, c, d], strategy="fixed", mode="sat")
    smart = cascade_expand(expr, [a, b, c, d], strategy="shortest_term", mode="sat")

    assert fixed.is_satisfiable is True
    assert smart.is_satisfiable is True
    assert smart.variable_order[0] == "d"
    assert smart.steps < fixed.steps
    assert smart.leaves < fixed.leaves
    assert smart.steps == 4  # d=1 -> 1; d=0 -> a -> b -> c -> 1
    assert smart.leaves == 5


def test_cascade_stop_on_sat_short_circuits_immediately():
    S = BooleanSymbol
    a, b, c, d = S("a"), S("b"), S("c"), S("d")
    expr = d + a * b * (c + d * S("a", negate=True))

    res = cascade_expand(expr, [a, b, c, d], strategy="shortest_term", mode="sat", stop_on_sat=True)
    assert res.is_satisfiable is True
    assert res.witness == {"d": 1}
    assert res.steps == 1


def test_cascade_svg_and_compare_strategies(tmp_path):
    S = BooleanSymbol
    a, b, c, d = S("a"), S("b"), S("c"), S("d")
    expr = d + a * b * (c + d * S("a", negate=True))

    res = cascade_expand(expr, [a, b, c, d], strategy="shortest_term", mode="sat")
    svg_obj = cascade_to_svg(res, title="SAT Cascade")
    svg_text = svg_obj._repr_svg_()

    assert svg_text.startswith("<svg ")
    assert "</svg>" in svg_text
    assert "SAT Cascade" in svg_text
    assert "shortest_term" in svg_text

    out = tmp_path / "cascade.svg"
    svg_obj.save(out)
    assert out.exists()

    rows = compare_cascade_strategies(expr, [a, b, c, d], mode="sat")
    assert rows[0]["strategy"] == "full 2^n expansion"
    assert rows[0]["leaves"] == 16
    assert any(r["strategy"] == "shortest_term" and r["leaves"] < 16 for r in rows)


def test_cascade_preserves_nan_and_zoo_in_algebraic_mode():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    res = cascade_expand(x / y, [x, y], mode="algebraic")
    assert res.expanded_expr.has(sympy.nan)
    assert res.expanded_expr.has(sympy.zoo)
