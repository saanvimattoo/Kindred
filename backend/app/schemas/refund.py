
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RefundResponse(BaseModel):
    refund_id: int
    return_id: int | None
    amount: Decimal
    status: str
    method: str | None
    initiated_at: datetime
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
