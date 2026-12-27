import pytest
import sympy

from lotgb import (
    BooleanExpansion,
    BooleanExpansionToHTMLTable,
    BooleanSymbol,
    expand_boolean,
    interpret_eq_one,
    interpret_eq_zero,
    interpret_solution,
    productSimplification,
    simplifyProduct,
)


@pytest.fixture(autouse=True)
def reset_symbols():
    BooleanSymbol.reset()


def _sig_set(expr_list):
    """Canonical signature set of constituent monomials for order-independent checks."""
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


def test_single_pass_product_simplification_with_powers():
    p = lambda: BooleanSymbol("p")
    r = lambda: BooleanSymbol("r")
    nr = lambda: BooleanSymbol("r", negate=True)
    s = lambda: BooleanSymbol("s")
    t = lambda: BooleanSymbol("t")
    w = lambda: BooleanSymbol("w")

    e1 = w() - s() * t() * (p() + r() * BooleanSymbol("p", negate=True))
    prod = (
        BooleanSymbol("w") - BooleanSymbol("s") * BooleanSymbol("t")
    ) * (
        BooleanSymbol("w") - BooleanSymbol("s") * BooleanSymbol("t") * BooleanSymbol("p")
    )
    once = productSimplification(prod)
    twice = productSimplification(once)
    # No Pow nodes left after a single pass
    assert not any(isinstance(n, sympy.Pow) for n in once.atoms(sympy.Pow))
    assert str(once) == str(twice)

    # Pow * complement collapses to 0
    x = BooleanSymbol("x")
    assert simplifyProduct(sympy.Pow(x, 2, evaluate=False) * x.complement()) == 0


def test_boolean_expansion_regression_recreate_false_fixed():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    expr = x / y

    exp, byproducts, constituents, factors = BooleanExpansion(expr, [x, y], recreateSymbol=False)
    assert len(_sig_set(constituents)) == 4
    assert len(byproducts) == 1  # x * (~y) from 1/0 = zoo
    assert factors == [sympy.nan, sympy.Integer(0), sympy.zoo, sympy.Integer(1)]


def test_expand_boolean_pure_preserves_nan_and_zoo():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    res = expand_boolean(x / y, [x, y])
    assert len(res.terms) == 4
    assert sympy.nan in res.coefficients
    assert sympy.zoo in res.coefficients
    # Does not collapse whole expansion to nan
    assert res.expansion is not sympy.nan


def test_interpret_solution_routes_all_invalid_duality_coefficients():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    # x + y gives coeffs: (0,0)->0, (0,1)->1, (1,0)->1, (1,1)->2 (fails 2*(1-2) != 0)
    sol = interpret_solution(x + y, [x, y])
    assert _sig_set(sol.included) == {
        frozenset({("x", True), ("y", False)}),
        frozenset({("x", False), ("y", True)}),
    }
    assert _sig_set(sol.excluded) == {frozenset({("x", True), ("y", True)})}
    assert sol.indefinite == []
    assert _sig_set(sol.constraints) == {frozenset({("x", False), ("y", False)})}


def test_interpret_eq_zero_and_one_clean_beasts():
    # Ch. VI §6–7 (book pp. 62–63): x = yz  =>  x - yz = 0
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    z = BooleanSymbol("z")

    form1 = interpret_eq_zero(x - y * z, [x, y, z])
    assert len(form1.zero_constituents) == 4
    assert len(form1.nonzero_constituents) == 4
    assert _sig_set(form1.zero_constituents) == {
        frozenset({("x", False), ("y", False), ("z", True)}),
        frozenset({("x", False), ("y", True), ("z", False)}),
        frozenset({("x", False), ("y", True), ("z", True)}),
        frozenset({("x", True), ("y", False), ("z", False)}),
    }

    form2 = interpret_eq_one(1 - (x - y * z) ** 2, [x, y, z])
    assert _sig_set(form2.affirmation_constituents) == _sig_set(form1.nonzero_constituents)


def test_html_table_has_balanced_rows():
    x = BooleanSymbol("x")
    nx = x.complement()
    nz, z, all_t = BooleanExpansionToHTMLTable([nx, x], [0, 1])
    for tbl in (nz, z, all_t):
        assert tbl.count("<tr>") == tbl.count("</tr>")
