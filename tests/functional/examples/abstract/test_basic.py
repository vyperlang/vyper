from pathlib import Path

from vyper.compiler.input_bundle import FilesystemInputBundle

EXAMPLE_DIR = Path("examples/abstract/basic")


def test_abstract_basic(get_contract):
    code = (EXAMPLE_DIR / "__main__.vy").read_text()
    input_bundle = FilesystemInputBundle([EXAMPLE_DIR])
    c = get_contract(code, input_bundle=input_bundle)

    assert c.use_a() == 2
    assert c.use_o() == "123456"
    assert c.use_regular() == 1
