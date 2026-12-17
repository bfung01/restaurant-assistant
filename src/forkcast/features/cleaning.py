import ast
import re

QUOTED = re.compile(r"u?'([^']*)'")
BOOLS = {"True": True, "False": False}
PRICES = {"1": 1, "2": 2, "3": 3, "4": 4}
NOISE_LEVELS = {
    "quiet": "quiet",
    "average": "average",
    "loud": "loud",
    "very_loud": "loud",
}


def is_missing(raw: str | None) -> bool:
    return raw is None or raw == "None"


def parse_bool(raw: str | None) -> bool | None:
    if is_missing(raw):
        return None
    if raw not in BOOLS:
        raise ValueError(f"Unexpected boolean value: {raw!r}")
    return BOOLS[raw]


def parse_category(raw: str | None) -> str | None:
    if is_missing(raw):
        return None
    match = QUOTED.fullmatch(raw)
    if match is None:
        raise ValueError(f"Unexpected category value: {raw!r}")
    return match.group(1)


def parse_price(raw: str | None) -> int | None:
    if is_missing(raw):
        return None
    if raw not in PRICES:
        raise ValueError(f"Unexpected price value: {raw!r}")
    return PRICES[raw]


def parse_noise(raw: str | None) -> str | None:
    level = parse_category(raw)
    if level is None:
        return None
    if level not in NOISE_LEVELS:
        raise ValueError(f"Unexpected noise level: {raw!r}")
    return NOISE_LEVELS[level]


def parse_dict(raw: str | None) -> dict[str, bool | None] | None:
    if is_missing(raw):
        return None
    parsed = ast.literal_eval(raw)
    if not isinstance(parsed, dict):
        raise TypeError(f"Expected a dict: {raw!r}")
    return parsed
