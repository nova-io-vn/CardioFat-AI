"""Request budget checks before application parsing, including chunked input."""

import asyncio

from backend.app.body_limit import RequestBodyLimit


def run_body(chunks, headers=()):
    observed, sent = [], []

    async def app(scope, receive, send):
        while True:
            event = await receive()
            observed.append(event["body"])
            if not event.get("more_body"):
                break

    async def run():
        messages = [{"type": "http.request", "body": chunk, "more_body": i < len(chunks) - 1}
                    for i, chunk in enumerate(chunks)]

        async def receive():
            return messages.pop(0)

        async def send(event):
            sent.append(event)

        await RequestBodyLimit(app, max_bytes=4)({"type": "http", "method": "POST",
                                                "headers": list(headers)}, receive, send)

    asyncio.run(run())
    return observed, sent


def test_chunked_body_limit_rejects_before_app():
    observed, sent = run_body([b"abc", b"de"])
    assert not observed
    assert sent[0]["status"] == 413


def test_declared_limit_rejects_before_reading():
    observed, sent = run_body([], [(b"content-length", b"99")])
    assert not observed
    assert sent[0]["status"] == 413


def test_valid_body_replayed_exactly():
    observed, sent = run_body([b"ab", b"cd"])
    assert b"".join(observed) == b"abcd"
    assert not sent
