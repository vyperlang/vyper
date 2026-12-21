import subprocess
import sys

# python -O strips `assert` statements. venom assembly emission used to
# bind a CFG predecessor set with a walrus inside an assert, so compiling
# with --experimental-codegen crashed with UnboundLocalError.
CONTRACT = """
x: public(uint256)

@external
def f(a: uint256) -> uint256:
    if a > 0:
        self.x = a
    return self.x
"""


def _compile_runtime_bytecode(path, optimize_python):
    cmd = [sys.executable]
    if optimize_python:
        cmd.append("-O")
    cmd += ["-m", "vyper", "--experimental-codegen", "-f", "bytecode_runtime", str(path)]
    return subprocess.run(cmd, capture_output=True, text=True)


def test_experimental_codegen_under_python_optimize(tmp_path):
    path = tmp_path / "foo.vy"
    path.write_text(CONTRACT)

    unoptimized = _compile_runtime_bytecode(path, optimize_python=False)
    optimized = _compile_runtime_bytecode(path, optimize_python=True)

    assert unoptimized.returncode == 0, unoptimized.stderr
    assert optimized.returncode == 0, optimized.stderr
    assert optimized.stdout.strip() == unoptimized.stdout.strip()
    assert optimized.stdout.strip().startswith("0x")
