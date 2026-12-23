"""MCP messages, version 2026-07-28: one JSON object per line. A teaching subset."""
import json

VERSION = "2026-07-28"
KEY = "io.modelcontextprotocol/"      # MCP's own fields start with this


def request(number, method, **params):
    """A question for a server. Every request says which version it speaks."""
    params["_meta"] = {KEY + "protocolVersion": VERSION,
                       KEY + "clientInfo": {"name": "example-shop-agent", "version": "0.9"},
                       KEY + "clientCapabilities": {}}      # no extras: we handle nothing more
    return {"jsonrpc": "2.0", "id": number, "method": method, "params": params}


def result(number, **fields):
    """The answer to request `number`."""
    return {"jsonrpc": "2.0", "id": number, "result": {"resultType": "complete", **fields}}


def error(number, code, text, **data):
    """The request itself could not be handled."""
    body = {"code": code, "message": text}
    if data:
        body["data"] = data
    return {"jsonrpc": "2.0", "id": number, "error": body}


def to_line(message):
    """One message, one line. json.dumps writes a line break inside a text as backslash n."""
    return json.dumps(message, ensure_ascii=False)
