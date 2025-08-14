from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PaymentRequest(BaseModel):
    correlationId: UUID
    amount: Decimal


class HealthStatus(BaseModel):
    failing: bool
    min_response_time: int = Field(alias='minResponseTime')

    model_config = ConfigDict(populate_by_name=True)


class PaymentsSummaryFilter(BaseModel):
    from_: str | None = Field(None, alias='from')
    to: str | None = Field(None)

    model_config = ConfigDict(populate_by_name=True)

    def parse_from_dt(self) -> datetime | None:
        return datetime.fromisoformat(self.from_) if self.from_ else None

    def parse_to_dt(self) -> datetime | None:
        return datetime.fromisoformat(self.to) if self.to else None


class ProcessorSummaryResponse(BaseModel):
    totalRequests: int
    totalAmount: Decimal


class PaymentsSummaryResponse(BaseModel):
    default: ProcessorSummaryResponse
    fallback: ProcessorSummaryResponse
