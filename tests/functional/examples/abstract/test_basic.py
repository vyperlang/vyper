from pathlib import Path

from vyper.compiler.input_bundle import FilesystemInputBundle

EXAMPLE_DIR = Path("examples/abstract/basic")


def test_abstract_basic_compiles(get_contract):
    code = (EXAMPLE_DIR / "__main__.vy").read_text()
    input_bundle = FilesystemInputBundle([EXAMPLE_DIR])
    get_contract(code, input_bundle=input_bundle)


def test_abstract_basic_runtime(get_contract):
    code = (EXAMPLE_DIR / "__main__.vy").read_text()
    harness = """
@external
def call_use_a() -> uint256:
    return self.use_a()

@external
def call_use_o() -> String[9]:
    return self.use_o()

@external
def call_regular() -> uint256:
    return abstract_module.regular()
"""
    input_bundle = FilesystemInputBundle([EXAMPLE_DIR])
    c = get_contract(f"{code}\n{harness}", input_bundle=input_bundle)

    assert c.call_use_a() == 2
    assert c.call_use_o() == "123456"
    assert c.call_regular() == 1
