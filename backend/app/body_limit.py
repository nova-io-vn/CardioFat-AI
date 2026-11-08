"""Bound request bodies before multipart parsing; spool locally and clean up."""

import tempfile

from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse


class RequestBodyLimit:
    def __init__(self, app, *, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") not in {"POST", "PUT", "PATCH"}:
            return await self.app(scope, receive, send)
        response = JSONResponse({"error": "Request body exceeds the configured limit"}, status_code=413)
        headers = dict(scope.get("headers", []))
        raw_length = headers.get(b"content-length")
        if raw_length is not None:
            try:
                length = int(raw_length)
            except ValueError:
                length = self.max_bytes + 1
            if length < 0 or length > self.max_bytes:
                return await response(scope, receive, send)
        with tempfile.SpooledTemporaryFile(max_size=1024 * 1024, mode="w+b") as spool:
            total = 0
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                total += len(chunk)
                if total > self.max_bytes:
                    return await response(scope, receive, send)
                await run_in_threadpool(spool.write, chunk)
                if not message.get("more_body", False):
                    break
            await run_in_threadpool(spool.seek, 0)
            remaining = total

            async def replay():
                nonlocal remaining
                if remaining <= 0:
                    return await receive()
                chunk = await run_in_threadpool(spool.read, min(65536, remaining))
                remaining -= len(chunk)
                return {"type": "http.request", "body": chunk, "more_body": remaining > 0}

            # Empty bodies still need one http.request event.
            empty_sent = False

            async def replay_with_empty():
                nonlocal empty_sent
                if total == 0 and not empty_sent:
                    empty_sent = True
                    return {"type": "http.request", "body": b"", "more_body": False}
                return await replay()

            await self.app(scope, replay_with_empty, send)
