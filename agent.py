"""Rule-based triage: find the issue, reply, or hand over to a human."""
import re

# Order matters: risky issues are checked first.
RULES = [
    ("legal_or_safety", r"legal|lawyer|police|court|fraud|injur|consumer forum", True),
    ("refund", r"refund|money back|paisa wapas|compensat", True),
    ("damaged", r"damag|broken|torn|leak|toot", True),
    ("not_received", r"marked delivered|not received|never (got|came)|missing|nahi mila", True),
    ("wrong_address", r"wrong address|change.*address|address.*(wrong|change)", False),
    ("delay", r"late|delay|where is|still not|pending|kab|track", False),
]
REPLIES = {
    "delay": "Sorry for the delay. We are checking the latest status of order {id}.",
    "wrong_address": "Please send the correct address and PIN code for order {id}.",
}
HANDOFF = "Sorry about this. I have passed order {id} to our team for review."

def find_order_id(text):
    m = re.search(r"\b[A-Z]{2,4}\d{4,}\b", text.upper())
    return m.group() if m else None

def handle(text, order_id=None):
    text = str(text or "").strip()
    low = text.lower()
    order_id = order_id or find_order_id(text)
    issue, risky = next(((n, r) for n, p, r in RULES if re.search(p, low)), ("unclear", True))
    if not order_id and not risky:
        return {"issue": issue, "order_id": None, "handoff": False,
                "reply": "Please share your order ID so we can check."}
    template = HANDOFF if risky else REPLIES[issue]
    return {"issue": issue, "order_id": order_id, "handoff": risky,
            "reply": template.format(id=order_id or "(ID not given)")}
