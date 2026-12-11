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
