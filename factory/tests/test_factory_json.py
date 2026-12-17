"""T-01 / ADR-0020: shared strict reader for requests, replies and records."""
import pytest

from factory_json import check_version, decode_message


def test_technical_version_and_business_envelope_are_distinct():
    version = b'{"version":1}\n'
    message = '{"version":1,"data":{"action":"prüfen","items":[1,true]}}'.encode()
    assert check_version(version) is None
    assert decode_message(message) == {"action": "prüfen", "items": [1, True]}
    with pytest.raises(ValueError):
        decode_message(version)
    with pytest.raises(ValueError):
        check_version(message)


@pytest.mark.parametrize("fields", [
    b'', b'"version":2', b'"version":true', b'"version":1.0', b'"version":"1"',
    b'"version":null', b'"version":2,"version":1', b'"version":1,"version":1',
    b'"version":1,"extra":null', b'"version":NaN', b'"version":Infinity',
])
def test_bad_version_or_extra_fields_never_allow_processing(fields):
    with pytest.raises(ValueError):
        check_version(b'{' + fields + b'}')
    with pytest.raises(ValueError):
        decode_message(b'{' + (fields + b',' if fields else b'') + b'"data":{}}')


@pytest.mark.parametrize("read,raw", [
    (check_version, b'{"version":1}'), (decode_message, b'{"version":1,"data":{}}'),
])
def test_exactly_one_complete_utf8_json_object(read, raw):
    for malformed in (raw[:-1], raw + b'{}', raw + b'\xff', raw.decode().encode("utf-16"),
                      b'[' + raw + b']'):
        with pytest.raises(ValueError):
            read(malformed)


@pytest.mark.parametrize("data", [
    b'null', b'[]', b'"text"', b'1', b'{},"data":{}',
    b'{"approved":false,"approved":true}',
    b'{"actions":[{"target":"A","target":"B"}]}',
    b'{"x":NaN}', b'{"x":Infinity}', b'{"x":-Infinity}', b'{"nested":[1e500]}',
])
def test_malformed_data_never_yields_an_authorization(data):
    with pytest.raises(ValueError):
        decode_message(b'{"version":1,"data":' + data + b'}')
