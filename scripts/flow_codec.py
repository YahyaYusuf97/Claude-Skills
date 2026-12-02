"""
Load an i3Digital bot-flow export into a plain Python dict, regardless of
whether it's the base64+url-encoded .i3DigitalBotFlow binary format, a raw
.yaml/.yml export, or a plain .json dump of the same schema.

Also provides encode_i3 to write a dict back out in the .i3DigitalBotFlow
format (base64 of a percent-encoded compact JSON string, matching the
encodeURIComponent-style escaping the platform itself uses).
"""
import base64
import json
import urllib.parse

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None


def load_flow(path):
    """Return (data, original_format) where original_format is one of
    'i3' (base64 .i3DigitalBotFlow), 'yaml', or 'json'."""
    raw = open(path, "rb").read()

    # Try the i3DigitalBotFlow pipeline: base64 -> percent-decode -> JSON
    try:
        decoded_bytes = base64.b64decode(raw, validate=True)
        text = urllib.parse.unquote(decoded_bytes.decode("utf-8"))
        data = json.loads(text)
        return data, "i3"
    except Exception:
        pass

    # Try plain JSON
    text = raw.decode("utf-8", errors="replace")
    try:
        data = json.loads(text)
        return data, "json"
    except Exception:
        pass

    # Try YAML
    if yaml is not None:
        try:
            data = yaml.safe_load(text)
            if isinstance(data, dict):
                return data, "yaml"
        except Exception:
            pass

    raise ValueError(
        "Could not parse '%s' as an .i3DigitalBotFlow, JSON, or YAML flow export." % path
    )


def encode_i3(data, path):
    """Write dict back out in the exact .i3DigitalBotFlow format the
    platform produces: base64 of percent-encoded compact JSON, using
    encodeURIComponent's safe-character set (!*'())."""
    json_str = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    encoded = urllib.parse.quote(json_str, safe="!*'()")
    b64 = base64.b64encode(encoded.encode("utf-8"))
    with open(path, "wb") as f:
        f.write(b64)
