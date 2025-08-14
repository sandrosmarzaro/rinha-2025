import asyncio
import logging
from contextlib import asynccontextmanager, suppress

import routers
from fastapi import FastAPI
from redis.asyncio import Redis
from settings import settings
from workers import worker


@asynccontextmanager
async def lifespan(app: FastAPI) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(asctime)s %(name)s %(message)s',
        force=True,
    )
    app.state.queue = Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
    )
    app.state.worker_task = asyncio.create_task(worker())
    try:
        yield
    finally:
        app.state.worker_task.cancel()
        with suppress(asyncio.CancelledError):
            await app.state.worker_task
        await app.state.queue.aclose()


app = FastAPI(
    title='Píton Rápida 2025',
    description='desafio de Proxy de pagamento feito na Rinha de Backend 2025',
    version='1.0',
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)
app.include_router(routers.router)
