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


def test_contradictory_uint8_comparisons(get_contract):
    code = """
@external
def f(x: uint8) -> uint8:
    if x > 10:
        if x < 5:
            return x - 5
    return x
    """
    c = get_contract(code)
    for x in (0, 4, 5, 10, 11, 255):
        assert c.f(x) == x


def test_contradictory_unsigned_comparisons_after_widening(get_contract):
    # Widening forces unsigned comparisons even when uint8 uses signed ones.
    code = """
@external
def f(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if y > 10:
        if y < 5:
            return y - 5
    return y
    """
    c = get_contract(code)
    for x in (0, 4, 5, 10, 11, 255):
        assert c.f(x) == x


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


def test_conditional_underflow_after_argument_clamp(get_contract, tx_failed):
    # The subtraction fails whenever it runs. The other path must still work.
    code = """
@external
def foo(x: uint8, take: bool) -> uint256:
    y: uint256 = convert(x, uint256)
    if take:
        return y - 256
    return y
    """
    c = get_contract(code)
    assert c.foo(255, False) == 255
    with tx_failed():
        c.foo(128, True)


def test_unreachable_underflow_after_ternary(get_contract):
    # Folding the ternary selects zero, but the subtraction is unreachable.
    code = """
@external
def f(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if (y & 255) != y:
        z: uint256 = 0 if y < 256 else 1
        return z - 1
    return y
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.f(x) == x


def test_unreachable_underflow_through_memory(get_contract):
    # Load elimination can forward the stored comparison to the subtraction.
    code = """
@external
def f(x: uint8) -> uint256:
    y: uint256 = convert(x, uint256)
    if (y & 255) != y:
        z: uint256[2] = empty(uint256[2])
        z[0] = convert(y > 255, uint256)
        return z[0] - 1
    return y
    """
    c = get_contract(code)
    for x in (0, 1, 255):
        assert c.f(x) == x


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


def test_nested_branch_inside_unreachable_branch(get_contract):
    # each outer condition can never hold (`qux`: disjoint ranges), so the
    # range analysis sees `x` as empty inside it. The nested comparisons
    # and the signextend from `unsafe_add` on int8 (`bar`) must still compile
    code = """
@external
def foo(a: uint256) -> uint256:
    x: uint256 = a & 255
    if x > 255:
        if x > 7:
            return 1
        return 2
    return 3

@external
def bar(a: uint256) -> int8:
    x: uint256 = a & 255
    if x > 255:
        y: int8 = convert(x, int8)
        return unsafe_add(y, y)
    return 3

@external
def baz(a: uint256) -> uint256:
    x: uint256 = a & 255
    if 255 < x:
        if 7 < x:
            return 1
        return 2
    return 3

@external
def qux(a: uint256, b: uint256) -> uint256:
    x: uint256 = a & 255
    y: uint256 = (b & 255) + 1000
    if x == y:
        if x > 7:
            return 1
        return 2
    return 3
    """
    c = get_contract(code)
    for a in (0, 7, 8, 255, 256, 2**256 - 1):
        assert c.foo(a) == 3
        assert c.bar(a) == 3
        assert c.baz(a) == 3
        assert c.qux(a, a) == 3
