"""
An external return whose source value is narrower than a declared INF-containing
return type must be encoded and sized with the source layout.
"""

import pytest


@pytest.fixture(autouse=True)
def _venom_only(experimental_codegen):
    if not experimental_codegen:
        pytest.skip("unbounded sequence types require --experimental-codegen")


def test_nested_inf_narrower_source(get_contract):
    code = """
interface Self:
    def f() -> DynArray[DynArray[DynArray[uint256, 5], INF], 3]: view

@external
@view
def f() -> DynArray[DynArray[DynArray[uint256, 5], INF], 3]:
    b: DynArray[DynArray[DynArray[uint256, 3], INF], 3] = [[[7], [8]]]
    return b

@external
@view
def check() -> uint256:
    r: DynArray[DynArray[DynArray[uint256, 5], INF], 3] = staticcall Self(self).f()
    return r[0][1][0]
    """
    c = get_contract(code)
    assert c.f() == [[[7], [8]]]
    assert c.check() == 8


def test_top_level_inf_narrower_source(get_contract):
    code = """
@external
@view
def f() -> DynArray[Bytes[INF], INF]:
    t: DynArray[Bytes[32], 5] = [b"\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff\\xff"]
    return t
    """
    c = get_contract(code)
    assert c.f() == [b"\xff" * 32]
