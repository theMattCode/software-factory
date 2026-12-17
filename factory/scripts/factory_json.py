"""Strikter JSON-Vertrag für technische Version, Anfragen und Akten."""

import json
import math

VERSION = 1


def _object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def _finite(text: str) -> float:
    number = float(text)
    if not math.isfinite(number):
        raise ValueError
    return number


def _read(raw: bytes, fields: set[str]) -> dict:
    if type(raw) is not bytes:
        raise ValueError("JSON muss als UTF-8 vorliegen.")
    try:
        message = json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                             parse_constant=_finite, parse_float=_finite)
        if type(message) is not dict or message.keys() != fields:
            raise ValueError
        if type(message["version"]) is not int or message["version"] != VERSION:
            raise ValueError
        # Auch per JSON-Escape eingeschleuste einzelne Surrogate ausschließen.
        json.dumps(message, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError):
        raise ValueError("Ungültige oder inkompatible JSON-Nachricht.") from None
    return message


def check_version(raw: bytes) -> None:
    _read(raw, {"version"})


def valid_profile(value: object) -> bool:
    return type(value) is str and value in ("itdesign", "themattcode")


def decode_message(raw: bytes, *, profile: str | None = None) -> dict:
    if profile is None:
        message = _read(raw, {"version", "data"})
    else:
        message = _read(raw, {"version", "data", "profile"})
        if not valid_profile(profile) or message["profile"] != profile:
            raise ValueError("Profil stimmt nicht mit der Ablage überein.")
    data = message["data"]
    if type(data) is not dict:
        raise ValueError("Objekt als Nachrichteninhalt erwartet.")
    return data
