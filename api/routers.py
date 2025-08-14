from __future__ import annotations

import logging
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Request
from redis.asyncio import Redis
from schemas import (
    PaymentRequest,
    PaymentsSummaryFilter,
    PaymentsSummaryResponse,
)
from services.summary import get_payments_summary
from settings import settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post('/payments', status_code=HTTPStatus.ACCEPTED)
async def queue_payment(
    payment: PaymentRequest,
    request: Request,
) -> None:
    logger.info(
        'queueing payment correlation_id=%s amount=%s',
        payment.correlationId,
        payment.amount,
    )
    await request.app.state.queue.rpush(
        settings.QUEUE_NAME, payment.model_dump_json()
    )


@router.get(
    '/payments-summary',
    status_code=HTTPStatus.OK,
    response_model=PaymentsSummaryResponse,
)
async def payments_summary(
    request: Request,
    query: Annotated[PaymentsSummaryFilter, Depends()],
) -> PaymentsSummaryResponse:
    redis: Redis = request.app.state.queue
    logger.info(
        'payments summary requested from=%s to=%s', query.from_, query.to
    )
    return await get_payments_summary(redis, query)
