import pytest


def test_conditional_return_code(get_contract):
    conditional_return_code = """
@external
def foo(i: bool) -> int128:
    if i:
        return 5
    else:
        assert 2 != 0
        return 7
    """

    c = get_contract(conditional_return_code)
    assert c.foo(True) == 5
    assert c.foo(False) == 7

    print("Passed conditional return tests")


def test_single_branch_underflow_public(get_contract):
    code = """
@external
def doit():
    if False:
        raw_call(msg.sender, b"", max_outsize=0, value=0, gas=msg.gas)
    """
    c = get_contract(code)
    c.doit()


def test_branch_unreachable_after_argument_clamp(get_contract):
    # A uint8 argument is at most 255, so the branch can never be taken.
    # The conversion and unsafe_add inside it must still compile.
    code = """
@external
def foo(x: uint8) -> int128:
    y: uint256 = convert(x, uint256)
    if y > 300:
        return unsafe_add(convert(y, int128), 1)
    return 0
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.foo(x) == 0


@pytest.mark.parametrize("guard", ["y >> 8", "y & 256", "y // 256"])
def test_unreachable_subtraction_after_argument_clamp(get_contract, guard):
    code = f"""
@external
def foo(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if {guard} != 0:
        return y - 256
    return y
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.foo(x) == x


def test_mask_with_reachable_low_bit_after_argument_clamp(get_contract):
    code = """
@external
def foo(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if y & 257 != 0:
        return y - 1
    return y
    """
    c = get_contract(code)
    for x in (0, 1, 254, 255):
        assert c.foo(x) == x - (x & 1)


def test_equality_computed_before_assert(get_contract, tx_failed):
    # The comparison predates the bound. Taking its equality edge would
    # contradict the assertion, so the subtraction is unreachable.
    code = """
@external
def foo(x: uint256) -> uint256:
    high: bool = x == 300
    assert x < 256
    if not high:
        return x
    return 299 - x
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.foo(x) == x
    with tx_failed():
        c.foo(256)


def test_unreachable_equality_after_argument_clamp(get_contract):
    code = """
@external
def foo(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if y != 300:
        return y
    return y - 301
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.foo(x) == x


def test_single_branch_underflow_private(get_contract):
    code = """
@internal
def priv() -> uint256:
    return 1

@external
def dont_doit():
    if False:
        self.priv()
    """
    c = get_contract(code)
    c.dont_doit()
