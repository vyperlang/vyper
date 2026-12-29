import pytest

from vyper.compiler import compile_code
from vyper.exceptions import SyntaxException

fail_list = [
    """
x: Bytes[1:3]
    """,
    """
b: int128[int128: address]
    """,
    """
x: int128[5]
@external
def foo():
    self.x[2:4] = 3
    """,
    """
x: int128[5]
@external
def foo():
    z = self.x[2:4]
    """,
    """
@external
def foo():
    x: int128[5]
    z = x[2:4]
    """,
    """
Transfer: event({_rom&: indexed(address)})
    """,
    """
@external
def test() -> uint256:
    for i in range(0, 4):
      return 0
    else:
      return 1
    return 1
    """,
    """
@external
def foo():
    x = y = 3
    """,
    """
@external
def foo():
    x: address = create_minimal_proxy_to(0x123456789012345678901234567890123456789)
    """,
    """
@external
def foo():
    x: Bytes[4] = raw_call(0x123456789012345678901234567890123456789, "cow", max_outsize=4)
    """,
    """
@external
def foo():
    x: address = 0x12345678901234567890123456789012345678901
    """,
    """
@external
def foo():
    x: address = 0x01234567890123456789012345678901234567890
    """,
    """
@external
def foo():
    x: address = 0x123456789012345678901234567890123456789
    """,
    """
a: internal(uint256)
    """,
    """
@external
def foo():
    x: uint256 = +1  # test UAdd ast blocked
    """,
    """
@internal
def f(a:uint256,/):  # test posonlyargs blocked
    return

@external
def g():
    self.f()
    """,
    """
@external
def foo():
    for i in range(0, 10):
        pass
    """,
    """
@external
def foo():
    for i: $$$ in range(0, 10):
        pass
    """,
    """
struct S:
    x: int128
s: S = S(x=int128, 1)
    """,
]


@pytest.mark.parametrize("bad_code", fail_list)
def test_syntax_exception(bad_code):
    with pytest.raises(SyntaxException):
        compile_code(bad_code)


def test_bad_staticcall_keyword():
    bad_code = """
from ethereum.ercs import IERC20Detailed

def foo():
    staticcall ERC20(msg.sender).transfer(msg.sender, staticall IERC20Detailed(msg.sender).decimals())
    """  # noqa
    with pytest.raises(SyntaxException) as e:
        compile_code(bad_code)

    expected_error = """
invalid syntax. Perhaps you forgot a comma?

  contract "<unknown>:5", line 5:54 
       4 def foo():
  ---> 5     staticcall ERC20(msg.sender).transfer(msg.sender, staticall IERC20Detailed(msg.sender).decimals())
  -------------------------------------------------------------^
       6

  (hint: did you mean `staticcall`?)
    """  # noqa
    assert str(e.value) == expected_error.strip()


@pytest.mark.parametrize(
    "bad_literal",
    [
        # Trailing underscores
        "123_",
        "0x123_",
        "0b10101010_",
        "0o123_",
        "123.45_",
        # Double underscores
        "10__0",
        "0x12__34",
        "0b10101010__10101010",
        "0o12__34",
        "12.34__56",
    ],
)
def test_invalid_numeric_literal_underscores(bad_literal):
    code = f"""
@external
def foo():
    x = {bad_literal}
    """
    with pytest.raises(SyntaxException):
        compile_code(code)


def test_keyword_as_name_error_message():
    bad_code = """
interface Console:
    def log(s: String[400], x: uint256): view
    """
    with pytest.raises(SyntaxException) as e:
        compile_code(bad_code)

    expected_error = """
invalid syntax

  contract "<unknown>:3", line 3:8 
       2 interface Console:
  ---> 3     def log(s: String[400], x: uint256): view
  ---------------^
       4

  (hint: `log` is a keyword and cannot be used as a name here)
    """  # noqa
    assert str(e.value) == expected_error.strip()


@pytest.mark.parametrize("keyword", ["log", "extcall", "staticcall"])
@pytest.mark.parametrize(
    "template",
    [
        "def {}():\n    pass",
        "def foo({}: uint256):\n    pass",
        "def foo(a: uint256, {}: uint256):\n    pass",
        "{}: uint256",
        "{} : public(uint256)",
        "struct Foo:\n    {}: uint256",
        "from foo import {}",
        "def foo():\n    {}: uint256 = 1",
        "def foo():\n    {} = 1",
        "def foo():\n    {} += 1",
        "def foo():\n    self.{} = 1",
        "def foo():\n    a: uint256 = self.b + self.{}",
        "def foo():\n    a: Foo = Foo({}=1)",
        "def foo():\n    for {}: uint256 in [1, 2]:\n        pass",
        # other keywords on the same line, which shift the column of the error
        "def foo():\n    a: uint256 = staticcall self.b.{}()",
    ],
)
def test_keyword_as_name_hint(keyword, template):
    with pytest.raises(SyntaxException) as e:
        compile_code(template.format(keyword))

    assert e.value.hint == f"`{keyword}` is a keyword and cannot be used as a name here"


@pytest.mark.parametrize("keyword", ["enum", "error", "event", "flag", "interface", "struct"])
def test_class_keyword_as_name_hint(keyword):
    with pytest.raises(SyntaxException) as e:
        compile_code(f"{keyword}: uint256")

    assert e.value.hint == f"`{keyword}` is a keyword and cannot be used as a name here"


@pytest.mark.parametrize(
    "bad_code",
    [
        "def foo():\n    log Foo(a b)",
        "def foo():\n    a: uint256 = staticcall self.b.c(d e)",
        "def foo():\n    extcall self.b.c() d",
        "event Foo\n    a: uint256",
        # missing comma or operator before the keyword
        "def foo():\n    a: uint256[2] = [extcall self.b.c() extcall self.b.d()]",
        "def foo():\n    a: uint256 = max(staticcall self.b.c() staticcall self.b.d())",
        "def foo():\n    a: uint256 = 1 staticcall self.b.c()",
        "def foo():\n    a: uint256 = 1 log Foo()",
        # unexpected token after the keyword
        "def foo():\n    a: uint256 = staticcall = self.b.c()",
        "struct = Foo:\n    a: uint256",
        # wrong indentation
        "def foo():\n    if True:\n    log Foo()",
        "def foo():\n    if True:\n    extcall self.b.c()",
        "def foo():\nevent Foo:\n    a: uint256",
        # python counts `\r` as a newline
        "x: uint256\rdef foo():\r    return +",
    ],
)
def test_no_hint_for_correct_keyword(bad_code):
    # the syntax error is not related to the keyword
    with pytest.raises(SyntaxException) as e:
        compile_code(bad_code)

    assert e.value.hint is None


def test_keyword_as_name_complex_code():
    # looking for a hint must not hide the syntax error, even if python
    # hits its recursion limit in the rest of the code
    bad_code = "def log():\n    pass\nx = " + "+".join(["1"] * 10000)
    with pytest.raises(SyntaxException):
        compile_code(bad_code)
