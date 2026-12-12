"""
expr.py — a tiny, safe arithmetic language for application templates.

Template authors (people or an AI) write the maths of a story as plain
expressions over named quantities: ``"a - b"``, ``"ceil(n / per_bus)"``,
``"price * qty"``.  Values are exact ``Fraction``s, so 0.1 + 0.2 is 3/10 and a
money amount never picks up a float rounding error.

Only arithmetic, comparisons, ``and``/``or``/``not`` and a short list of
functions are allowed.  Anything else (attributes, calls to unknown names,
strings, subscripts…) is refused when the template is loaded, so a template
file can never run code.
"""
import ast
import math
from fractions import Fraction

FUNCTIONS = {
    'ceil':  lambda x: Fraction(math.ceil(x)),
    'floor': lambda x: Fraction(math.floor(x)),
    'abs':   abs,
    'min':   min,
    'max':   max,
    'round': lambda x, n=0: _round_half_up(x, n),    # school rounding: 2.5 → 3 (Python's round gives 2)
    'gcd':   lambda a, b: Fraction(math.gcd(int(a), int(b))),
    'lcm':   lambda a, b: Fraction(int(a) * int(b) // math.gcd(int(a), int(b))),
}

def _round_half_up(x, n=0):
    x, k = Fraction(x), Fraction(10) ** int(n)
    sign = -1 if x < 0 else 1
    return sign * Fraction(math.floor(abs(x) * k + Fraction(1, 2))) / k


_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: Fraction(a) / Fraction(b),
    ast.FloorDiv: lambda a, b: Fraction(a // b),
    ast.Mod: lambda a, b: Fraction(a % b),
    ast.Pow: lambda a, b: Fraction(a) ** int(b),
}
_CMPOPS = {
    ast.Lt: lambda a, b: a < b, ast.LtE: lambda a, b: a <= b,
    ast.Gt: lambda a, b: a > b, ast.GtE: lambda a, b: a >= b,
    ast.Eq: lambda a, b: a == b, ast.NotEq: lambda a, b: a != b,
}


class ExprError(ValueError):
    pass


def parse(src):
    """Parse and validate an expression. Returns the AST (reuse it with ``evaluate``)."""
    try:
        tree = ast.parse(str(src), mode='eval')
    except SyntaxError as exc:
        raise ExprError(f'syntax error in « {src} »: {exc.msg}') from None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Expression, ast.Load, ast.Name, ast.BinOp, ast.UnaryOp, ast.USub, ast.UAdd,
                             ast.Compare, ast.BoolOp, ast.And, ast.Or, ast.Not, ast.IfExp)):
            continue
        if isinstance(node, tuple(_BINOPS)) or isinstance(node, tuple(_CMPOPS)):
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS \
                and not node.keywords:
            continue
        raise ExprError(f'not allowed in « {src} »: {type(node).__name__}')
    return tree


def names(src):
    """The quantity names an expression reads (function names excluded)."""
    tree = parse(src) if not isinstance(src, ast.AST) else src
    funcs = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call)}
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id not in funcs}


def evaluate(src, env):
    tree = parse(src) if not isinstance(src, ast.AST) else src
    return _ev(tree.body, env)


def _num(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, float):
        return Fraction(str(v))           # 0.1 → 1/10 exactly, as written
    return Fraction(v)


def _ev(node, env):
    if isinstance(node, ast.Constant):
        return _num(node.value)
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise ExprError(f'unknown quantity « {node.id} »')
        return env[node.id]
    if isinstance(node, ast.BinOp):
        a, b = _ev(node.left, env), _ev(node.right, env)
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and b == 0:
            raise ExprError('division by zero')
        return _BINOPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp):
        v = _ev(node.operand, env)
        if isinstance(node.op, ast.USub):
            return -v
        if isinstance(node.op, ast.Not):
            return not v
        return v
    if isinstance(node, ast.Compare):
        left = _ev(node.left, env)
        for op, right_node in zip(node.ops, node.comparators):
            right = _ev(right_node, env)
            if not _CMPOPS[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.BoolOp):
        vals = (_ev(v, env) for v in node.values)
        return all(vals) if isinstance(node.op, ast.And) else any(vals)
    if isinstance(node, ast.IfExp):
        return _ev(node.body, env) if _ev(node.test, env) else _ev(node.orelse, env)
    if isinstance(node, ast.Call):
        return _num(FUNCTIONS[node.func.id](*[_ev(a, env) for a in node.args]))
    raise ExprError(f'cannot evaluate {type(node).__name__}')
