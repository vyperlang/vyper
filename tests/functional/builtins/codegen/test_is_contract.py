def test_is_contract(env, get_contract):
    contract_1 = """
@external
def foo(arg1: address) -> bool:
    result: bool = arg1.is_contract
    return result
"""

    contract_2 = """
@external
def foo(arg1: address) -> bool:
    return arg1.is_contract
"""
    a0, a1 = env.accounts[:2]
    c1 = get_contract(contract_1)
    c2 = get_contract(contract_2)

    assert c1.foo(c1.address) is True
    assert c1.foo(c2.address) is True
    assert c1.foo(a1) is False
    assert c1.foo(a0) is False
    assert c2.foo(c1.address) is True
    assert c2.foo(c2.address) is True
    assert c2.foo(a1) is False
    assert c2.foo(a0) is False


def test_codesize_and_is_contract_in_constructor(env, get_contract):
    # while the constructor runs, the runtime code is not yet stored at
    # `self`. `self.codesize` compiles to CODESIZE (the size of the running
    # initcode), while `self.is_contract` and `.codesize` on any other
    # address expression compile to EXTCODESIZE, which is 0 at this point.
    code = """
self_codesize: public(uint256)
addr_codesize: public(uint256)
self_is_contract: public(bool)
addr_is_contract: public(bool)

@deploy
def __init__():
    a: address = self
    self.self_codesize = self.codesize
    self.addr_codesize = a.codesize
    self.self_is_contract = self.is_contract
    self.addr_is_contract = a.is_contract

@external
def runtime_values() -> (uint256, uint256, bool, bool):
    a: address = self
    return self.codesize, a.codesize, self.is_contract, a.is_contract
"""
    c = get_contract(code)
    runtime_size = len(env.get_code(c.address))

    # the initcode contains the runtime code, so it is strictly larger
    assert c.self_codesize() > runtime_size
    assert c.addr_codesize() == 0
    assert c.self_is_contract() is False
    assert c.addr_is_contract() is False

    # after deployment, all forms agree
    assert c.runtime_values() == (runtime_size, runtime_size, True, True)
