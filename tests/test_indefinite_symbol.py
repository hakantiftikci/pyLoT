import pytest

from lotgb import (
    BooleanSubs,
    BooleanSymbol,
    IndefiniteBooleanSymbol,
    eliminate,
    simplifyProduct,
)


@pytest.fixture(autouse=True)
def reset_symbols():
    BooleanSymbol.reset()


def test_independent_indefinite_symbols_do_not_collide():
    v1 = IndefiniteBooleanSymbol()
    v2 = IndefiniteBooleanSymbol()

    assert v1._basename != v2._basename
    assert v1.indefinite is True and v2.indefinite is True
    assert v1 * v1 == v1
    assert v1 * v1.complement() == 0
    nv2 = v2.complement()
    assert (v1 * v2) != v1
    assert (v1 * nv2) != 0
    assert simplifyProduct(v1 * v2) == v1 * v2
    assert simplifyProduct(v1 * nv2) == v1 * nv2


def test_boolean_subs_targets_only_matching_indefinite_symbol():
    v1 = IndefiniteBooleanSymbol()
    v2 = IndefiniteBooleanSymbol()
    x = BooleanSymbol("x")
    expr = v1 * x + v2 * x.complement()

    substituted = BooleanSubs(expr, v1, 1)
    assert v2._basename in {s._basename for s in substituted.atoms() if isinstance(s, BooleanSymbol)}
    assert v1._basename not in {s._basename for s in substituted.atoms() if isinstance(s, BooleanSymbol)}


def test_copy_clone_complement_preserve_indefinite_subclass():
    v = IndefiniteBooleanSymbol(kind="particular")
    vc = v.copy()
    vl = v.clone()
    vn = v.complement()

    for sym in (vc, vl, vn):
        assert isinstance(sym, IndefiniteBooleanSymbol)
        assert sym.indefinite is True
        assert sym.indefinite_kind == "particular"
        assert sym._basename == v._basename

    assert vl == v
    assert vc.index != v.index
    assert vn.negated is True
    assert v * vn == 0


def test_explicit_label_and_latex_display():
    v1 = IndefiniteBooleanSymbol()
    v2 = IndefiniteBooleanSymbol()
    q = IndefiniteBooleanSymbol(label="q")

    assert v1._latex() == r"\upsilon_{1}"
    assert v2._latex() == r"\upsilon_{2}"
    assert v1.complement()._latex() == r"\bar{\upsilon_{1}}"
    assert q._latex() == "q"


def test_eliminate_indefinite_symbol_all_men_are_mortal():
    # Ch. VII §10 Ex. 1 (book p. 78): y = v*x => y*(1 - x) = 0
    y = lambda: BooleanSymbol("y")
    x = lambda: BooleanSymbol("x")
    v = IndefiniteBooleanSymbol(label="v", kind="particular")

    res = eliminate(y() - v * x(), [v])
    # Verify truth table matches y*(1 - x) = 0
    assert BooleanSubs(BooleanSubs(res, "y", 1), "x", 0) != 0
    assert BooleanSubs(BooleanSubs(res, "y", 1), "x", 1) == 0
    assert BooleanSubs(BooleanSubs(res, "y", 0), "x", 0) == 0
    assert BooleanSubs(BooleanSubs(res, "y", 0), "x", 1) == 0
