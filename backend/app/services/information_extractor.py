import re

from app.schemas.conversation import Intent
from app.schemas.extraction import (
    ConversationSignal,
    ExtractedInformation,
)


NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


FIELD_ALIASES = {
    "recipient name": "recipient_name",
    "recipient": "recipient_name",
    "name": "recipient_name",
    "phone": "phone",
    "phone number": "phone",
    "address line 1": "address_line1",
    "address line 2": "address_line2",
    "street address": "address_line1",
    "address": "address_line1",
    "city": "city",
    "state": "state",
    "postal code": "postal_code",
    "zip code": "postal_code",
    "pincode": "postal_code",
    "country": "country",
    "issue": "issue_description",
    "description": "issue_description",
    "reason": "reason",
}


CONFIRM_STARTS = {
    "yes", "yeah", "yep", "yup", "sure", "ok", "okay",
    "confirm", "confirmed", "proceed", "correct", "right",
}
CONFIRM_PHRASES = {
    "go ahead", "do it", "please do", "sounds good",
    "that's right", "thats right", "that is right",
}
REJECT_STARTS = {"no", "nope", "nah", "stop"}
REJECT_PHRASES = {
    "never mind", "nevermind", "don't proceed", "discard",
    "forget it", "leave it",
}
BLOCKERS = {
    "not", "dont", "don't", "no", "but", "wait",
    "actually", "instead", "except", "change",
}


def extract_order_number(message):
    match = re.search(
        r"\b[A-Z0-9]+-ORD-\d+\b",
        message,
        re.IGNORECASE,
    )

    return match.group(0).upper() if match else None


def extract_signal(message):

    text = re.sub(r"[^a-z' ]", " ", message.lower())
    text = " ".join(text.split())
    words = text.split()

    if not words:
        return ConversationSignal.NONE

    if re.search(r"\b(actually|instead|correction|i meant)\b", text):
        return ConversationSignal.CORRECT

    short = len(words) <= 5

    if short and (
        words[0] in REJECT_STARTS
        or any(p in text for p in REJECT_PHRASES)
    ):
        return ConversationSignal.REJECT

    if (
        short
        and not (set(words) & BLOCKERS)
        and (
            words[0] in CONFIRM_STARTS
            or any(p in text for p in CONFIRM_PHRASES)
        )
    ):
        return ConversationSignal.CONFIRM

    return ConversationSignal.NONE


def extract_reason(message):

    text = message.lower()

    if any(term in text for term in (
        "wrong item",
        "wrong product",
        "incorrect item",
        "wrong_item",
    )):
        return "wrong_item"

    if any(term in text for term in (
        "defective",
        "damaged",
        "broken",
        "faulty",
        "not working",
    )):
        return "defective"

    return None


def extract_quantity(message):

    text = message.lower()

    match = re.search(
        r"\bquantity\s*:\s*(\d+)\b",
        text,
    )

    if match:
        quantity = int(match.group(1))
        return quantity if quantity > 0 else None

    match = re.search(
        r"\breturn\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b",
        text,
    )

    if match:
        value = match.group(1)

        if value.isdigit():
            quantity = int(value)
            return quantity if quantity > 0 else None

        return NUMBER_WORDS.get(value)

    return None


def extract_item_index(message):

    match = re.search(
        r"\bitem\s*:?\s*(\d+)\b",
        message,
        re.IGNORECASE,
    )

    if match:
        index = int(match.group(1))
        return index if index > 0 else None

    return None


def extract_intent(message):

    text = message.lower()

    if any(term in text for term in (
        "support ticket",
        "human agent",
        "customer support",
        "escalate",
        "speak to a human",
        "talk to a human",
    )):
        return Intent.SUPPORT_TICKET

    if "address" in text and any(
        word in text for word in (
            "change", "update", "modify", "correct"
        )
    ):
        return Intent.CHANGE_ADDRESS

    if re.search(r"\bcancel\b", text):
        return Intent.CANCEL_ORDER

    if re.search(r"\brefund\b", text):
        return Intent.REFUND_STATUS

    if re.search(r"\b(return|send back)\b", text):
        return Intent.RETURN_ORDER

    if (
        "deliver" not in text
        and "ship" not in text
        and any(term in text for term in (
            "what's in", "what is in", "whats in",
            "what did i order", "what i ordered",
            "items in", "did i pay", "how much",
            "order total", "payment status",
            "details", "tell me about",
            "about my order", "about order",
            "information about",
        ))
    ):
        return Intent.ORDER_DETAILS

    if any(term in text for term in (
        "proof of delivery",
        "delivered to",
        "marked as delivered",
        "when was my order delivered",
    )):
        return Intent.DELIVERY_INFORMATION

    if re.search(r"\b(delayed|delay|late)\b", text):
        return Intent.DELIVERY_DELAY

    if any(term in text for term in (
        "track",
        "where is my order",
        "order status",
        "shipment status",
    )):
        return Intent.TRACK_ORDER

    if any(term in text for term in (
        "my orders",
        "order history",
        "recent orders",
    )):
        return Intent.ORDER_HISTORY

    return Intent.UNKNOWN


def extract_labeled_fields(message):

    fields = {}

    for line in message.splitlines():

        if ":" not in line:
            continue

        label, value = line.split(":", 1)

        label = label.strip().lower()
        value = value.strip()

        field = FIELD_ALIASES.get(label)

        if field and value:
            fields[field] = value

    return fields


def extract_information(message):

    fields = {
        "intent": extract_intent(message),
        "signal": extract_signal(message),
        "order_number": extract_order_number(message),
        "item_index": extract_item_index(message),
        "quantity": extract_quantity(message),
        "reason": extract_reason(message),
    }

    fields.update(extract_labeled_fields(message))

    return ExtractedInformation.model_validate(fields)