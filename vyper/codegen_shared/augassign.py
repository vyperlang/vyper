from vyper import ast as vy_ast
from vyper.semantics.types.subscriptable import DArrayT


def indexes_into_dynarray(target: vy_ast.VyperNode) -> bool:
    """
    Whether the location of an assignment target depends on the length of
    a dynamic array, i.e. whether `target` is (part of) a DynArray element.

    Indices are not considered, they are values and not locations: the
    target in `self.m[self.arr[0]]` is not an element of `self.arr`.
    """
    while isinstance(target, (vy_ast.Attribute, vy_ast.Subscript)):
        if isinstance(target, vy_ast.Subscript):
            if isinstance(target.value._metadata["type"], DArrayT):
                return True
        target = target.value

    return False
