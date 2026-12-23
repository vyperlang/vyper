import pytest

from tests.evm_backends.base_env import EvmError
from vyper.compiler import compile_code
from vyper.compiler.settings import OptimizationLevel, Settings
from vyper.exceptions import StaticAssertionException


def test_disable_static_exceptions_legacy(get_contract, tx_failed):
    code = """
@external
def foo():
    assert 1 == 2
"""
    # without the flag, compile_code should raise StaticAssertionException
    settings = Settings(optimize=OptimizationLevel.GAS, experimental_codegen=False)
    with pytest.raises(StaticAssertionException):
        compile_code(code, output_formats=["bytecode"], settings=settings)

    # with the flag, it should compile but revert at runtime
    settings = Settings(
        optimize=OptimizationLevel.GAS, experimental_codegen=False, disable_static_exceptions=True
    )
    c = get_contract(code, compiler_settings=settings)
    with tx_failed():
        c.foo()


def test_disable_static_exceptions_underflow(get_contract, tx_failed):
    code = """
@external
def foo() -> uint256:
    x: uint256 = 0
    return x - 1
"""
    # without the flag, compile_code should raise StaticAssertionException
    settings = Settings(optimize=OptimizationLevel.GAS, experimental_codegen=True)
    with pytest.raises(StaticAssertionException):
        compile_code(code, output_formats=["bytecode"], settings=settings)

    # with the flag, it should compile but revert at runtime
    settings = Settings(
        optimize=OptimizationLevel.GAS, experimental_codegen=True, disable_static_exceptions=True
    )
    c = get_contract(code, compiler_settings=settings)
    with tx_failed():
        c.foo()


STATIC_ASSERT_FALSE = [
    "assert False",
    "assert False, UNREACHABLE",
    "assert 1 == 2",
    "assert X",
    "assert not True",
    "assert empty(bool)",
]


@pytest.mark.parametrize("venom", [False, True])
@pytest.mark.parametrize("stmt", STATIC_ASSERT_FALSE)
def test_static_assert_false(stmt, venom, env, get_contract, tx_failed):
    code = f"""
X: constant(bool) = False

@external
def foo():
    {stmt}
"""
    if "UNREACHABLE" in stmt:
        failure = dict(exception=EvmError, exc_text=env.invalid_opcode_error)
    else:
        failure = {}

    # both pipelines reject an assert which is known to fail
    for level in (OptimizationLevel.GAS, OptimizationLevel.CODESIZE):
        settings = Settings(optimize=level, experimental_codegen=venom)
        with pytest.raises(StaticAssertionException):
            compile_code(code, output_formats=["bytecode"], settings=settings)

    # with the flag, it should compile but revert at runtime
    settings = Settings(
        optimize=OptimizationLevel.GAS, experimental_codegen=venom, disable_static_exceptions=True
    )
    c = get_contract(code, compiler_settings=settings)
    with tx_failed(**failure):
        c.foo()

    # the lowering-only levels do not raise static exceptions
    for level in (OptimizationLevel.NONE, OptimizationLevel.O1):
        settings = Settings(optimize=level, experimental_codegen=venom)
        c = get_contract(code, compiler_settings=settings)
        with tx_failed(**failure):
            c.foo()


@pytest.mark.parametrize("venom", [False, True])
@pytest.mark.parametrize(
    "stmt",
    [
        # an assert with a reason is not a static assertion
        'assert False, "reason"',
        'assert X, "reason"',
        "assert False, Foo()",
        # the condition is not a compile-time constant
        "assert a != a",
        "assert b",
        "assert self.y",
        "assert True",
    ],
)
def test_static_assert_false_not_raised(stmt, venom):
    code = f"""
X: constant(bool) = False
y: bool

error Foo:
    pass

@external
def foo(a: uint256):
    b: bool = False
    {stmt}
"""
    settings = Settings(optimize=OptimizationLevel.GAS, experimental_codegen=venom)
    compile_code(code, output_formats=["bytecode"], settings=settings)
