from __future__ import annotations

import json
import logging
from datetime import datetime
from decimal import Decimal

from redis.asyncio import Redis
from schemas import (
    PaymentsSummaryFilter,
    PaymentsSummaryResponse,
    ProcessorSummaryResponse,
)


async def get_payments_summary(
    redis: Redis, query: PaymentsSummaryFilter
) -> PaymentsSummaryResponse:
    from_dt = query.parse_from_dt()
    to_dt = query.parse_to_dt()
    logger = logging.getLogger(__name__)
    logger.info('building payments summary from=%s to=%s', from_dt, to_dt)

    payments_raw = await redis.hvals('payments')

    result: dict[str, dict[str, Decimal | int]] = {
        'default': {'totalRequests': 0, 'totalAmount': Decimal('0')},
        'fallback': {'totalRequests': 0, 'totalAmount': Decimal('0')},
    }

    for raw in payments_raw:
        payment = json.loads(raw)

        if from_dt or to_dt:
            requested_at_str = payment.get('requestedAt')
            if not requested_at_str:
                continue

            requested_at = datetime.fromisoformat(requested_at_str)

            if from_dt and requested_at < from_dt:
                continue

            if to_dt and requested_at > to_dt:
                continue

        processor = payment.get('processor', 'default')

        result[processor]['totalRequests'] += 1
        result[processor]['totalAmount'] += Decimal(str(payment['amount']))

    return PaymentsSummaryResponse(
        default=ProcessorSummaryResponse(**result['default']),
        fallback=ProcessorSummaryResponse(**result['fallback']),
    )
