import pytest

from vyper import compiler
from vyper.exceptions import InvalidOperation, TypeMismatch

# types which exist only so the compiler can typecheck a call or an
# attribute access. they have no runtime representation, so there is
# nothing to compare.
# each entry: (preamble, function arguments, non-value expression)
NON_VALUES = [
    ("", "xs: DynArray[uint256, 3]", "xs.append"),  # MemberFunctionT
    ("", "xs: DynArray[uint256, 3]", "xs.pop"),  # MemberFunctionT
    ("@internal\ndef bar():\n    pass", "", "self.bar"),  # ContractFunctionT
    ("interface I:\n    def f(): nonpayable", "i: I", "i.f"),  # ContractFunctionT
    ("", "", "len"),  # BuiltinFunctionT
    ("import math", "", "math"),  # ModuleT
    ("", "", "msg"),  # _EnvType
    ("", "", "block"),  # _EnvType
    ("", "", "tx"),  # _EnvType
    ("", "", "chain"),  # _EnvType
]

# (type of the other operand, a value of that type)
VALUES = [
    ("uint256", "1"),
    ("bool", "True"),
    ("address", "msg.sender"),
    ("bytes32", "empty(bytes32)"),
    ("String[5]", '"hello"'),
    ("DynArray[uint256, 3]", "[1, 2, 3]"),
]


def _contract(preamble, args, body):
    return f"""
{preamble}

@external
def foo({args}):
    {body}
    """


@pytest.mark.parametrize("preamble,args,expr", NON_VALUES)
@pytest.mark.parametrize("op", ["==", "!="])
def test_non_value_equality(preamble, args, expr, op):
    # both sides have the same type, so the type itself has to reject
    # the operation
    code = _contract(preamble, args, f"assert {expr} {op} {expr}")
    with pytest.raises(InvalidOperation):
        compiler.compile_code(code)


@pytest.mark.parametrize("preamble,args,expr", NON_VALUES)
@pytest.mark.parametrize("op", ["in", "not in"])
def test_non_value_membership(preamble, args, expr, op):
    code = _contract(preamble, args, f"assert {expr} {op} [{expr}, {expr}]")
    with pytest.raises(InvalidOperation):
        compiler.compile_code(code)


@pytest.mark.parametrize("preamble,args,expr", NON_VALUES)
@pytest.mark.parametrize("typ,value", VALUES)
@pytest.mark.parametrize("op", ["==", "!="])
@pytest.mark.parametrize("non_value_on_left", [True, False])
def test_non_value_vs_value(preamble, args, expr, typ, value, op, non_value_on_left):
    # a non-value never shares a type with a value
    lhs, rhs = (expr, "x") if non_value_on_left else ("x", expr)
    body = f"x: {typ} = {value}\n    assert {lhs} {op} {rhs}"
    code = _contract(preamble, args, body)
    with pytest.raises(TypeMismatch):
        compiler.compile_code(code)


def test_different_member_functions():
    code = """
@external
def foo(xs: DynArray[uint256, 3]):
    assert xs.append == xs.pop
    """
    with pytest.raises((InvalidOperation, TypeMismatch)):
        compiler.compile_code(code)


valid_list = [
    # `self` is an address, not a non-value
    """
@external
def foo() -> bool:
    return self == self
    """,
    """
@external
def foo(a: address) -> bool:
    return msg.sender == a
    """,
    """
@external
def foo(a: bool, b: bytes32, c: String[5]) -> bool:
    return a == a and b != b and c == c
    """,
    """
@external
def foo(a: address, b: DynArray[address, 3]) -> bool:
    return a in b
    """,
    """
@external
def foo(a: bool, b: uint256) -> bool:
    return a in [True, False] and b not in [1, 2, 3]
    """,
    # the result of calling a function is a value
    """
@external
def foo(xs: DynArray[uint256, 3]) -> bool:
    return len(xs) == len(xs)
    """,
]


@pytest.mark.parametrize("code", valid_list)
def test_value_comparison_still_compiles(code):
    assert compiler.compile_code(code) is not None
