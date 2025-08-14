import json
from datetime import datetime, timezone

from redis.asyncio import Redis
from services.payments import send_payment
from settings import settings


async def worker() -> None:
    queue_client = Redis(host=settings.REDIS_HOST, port=settings.REDIS_PORT)
    while True:
        _, task = await queue_client.blpop(settings.QUEUE_NAME)
        if task:
            payment = json.loads(task)
            requestedAt = datetime.now(timezone.utc).isoformat()
            payment['requestedAt'] = requestedAt

            processor = await send_payment(payment)

            await queue_client.hset(
                'payments',
                payment['correlationId'],
                json.dumps({**payment, 'processor': processor}),
            )
