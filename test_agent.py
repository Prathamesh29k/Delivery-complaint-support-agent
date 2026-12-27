import httpx
from agent import reply, mask
from tms import TMS

def make(lose_first=False):
    applied, state = set(), {"lost": lose_first}
    def handler(req):
        if req.method == "GET": return httpx.Response(200, json={"serviceable": True})
        applied.add(req.headers["Idempotency-Key"])
        if state["lost"]:
            state["lost"] = False; return httpx.Response(500)
        return httpx.Response(200, json={})
    tms = TMS("k", httpx.Client(transport=httpx.MockTransport(handler), base_url="http://x"), sleep=lambda s: None)
    return tms, applied, {"awb": "A1", "lang": "en", "status": "open", "pending": None}

def test_lost_response_writes_once():
    tms, applied, c = make(lose_first=True)
    reply(c, "kal shaam ko bhej do", tms)
    assert not applied
    reply(c, "haan", tms)
    assert c["status"] == "resolved" and len(applied) == 1

def test_stop_and_cancel():
    tms, _, c = make(); reply(c, "STOP", tms); assert c["status"] == "opted_out"
    tms, _, c = make(); reply(c, "cancel it", tms); reply(c, "yes", tms); assert c["status"] == "rto"

def test_tamil_and_hindi_slot():
    for text, yes in [("நாளை காலை", "ஆம்"), ("कल सुबह", "हाँ")]:
        tms, _, c = make(); reply(c, text, tms); reply(c, yes, tms); assert c["status"] == "resolved"

def test_mask(): assert mask("call 9876543210") == "call ******3210"
