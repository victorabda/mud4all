"""Todo arquivo, classe e função pública do programa tem docstring."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "mud4all"
DEFS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def modules():
    for path in sorted(PACKAGE.rglob("*.py")):
        yield path.relative_to(PACKAGE).as_posix(), ast.parse(path.read_text(encoding="utf-8"))


def base_name(node):
    if isinstance(node, ast.Attribute):
        return node.attr
    return getattr(node, "id", "")


def is_setter(node):
    return any(isinstance(d, ast.Attribute) and d.attr in ("setter", "deleter") for d in node.decorator_list)


def inherited(method, cls, classes):
    """True se uma classe-base do programa já documenta o método (o help() mostra o texto dela)."""
    for base in cls.bases:
        parent = classes.get(base_name(base))
        if parent is None:
            continue
        for node in parent.body:
            if isinstance(node, DEFS) and node.name == method and ast.get_docstring(node):
                return True
        if inherited(method, parent, classes):
            return True
    return False


def missing_docstrings():
    parsed = list(modules())
    classes = {n.name: n for _, tree in parsed for n in ast.walk(tree) if isinstance(n, ast.ClassDef)}
    missing = []

    def check(file, body, prefix, cls=None):
        for node in body:
            if not isinstance(node, DEFS) or node.name.startswith("_") or is_setter(node):
                continue
            name = prefix + node.name
            if not ast.get_docstring(node) and not (cls and inherited(node.name, cls, classes)):
                missing.append(f"{file}: {name}")
            if isinstance(node, ast.ClassDef):
                check(file, node.body, name + ".", node)

    for file, tree in parsed:
        if not ast.get_docstring(tree):
            missing.append(f"{file}: (o arquivo)")
        check(file, tree.body, "")
    return missing


def test_everything_public_has_a_docstring():
    assert missing_docstrings() == []
