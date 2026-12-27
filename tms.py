import hashlib, json, os, time
from collections import deque
import httpx

BASE = os.getenv("TMS_URL", "https://d2fx6o52qv8n2b.cloudfront.net")
_calls = {}

class TMSError(Exception): pass

class TMS:
    def __init__(self, key, http=None, sleep=time.sleep):
        self.key, self.sleep = key, sleep
        self.http = http or httpx.Client(base_url=BASE, timeout=10)

    def _throttle(self):
        q = _calls.setdefault(self.key, deque())
        while q and time.time() - q[0] > 60: q.popleft()
        if len(q) >= 30: self.sleep(60 - (time.time() - q[0]))
        q.append(time.time())

    def call(self, method, path, body=None, idem=None):
        h = {"Authorization": f"Bearer {self.key}"}
        if idem: h["Idempotency-Key"] = idem
        for attempt in range(6):
            self._throttle()
            try:
                r = self.http.request(method, path, json=body, headers=h)
            except httpx.HTTPError:
                self.sleep(2 ** attempt * 0.5); continue
            if r.status_code == 429: self.sleep(float(r.headers.get("Retry-After", 2)))
            elif r.status_code >= 500: self.sleep(2 ** attempt * 0.5)
            elif r.status_code >= 400: raise TMSError(f"{r.status_code} on {path}")
            else: return r.json()
        raise TMSError(f"gave up on {path}")

    def write(self, awb, action, body):
        # Same key on every retry, so a lost response cannot apply a write twice.
        idem = hashlib.sha256(json.dumps([awb, action, body], sort_keys=True).encode()).hexdigest()
        return self.call("POST", f"/v1/shipments/{awb}/{action}", body, idem)

    def open_ndrs(self):
        page = 1
        while page:
            d = self.call("GET", f"/v1/ndr?status=open&page={page}&per_page=50")
            yield from d.get("data") or d.get("items") or d.get("events") or []
            page = d.get("next_page")
