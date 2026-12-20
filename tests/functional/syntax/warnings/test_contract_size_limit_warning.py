import random
import warnings

import pytest

import vyper


@pytest.fixture
def huge_bytestring():
    r = random.Random(b"vyper")

    return bytes([r.getrandbits(8) for _ in range(0x6001)])


@pytest.fixture
def huge_contract(huge_bytestring):
    return f"""
@external
def a() -> Bytes[24577]:
    q: Bytes[24577] = {huge_bytestring}
    return q
"""


# `None` is the default output of the compiler (deploy bytecode)
@pytest.mark.parametrize("output_formats", [None, ["bytecode"], ["bytecode_runtime"]])
def test_contract_size_exceeded(huge_contract, output_formats):
    with pytest.warns(vyper.warnings.ContractSizeLimit):
        vyper.compile_code(huge_contract, output_formats=output_formats)


def test_contract_size_exceeded_warns_once(huge_contract):
    with pytest.warns(vyper.warnings.ContractSizeLimit) as record:
        vyper.compile_code(huge_contract, output_formats=["bytecode", "bytecode_runtime"])

    assert len(record) == 1


def test_contract_size_not_exceeded():
    code = """
@external
def a() -> uint256:
    return 1
"""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        vyper.compile_code(code, output_formats=["bytecode", "bytecode_runtime"])


def test_large_constructor_only(huge_bytestring):
    code = f"""
blob: Bytes[24577]

@deploy
def __init__():
    self.blob = {huge_bytestring}
"""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        bytecode = vyper.compile_code(code)["bytecode"]
    assert len(bytes.fromhex(bytecode[2:])) > 24576
