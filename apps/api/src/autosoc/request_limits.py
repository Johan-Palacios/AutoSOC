"""Bound ingestion bodies before the JSON parser materializes request content."""

from uuid import uuid4

from starlette.responses import JSONResponse


class _RequestBodyTooLarge(Exception):
    pass


class IngestionBodyLimitMiddleware:
    def __init__(self, app, *, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if (
            scope.get("type") != "http"
            or scope.get("method") != "POST"
            or scope.get("path") != "/api/v1/events"
        ):
            await self.app(scope, receive, send)
            return

        length = next(
            (
                value.decode("latin-1")
                for key, value in scope.get("headers", [])
                if key.lower() == b"content-length"
            ),
            None,
        )
        if length is not None:
            try:
                if int(length) > self.max_bytes:
                    await self._reject(scope, receive, send)
                    return
            except ValueError:
                await self._reject(scope, receive, send)
                return

        total = 0

        async def bounded_receive():
            nonlocal total
            message = await receive()
            if message.get("type") == "http.request":
                total += len(message.get("body", b""))
                if total > self.max_bytes:
                    raise _RequestBodyTooLarge()
            return message

        try:
            await self.app(scope, bounded_receive, send)
        except _RequestBodyTooLarge:
            await self._reject(scope, receive, send)

    async def _reject(self, scope, receive, send):
        request_id = str(uuid4())
        response = JSONResponse(
            status_code=413,
            media_type="application/problem+json",
            headers={"Cache-Control": "no-store", "X-Request-ID": request_id},
            content={
                "type": "about:blank",
                "title": "Request too large",
                "status": 413,
                "detail": "Request exceeds the configured limit",
                "request_id": request_id,
            },
        )
        await response(scope, receive, send)
