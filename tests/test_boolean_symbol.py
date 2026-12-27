import pytest
import sympy

from lotgb import (
    AllSymbols,
    BooleanClassSelector,
    BooleanSubs,
    BooleanSymbol,
    UnifySymbols,
    recreateSymbols,
    unique_basenames,
)


@pytest.fixture(autouse=True)
def reset_symbols():
    BooleanSymbol.reset()


def test_polarity_encoded_in_name_prevents_cache_collision():
    x_pos = BooleanSymbol("x", negate=False, instance=0)
    x_neg = BooleanSymbol("x", negate=True, instance=0)

    assert x_pos.name == "x_pos_0"
    assert x_neg.name == "x_neg_0"
    assert x_pos.negated is False
    assert x_neg.negated is True
    assert x_pos != x_neg
    assert x_pos * x_neg == 0
    assert len({x_pos, x_neg}) == 2


def test_invalid_symbol_type_raises_type_error():
    with pytest.raises(TypeError):
        BooleanSymbol(123)


def test_mul_with_python_int_and_mul_and_plain_symbol():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    a = sympy.Symbol("a")

    assert x * 1 == x
    assert x * 2 == 2 * x
    assert x * 0 == 0
    assert x * (-y) == -x * y
    assert x * (-BooleanSymbol("x")) == -x
    assert x * BooleanSymbol("x", negate=True) == 0
    assert x * a == a * x
    assert x * (x * y) == x * y
    assert x * (BooleanSymbol("x", negate=True) * y) == 0


def test_pow_semantics():
    x = BooleanSymbol("x")
    assert x ** 0 == 1
    assert x ** 1 == x
    assert x ** 2 == x
    assert x ** 5 == x
    assert x ** -1 == sympy.Pow(x, -1)


def test_copy_clone_complement():
    x = BooleanSymbol("x", negate=False)
    xc = x.copy()
    xl = x.clone()
    xn = x.complement()

    assert xc._basename == "x" and xc.index != x.index and not xc.negated
    assert xl == x and xl.index == x.index and not xl.negated
    assert xn._basename == "x" and xn.negated is True
    assert x * xn == 0


def test_unify_symbols_preserves_polarity_and_accepts_str():
    x0 = BooleanSymbol("x", negate=False)
    nx1 = BooleanSymbol("x", negate=True)
    y0 = BooleanSymbol("y", negate=False)
    expr = x0 * y0 + nx1

    unified = UnifySymbols(expr, ["x"])
    tx = BooleanSymbol("x", negate=False, instance=0)
    assert unified.subs({tx: 1, y0: 1}) == 1
    assert unified.subs({tx: 0, y0: 1}) == 1
    assert unified.subs({tx: 1, y0: 0}) == 0


def test_all_symbols_returns_reusable_list():
    x = BooleanSymbol("x")
    y = BooleanSymbol("y")
    syms = AllSymbols(x * y + x.copy())
    assert isinstance(syms, list)
    assert len(syms) == 3
    assert unique_basenames(x * y + x.copy()) == ["x", "y"]


def test_recreate_symbols_handles_single_symbol_and_is_quiet(capsys):
    x = BooleanSymbol("x")
    x2 = recreateSymbols(x, verbose=False)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert x2._basename == "x"
    assert x2.index != x.index


def test_boolean_subs_and_selector():
    x = BooleanSymbol("x")
    nx = BooleanSymbol("x", negate=True)
    assert BooleanClassSelector(x, "x") is True
    assert BooleanClassSelector(nx, "x") is True
    assert BooleanClassSelector(sympy.Symbol("x"), "x") is False
    assert BooleanSubs(x, "x", 1) == 1
    assert BooleanSubs(nx, "x", 1) == 0
    assert BooleanSubs(nx, "x", 0) == 1
