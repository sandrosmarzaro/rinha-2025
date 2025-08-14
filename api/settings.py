from pydantic import BaseModel, Field


class Settings(BaseModel):
    REDIS_HOST: str = Field(default='redis')
    REDIS_PORT: int = Field(default=6379)

    QUEUE_NAME: str = Field(default='process_payment')

    PAYMENT_PROCESSOR_DEFAULT_URL: str = Field(
        default='http://payment-processor-default:8080'
    )
    PAYMENT_PROCESSOR_FALLBACK_URL: str = Field(
        default='http://payment-processor-fallback:8080'
    )

    CACHE_TTL_SECONDS: int = Field(default=5)
    HEALTH_ENDPOINT: str = Field(default='/payments/service-health')


settings = Settings()
