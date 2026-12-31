"""
Regression test for mutually dependent loop phis nested inside an outer loop.

A target block's phi outputs must not be preserved as independent incoming
values on edges entering the block. Treating them as incoming values makes
MakeSSA introduce undefined uses when the inner loop is nested in another
loop, which later fails stack reordering during O1 lowering.
"""

from tests.venom_utils import parse_venom
from vyper.compiler.settings import OptimizationLevel, VenomOptimizationFlags
from vyper.venom import generate_assembly_experimental, run_passes_on


def test_mutually_dependent_loop_phis_nested_in_outer_loop_o1():
    venom = """
    function main {
    entry:
        %cond = calldataload 0
        %outcond = calldataload 32
        jmp @outer
    outer:
        jnz %outcond, @outer_body, @exit
    outer_body:
        %x = 1
        %y = 2
        jmp @inner
    inner:
        %x = phi @outer_body, %x, @back, %y
        %y = phi @outer_body, %y, @back, %x
        jmp @back
    back:
        %s = add %x, %y
        mstore 0, %s
        jnz %cond, @inner, @inner_exit
    inner_exit:
        jmp @outer
    exit:
        stop
    }
    """
    ctx = parse_venom(venom)
    flags = VenomOptimizationFlags(level=OptimizationLevel.O1)

    run_passes_on(ctx, flags, disable_mem_checks=True)
    generate_assembly_experimental(ctx)
