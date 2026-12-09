import sys
from contextlib import asynccontextmanager

import uvicorn

from app.core.config import CONFIG


@asynccontextmanager
async def lifespan(app):
    from app.transport.http import CLIENT
    from app.core import notify

    await CLIENT.start()
    try:
        yield
    finally:
        await CLIENT.close()
        pending = list(notify._pending)
        for task in pending:
            task.cancel()


def build():
    from fastapi import FastAPI

    from app.api.routes import router
    from app.gates import autoload

    autoload()

    app = FastAPI(
        title="gates-api",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.include_router(router)
    return app


app = build()


if __name__ == "__main__":
    for stream in ("stdout", "stderr"):
        handle = getattr(sys, stream, None)
        if handle is not None and hasattr(handle, "reconfigure"):
            handle.reconfigure(encoding="utf-8", errors="replace")
    uvicorn.run(
        "main:app",
        host=CONFIG.host,
        port=CONFIG.port,
        log_level=CONFIG.log_level,
        access_log=False,
        loop="uvloop" if sys.platform != "win32" else "asyncio",
        backlog=2048,
    )
