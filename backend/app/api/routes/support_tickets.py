
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order, SupportTicket
from app.schemas.support_ticket import (
    SupportTicketCreate,
    SupportTicketResponse,
)


router = APIRouter(
    prefix="/customers/{customer_id}/support-tickets",
    tags=["Support Tickets"],
)


@router.post(
    "",
    response_model=SupportTicketResponse,
    status_code=201,
)
def create_support_ticket(
    customer_id: int,
    request: SupportTicketCreate,
    db: Session = Depends(get_db),
):
    if not request.confirmed:
        raise HTTPException(
            400, "Explicit ticket creation confirmation is required."
        )

    if request.priority not in {"low", "normal", "high"}:
        raise HTTPException(
            422, "Priority must be low, normal, or high."
        )

    order_id = None

    if request.order_number:
        order = db.scalar(
            select(Order).where(
                Order.customer_id == customer_id,
                Order.order_number == request.order_number,
            )
        )

        if order is None:
            raise HTTPException(
                404, "Order not found for this customer."
            )

        order_id = order.order_id

    ticket = SupportTicket(
        customer_id=customer_id,
        order_id=order_id,
        subject=request.subject,
        description=request.description,
        category=request.category,
        priority=request.priority,
        status="open",
    )

    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return ticket


@router.get(
    "",
    response_model=list[SupportTicketResponse],
)
def get_customer_support_tickets(
    customer_id: int,
    db: Session = Depends(get_db),
):
    tickets = db.scalars(
        select(SupportTicket)
        .where(SupportTicket.customer_id == customer_id)
        .order_by(SupportTicket.created_at.desc())
    ).all()

    return tickets


@router.get(
    "/{ticket_id}",
    response_model=SupportTicketResponse,
)
def get_support_ticket(
    customer_id: int,
    ticket_id: int,
    db: Session = Depends(get_db),
):
    ticket = db.scalar(
        select(SupportTicket).where(
            SupportTicket.ticket_id == ticket_id,
            SupportTicket.customer_id == customer_id,
        )
    )

    if ticket is None:
        raise HTTPException(
            404, "Support ticket not found for this customer."
        )

    return ticket
