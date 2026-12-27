import pytest
import sympy

from lotgb import (
    BooleanSubs,
    BooleanSymbol,
    abbreviate_elim_product,
    abbreviate_sum,
    deduce_compound_class,
    eliminate,
    expression_to_svg,
    interpret_eq_zero,
    interpret_solution,
    reduce_system,
    solve_for,
)


@pytest.fixture(autouse=True)
def reset_symbols():
    BooleanSymbol.reset()


def _sig_set(expr_list):
    sigs = set()
    for expr in expr_list:
        if expr == 1:
            sigs.add(frozenset())
        elif isinstance(expr, BooleanSymbol):
            sigs.add(frozenset({(expr._basename, expr.negated)}))
        elif expr.is_Mul:
            sigs.add(
                frozenset({(a._basename, a.negated) for a in expr.args if isinstance(a, BooleanSymbol)})
            )
    return sigs


def test_mortal_example_end_to_end():
    # Ch. VI §10 (book pp. 65–66): y*(1 - x) = 0  =>  x = y + v*(~y)
    y = lambda: BooleanSymbol("y")
    x = lambda: BooleanSymbol("x")
    eq = y() * (1 - x())
    rhs = solve_for(eq, x())
    sol = interpret_solution(rhs, [y()])

    assert _sig_set(sol.included) == {frozenset({("y", False)})}
    assert _sig_set(sol.indefinite) == {frozenset({("y", True)})}
    assert sol.excluded == []
    assert sol.constraints == []
    assert len(sol.indefinite_symbols) == 1


def test_clean_beasts_reverse_definition():
    # Ch. VI §8 (book p. 64): x = y*z  =>  z = xy + (1/0)x(~y) + 0(~x)y + (0/0)(~x)(~y)
    x = lambda: BooleanSymbol("x")
    y = lambda: BooleanSymbol("y")
    z = lambda: BooleanSymbol("z")
    eq = x() - y() * z()
    rhs = solve_for(eq, z())
    sol = interpret_solution(rhs, [x(), y()])

    assert _sig_set(sol.included) == {frozenset({("x", False), ("y", False)})}
    assert _sig_set(sol.excluded) == {frozenset({("x", True), ("y", False)})}
    assert _sig_set(sol.indefinite) == {frozenset({("x", True), ("y", True)})}
    assert _sig_set(sol.constraints) == {frozenset({("x", False), ("y", True)})}


def test_wealth_example_ch7_and_ch9():
    # Ch. VII §12 (book p. 80) & Ch. IX §7 Ex. 2 (book pp. 106–108)
    w = lambda: BooleanSymbol("w")
    s = lambda: BooleanSymbol("s")
    t = lambda: BooleanSymbol("t")
    p = lambda: BooleanSymbol("p")
    r = lambda: BooleanSymbol("r")

    e1 = w() - s() * t() * (p() + r() * BooleanSymbol("p", negate=True))

    # Eliminate r from E1 => w = stp + v*st(~p)
    e1_no_r = eliminate(e1, [r()])
    w_sol = solve_for(e1_no_r, w())
    sol_w = interpret_solution(w_sol, [s(), t(), p()])
    assert _sig_set(sol_w.included) == {
        frozenset({("s", False), ("t", False), ("p", False)})
    }
    assert _sig_set(sol_w.indefinite) == {
        frozenset({("s", False), ("t", False), ("p", True)})
    }
    assert sol_w.constraints == []

    # Ch. IX §7 Ex. 2: reduce E1=0, y=tp and deduce y=tp in terms of w, s, r
    y_sym, _red_eq, y_sol = deduce_compound_class(e1, t() * p(), [t(), p()])
    sol_y = interpret_solution(y_sol, [w(), s(), r()])
    assert _sig_set(sol_y.included) == {
        frozenset({("w", False), ("s", False), ("r", True)})  # ws(~r)
    }
    assert _sig_set(sol_y.indefinite) == {
        frozenset({("w", False), ("s", False), ("r", False)}),  # wsr
        frozenset({("w", True), ("s", True), ("r", False)}),    # (~w)(~s)r
        frozenset({("w", True), ("s", True), ("r", True)}),     # (~w)(~s)(~r)
    }
    assert _sig_set(sol_y.constraints) == {
        frozenset({("w", False), ("s", True), ("r", False)}),   # w(~s)r = 0
        frozenset({("w", False), ("s", True), ("r", True)}),    # w(~s)(~r) = 0
    }


def test_reduce_system_squares_and_constants():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    eq1 = x - y
    eq2 = x * y

    r_sq = reduce_system([eq1, eq2], method="squares")
    # Satisfied only when x=0, y=0
    assert BooleanSubs(BooleanSubs(r_sq, "x", 0), "y", 0) == 0
    assert BooleanSubs(BooleanSubs(r_sq, "x", 1), "y", 0) != 0
    assert BooleanSubs(BooleanSubs(r_sq, "x", 0), "y", 1) != 0
    assert BooleanSubs(BooleanSubs(r_sq, "x", 1), "y", 1) != 0

    r_c = reduce_system([eq1, eq2], method="constants")
    assert sympy.Symbol("c_1") in r_c.free_symbols


def test_abbreviate_sum_and_product():
    # Ch. IX Prop. I: 2*x + 3*x*y -> x
    x = lambda: BooleanSymbol("x")
    y = lambda: BooleanSymbol("y")
    z = lambda: BooleanSymbol("z")
    w = lambda: BooleanSymbol("w")
    t = lambda: BooleanSymbol("t")

    abbr = abbreviate_sum(2 * x() + 3 * x() * y())
    assert isinstance(abbr, BooleanSymbol) and abbr._basename == "x"

    # Ch. IX Prop. II: (x + y + z)(x + yw + t) -> x + yw + yt + zt (same zeros!)
    f1 = x() + y() + z()
    f2 = x() + y() * w() + t()
    reduced = abbreviate_elim_product([f1, f2])
    orig_z = interpret_eq_zero(f1 * f2, [x(), y(), z(), w(), t()])
    red_z = interpret_eq_zero(reduced, [x(), y(), z(), w(), t()])
    assert _sig_set(orig_z.zero_constituents) == _sig_set(red_z.zero_constituents)


def test_pure_python_svg_renderer(tmp_path):
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    nx = BooleanSymbol("x", negate=True)
    expr = x * y - nx

    svg_obj = expression_to_svg(expr, show_internal_name=True, title="Mortals AST")
    svg_text = svg_obj._repr_svg_()

    assert svg_text.startswith("<svg ")
    assert "</svg>" in svg_text
    assert "Mortals AST" in svg_text
    assert "x_pos_0" in svg_text
    assert "x_neg_1" in svg_text
    assert "y_pos_0" in svg_text

    out_file = tmp_path / "ast.svg"
    svg_obj.save(out_file)
    assert out_file.exists() and out_file.read_text(encoding="utf-8") == svg_text
