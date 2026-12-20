import re

from sqlalchemy.orm import Session
from app.models.order import Order


DIGIT_WORDS = {
    "zero": "0",
    "oh": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
}

NUMBER_PATTERN = (
    r"\d+|zero|oh|one|two|three|four|"
    r"five|six|seven|eight|nine"
)

SEQUENCE_PATTERN = (
    rf"(?:{NUMBER_PATTERN})"
    rf"(?:[\s,-]+(?:{NUMBER_PATTERN}))*"
)


def extract_short_reference(
    message: str,
    expecting_order: bool = False,
) -> str | None:

    text = message.lower().strip()

    match = re.search(
        rf"\border\s+"
        rf"(?:(?:number|id|no\.?)\s*)?"
        rf"(?:is\s+)?"
        rf"#?\s*({SEQUENCE_PATTERN})\b",
        text,
    )

    if match is None and expecting_order:

        match = re.fullmatch(
            rf"\s*({SEQUENCE_PATTERN})[.!?]?\s*",
            text,
        )

    if match is None:
        return None

    tokens = re.split(
        r"[\s,-]+",
        match.group(1),
    )

    digits = "".join(
        DIGIT_WORDS.get(token, token)
        for token in tokens
    )

    if not digits.isdigit():
        return None

    return digits


def resolve_order_reference(
    customer_id: int,
    message: str,
    db: Session,
    expecting_order: bool = False,
) -> tuple[str | None, str | None]:

    full_match = re.search(
        r"\b[A-Z0-9]+-ORD-\d+\b",
        message,
        re.IGNORECASE,
    )

    if full_match:
        return full_match.group(0).upper(), None

    short_reference = extract_short_reference(
        message,
        expecting_order,
    )

    latest_requested = bool(
        re.search(
            r"\b(?:latest|most recent|last)\s+order\b",
            message,
            re.IGNORECASE,
        )
    )

    if short_reference is None and not latest_requested:
        return None, None

    orders = (
        db.query(Order)
        .filter(Order.customer_id == customer_id)
        .order_by(
            Order.order_date.desc(),
            Order.order_id.desc(),
        )
        .all()
    )

    if latest_requested and short_reference is None:

        if not orders:
            return None, "You don't have any orders yet."

        return orders[0].order_number, None

    normalized = short_reference.lstrip("0") or "0"

    matches = []

    for order in orders:

        suffix = re.search(
            r"(\d+)$",
            order.order_number,
        )

        if suffix is None:
            continue

        order_suffix = suffix.group(1).lstrip("0") or "0"

        if order_suffix == normalized:
            matches.append(order.order_number)

    if len(matches) == 1:
        return matches[0], None

    if len(matches) > 1:

        options = ", ".join(matches)

        return None, (
            f"I found multiple matching orders: {options}. "
            "Please specify the full order number."
        )

    return None, (
        f"I couldn't find order number {short_reference} "
        "among your orders. Please check the number."
    )