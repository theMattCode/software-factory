import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


@pytest.fixture(params=[
    "missing-profile", "duplicate-profile", "wrong-profile", "invalid-profile", "unknown-profile",
    "missing-version", "missing-data", "truncated", "trailing-value", "invalid-utf8",
    "utf16", "array", "duplicate-data", "duplicate-field", "unknown-field", "two-messages",
    b'"version":2', b'"version":true', b'"version":1.0', b'"version":"1"',
    b'"version":null', b'"version":2,"version":1', b'"version":1,"version":1',
    b'"version":1,"extra":null', b'"version":NaN', b'"version":Infinity',
    b'null', b'[]', b'"text"', b'1', b'{},"data":{}',
    b'{"approved":false,"approved":true}',
    b'{"actions":[{"target":"A","target":"B"}]}',
    b'{"x":NaN}', b'{"x":Infinity}', b'{"x":-Infinity}', b'{"nested":[1e500]}',
])
def corrupt_envelope(request):
    """Apply the T-01 JSON failures to otherwise valid stored data."""
    case = request.param

    def corrupt(data):
        body = json.dumps(data).encode()
        prefix = b'{"profile":"itdesign",'
        if isinstance(case, bytes):
            if case.startswith(b'"version":'):
                return prefix + case + b',"data":' + body + b'}'
            return prefix + b'"version":1,"data":' + case + b'}'
        raw = prefix + b'"version":1,"data":' + body + b'}'
        field = next(iter(data))
        duplicate = json.dumps({field: data[field]}).encode()
        return {
            "missing-profile": b'{"version":1,"data":' + body + b'}',
            "duplicate-profile": prefix + raw[1:],
            "wrong-profile": raw.replace(b'"itdesign"', b'"themattcode"', 1),
            "invalid-profile": raw.replace(b'"itdesign"', b'true', 1),
            "unknown-profile": raw.replace(b'"itdesign"', b'"unknown"', 1),
            "missing-version": prefix + b'"data":' + body + b'}',
            "missing-data": prefix + b'"version":1}',
            "truncated": raw[:-1],
            "trailing-value": raw + b'{}',
            "two-messages": raw + b'\n' + raw,
            "invalid-utf8": raw + b'\xff',
            "utf16": raw.decode().encode("utf-16"),
            "array": b'[' + raw + b']',
            "duplicate-data": raw[:-1] + b',"data":' + body + b'}',
            "duplicate-field": raw[:-2] + b',' + duplicate[1:] + b'}',
            "unknown-field": raw[:-2] + b',"override":true}}',
        }[case]

    return corrupt
