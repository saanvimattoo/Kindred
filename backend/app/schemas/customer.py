from pydantic import BaseModel, ConfigDict


class CustomerResponse(BaseModel):
    customer_id: int
    name: str
    email: str
    phone: str | None
    status: str

    model_config = ConfigDict(from_attributes=True)