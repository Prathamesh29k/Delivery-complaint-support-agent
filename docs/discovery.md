# Discovery note
**Users:** customers with a failed COD delivery; Dellivery ops; D2C brands.
**Today:** delivery fails, ops calls the customer by hand, unfixed cases return to origin at ₹150 to ₹200 each. About 18% of COD orders fail on first attempt.
**Success metrics:** RTO rate, re-attempt success, share contacted, time to resolve.
**In scope:** chat in 4 languages, re-attempt, address, prepaid, RTO, opt-out, human takeover.
**Out of scope for this version:** voice, real WhatsApp, per-brand settings.
**Risks:** wrong reschedule from misread text (mitigated by confirmation), flaky TMS (retries, idempotency key), PII exposure (masked logs, no LLM), unofficial data shapes (not yet verified on the sandbox).
