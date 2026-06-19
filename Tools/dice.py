import random
import re


def roll(cmd: str) -> dict:
    """
    Roll dice using D&D notation like '2d6 + 3'.
    Returns {'total': int, 'details': str}.

    Args:
        cmd: D&D notation such as '2d6 + 1', '1d20', '-1d4+2'.
    """
    expr = cmd.replace(" ", "").lower()
    pattern = re.compile(r'([+-]?\d*d?\d+)')
    tokens = pattern.findall(expr)

    if len(tokens) == 0:
        raise ValueError("Wrong dice notation.")

    total = 0
    details = []

    for token in tokens:
        if 'd' in token:
            sign = -1 if token.startswith('-') else 1
            num, die = token.lstrip('+-').split('d')
            num = int(num) if num else 1
            die = int(die)
            rolls = [random.randint(1, die) for _ in range(num)]
            subtotal = sum(rolls) * sign
            details.append(f"{token}: {rolls} -> {subtotal:+}")
            total += subtotal
        else:
            mod = int(token)
            details.append(f"{mod:+}")
            total += mod
    return {'total': total, 'details': " ".join(details)}


__all__ = ["roll"]
