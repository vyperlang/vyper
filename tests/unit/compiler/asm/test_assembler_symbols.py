import pytest

from vyper.evm.assembler.instructions import DATA_ITEM, PUSH_OFST, PUSHLABEL, Label
from vyper.evm.assembler.symbols import resolve_symbols
from vyper.exceptions import CompilerPanic


@pytest.mark.parametrize(
    "asm",
    [
        [PUSHLABEL(Label("missing"))],
        [PUSH_OFST(Label("missing"), 0)],
        [DATA_ITEM(Label("missing"))],
    ],
    ids=["pushlabel", "push_ofst", "data_item"],
)
def test_missing_label_is_reported(asm):
    with pytest.raises(CompilerPanic, match="undefined label"):
        resolve_symbols(asm)


def test_code_end_is_a_defined_label():
    symbol_map, _, _ = resolve_symbols([PUSHLABEL(Label("code_end"))])
    assert Label("code_end") in symbol_map
