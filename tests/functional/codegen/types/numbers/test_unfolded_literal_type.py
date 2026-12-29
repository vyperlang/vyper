import pytest

from vyper.compiler import compile_code
from vyper.exceptions import TypeMismatch


def test_unsafe_add_subscript_index_literal_only(get_contract):
    # GH 5473: unsafe_add(255, 1) wrapped as uint8 to 0 instead of using int256.
    code = """
a: public(uint256[300])

@external
def w() -> uint256:
    self.a[unsafe_add(255, 1)] = 7
    return self.a[256]
    """
    c = get_contract(code)
    assert c.w() == 7


def test_unsafe_math_compare_literal_only(get_contract):
    # GH 5473: unsafe_add(100, 100) wrapped as int8 to -56, so < 0 returned True.
    # Defaulting to int256 also keeps unsafe_sub(1, 2) signed.
    code = f"""
@external
def add_lt_zero() -> bool:
    return unsafe_add(100, 100) < 0

@external
def sub_lt_zero() -> bool:
    return unsafe_sub(1, 2) < 0

@external
def high_unsigned_lt_zero() -> bool:
    return unsafe_add(0, {2**255}) < 0
    """
    c = get_contract(code)
    assert c.add_lt_zero() is False
    assert c.sub_lt_zero() is True
    assert c.high_unsigned_lt_zero() is False


def test_unsafe_add_membership_literal_only(get_contract):
    # GH 5473: membership comparison picked the narrowest integer type.
    code = """
@external
def in_list() -> bool:
    return unsafe_add(100, 100) in [200, 201]

@external
def ternary_in_list(c: bool) -> bool:
    return (200 if c else 100) + 100 in [200, 250]
    """
    c = get_contract(code)
    assert c.in_list() is True
    assert c.ternary_in_list(True) is False
    assert c.ternary_in_list(False) is True


def test_ternary_compare_literal_only(get_contract):
    # GH 5473: (200 if c else 100) + 100 > 250 inferred uint8 and reverted for c=True.
    code = """
@external
def gt(c: bool) -> bool:
    return (200 if c else 100) + 100 > 250

@external
def lt_zero(c: bool) -> bool:
    return (100 if c else 50) - 200 < 0
    """
    c = get_contract(code)
    assert c.gt(True) is True
    assert c.gt(False) is False
    assert c.lt_zero(True) is True
    assert c.lt_zero(False) is True


def test_ternary_subscript_literal_only(get_contract):
    code = """
a: public(uint256[350])

@external
def get_val(c: bool) -> uint256:
    self.a[200] = 2
    self.a[300] = 3
    return self.a[(200 if c else 100) + 100]
    """
    c = get_contract(code)
    assert c.get_val(True) == 3
    assert c.get_val(False) == 2


def test_builtins_unfolded_literal_only(get_contract):
    code = """
@external
def wei_unsigned(c: bool) -> uint256:
    return as_wei_value((200 if c else 100) + 100, "wei")

@external
def wei_signed(c: bool) -> uint256:
    return as_wei_value((100 if c else -1) + 100, "wei")

@external
def to_str(c: bool) -> String[78]:
    return uint2str((200 if c else 100) + 100)

@external
def conv_to_int256(c: bool) -> int256:
    return convert((200 if c else 100) + 100, int256)

@external
def conv_to_uint8(c: bool) -> uint8:
    return convert((200 if c else 100) + 32700 - 32700, uint8)
    """
    c = get_contract(code)
    assert c.wei_unsigned(True) == 300
    assert c.wei_unsigned(False) == 200
    assert c.wei_signed(True) == 200
    assert c.wei_signed(False) == 99
    assert c.to_str(True) == "300"
    assert c.to_str(False) == "200"
    assert c.conv_to_int256(True) == 300
    assert c.conv_to_int256(False) == 200
    assert c.conv_to_uint8(True) == 200
    assert c.conv_to_uint8(False) == 100


def test_ecrecover_unfolded_literal_v(get_contract):
    code = """
@external
def call_ecrecover(c: bool, h: bytes32, r: bytes32, s: bytes32) -> address:
    return ecrecover(h, (200 if c else 100) + 100, r, s)
    """
    c = get_contract(code)
    zero = b"\x00" * 32
    assert c.call_ecrecover(True, zero, zero, zero) == "0x0000000000000000000000000000000000000000"
    assert c.call_ecrecover(False, zero, zero, zero) == "0x0000000000000000000000000000000000000000"


@pytest.mark.parametrize("typ,val,expected", [("uint8", 255, 0), ("int8", 127, -128)])
def test_unsafe_add_preserves_typed_operand(get_contract, typ, val, expected):
    code = f"""
@external
def wrap(x: {typ}) -> {typ}:
    return unsafe_add(x, 1)
    """
    c = get_contract(code)
    assert c.wrap(val) == expected


def test_convert_to_int256_preserves_signed_inference(get_contract):
    # Filtering out int256 must not fall back to unsigned uint256 arithmetic.
    code = """
@external
def sub_to_int256(c: bool) -> int256:
    return convert((1 if c else 2) - 3, int256)
    """
    c = get_contract(code)
    assert c.sub_to_int256(True) == -2
    assert c.sub_to_int256(False) == -1


def test_uint2str_folded_preserves_result_bound(get_contract):
    code = """
FOO: constant(uint256) = 3

@external
def from_lit_str3() -> String[3]:
    return uint2str(1)

@external
def from_lit_str1() -> String[1]:
    return uint2str(1)

@external
def from_expr_str3() -> String[3]:
    return uint2str(1 + 2)

@external
def from_const_str3() -> String[3]:
    return uint2str(FOO)
    """
    c = get_contract(code)
    assert c.from_lit_str3() == "1"
    assert c.from_lit_str1() == "1"
    assert c.from_expr_str3() == "3"
    assert c.from_const_str3() == "3"

    too_small = """
@external
def foo() -> String[3]:
    return uint2str(1000)
    """
    with pytest.raises(TypeMismatch, match=r"String\[4\], expected String\[3\]"):
        compile_code(too_small)
