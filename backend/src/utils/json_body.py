"""Big JSON answers, kept compressed.

A TCAF run gives more than 40 MB of JSON. Compressed, it takes little room in
the cache, and it goes out as it is to every browser.
"""

import gzip
from collections.abc import Iterator
from io import BytesIO

import orjson
from fastapi import Request, Response
from fastapi.responses import StreamingResponse

CHUNK_SIZE = 1024 * 1024


def dump_json(content) -> bytes:
    return orjson.dumps(
        content, option=orjson.OPT_NON_STR_KEYS | orjson.OPT_SERIALIZE_NUMPY
    )


def gzip_json(content) -> bytes:
    return gzip.compress(dump_json(content), compresslevel=1)


def _unzip(body: bytes) -> Iterator[bytes]:
    with gzip.GzipFile(fileobj=BytesIO(body)) as file:
        while chunk := file.read(CHUNK_SIZE):
            yield chunk


def gzip_json_response(request: Request, body: bytes) -> Response:
    """Send a body made by gzip_json, unzipped for a client that can't do it."""
    headers = {"Vary": "Accept-Encoding"}
    if "gzip" in request.headers.get("Accept-Encoding", ""):
        headers["Content-Encoding"] = "gzip"
        return Response(body, media_type="application/json", headers=headers)
    return StreamingResponse(
        _unzip(body), media_type="application/json", headers=headers
    )
