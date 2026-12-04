"""Comparaison de versions numériques et de plages simples (">=3.0 <5.0")."""

import re

_NUM = re.compile(r"^\s*v?([0-9]+(?:\.[0-9]+)*)")
_SPEC = re.compile(r"(>=|<=|==|>|<)?\s*([0-9]+(?:\.[0-9]+)*)")


def parse(version):
    """'3.2.1-RC1' -> (3, 2, 1) ; None si aucune partie numérique."""
    if version is None:
        return None
    match = _NUM.match(str(version))
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def compare(left, right):
    """-1, 0 ou 1 ; les tuples sont complétés par des zéros (3.2 == 3.2.0)."""
    size = max(len(left), len(right))
    a = left + (0,) * (size - len(left))
    b = right + (0,) * (size - len(right))
    return (a > b) - (a < b)


def at_least(version, minimum):
    parsed, floor = parse(version), parse(minimum)
    if parsed is None or floor is None:
        return None
    return compare(parsed, floor) >= 0


def satisfies(version, spec):
    """True / False, ou None si la version est inconnue ou la plage illisible."""
    parsed = parse(version)
    if parsed is None or not spec:
        return None
    clauses = _SPEC.findall(spec)
    if not clauses:
        return None
    for operator, bound in clauses:
        cmp = compare(parsed, parse(bound))
        operator = operator or ">="
        ok = {
            ">=": cmp >= 0, ">": cmp > 0, "<=": cmp <= 0, "<": cmp < 0, "==": cmp == 0,
        }[operator]
        if not ok:
            return False
    return True
