from agent import handle

def test_refund_goes_to_person():
    assert handle("refund ORD10001")["handoff"]

def test_unclear_goes_to_person():
    assert handle("hello??")["handoff"]

def test_delay_without_id_asks_for_it():
    assert "order ID" in handle("my parcel is late")["reply"]

from ai import smart_handle

def test_ai_labels_unclear():
    assert smart_handle("hmm", model=lambda t: "refund")["handoff"]

def test_bad_ai_answer_stays_with_person():
    assert smart_handle("hmm", model=lambda t: "give free money")["issue"] == "unclear"
