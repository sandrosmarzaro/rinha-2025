import asyncio
import logging
import time

import httpx
from schemas import HealthStatus
from settings import settings


class _HealthCache:
    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, HealthStatus]] = {}

    def get(self, processor: str) -> HealthStatus | None:
        cached = self._cache.get(processor)
        if cached and (time.time() - cached[0]) < settings.CACHE_TTL_SECONDS:
            return cached[1]
        return None

    def set(self, processor: str, status: HealthStatus) -> None:
        self._cache[processor] = (time.time(), status)

    def invalidate(self, processor: str) -> None:
        self._cache.pop(processor, None)


_health_cache = _HealthCache()
logger = logging.getLogger(__name__)


async def _get_health(processor: str) -> HealthStatus:
    if cached_status := _health_cache.get(processor):
        return cached_status

    url = (
        f'{settings.PAYMENT_PROCESSOR_DEFAULT_URL}{settings.HEALTH_ENDPOINT}'
        if processor == 'default'
        else f'{settings.PAYMENT_PROCESSOR_FALLBACK_URL}{
            settings.HEALTH_ENDPOINT
        }'
    )
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            response.raise_for_status()
            status = HealthStatus(**response.json())
            _health_cache.set(processor, status)
            logger.info(
                'health ok processor=%s min_response_time=%s',
                processor,
                status.min_response_time,
            )
            return status
    except (httpx.HTTPError, httpx.ConnectError):
        status = HealthStatus(failing=True, min_response_time=999999)
        _health_cache.set(processor, status)
        logger.warning('health failing processor=%s', processor)
        return status


async def _choose_processor() -> str:
    while True:
        default = await _get_health('default')
        fallback = await _get_health('fallback')

        if not default.failing:
            logger.info('choosing processor=default')
            return 'default'

        if not fallback.failing:
            logger.info('choosing processor=fallback')
            return 'fallback'

        logger.warning('both processors failing; retrying soon')
        await asyncio.sleep(5)


async def send_payment(payload: dict) -> str:
    while True:
        processor = await _choose_processor()
        url = (
            settings.PAYMENT_PROCESSOR_DEFAULT_URL
            if processor == 'default'
            else settings.PAYMENT_PROCESSOR_FALLBACK_URL
        )

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(f'{url}/payments', json=payload)
                response.raise_for_status()
                logger.info(
                    'payment sent processor=%s amount=%s',
                    processor,
                    payload.get('amount'),
                )
                return processor
        except (httpx.HTTPStatusError, httpx.ConnectError):
            _health_cache.invalidate(processor)
            logger.warning(
                'send failed; invalidating health and retrying processor=%s',
                processor,
            )
            continue
