# Dellivery NDR agent
Run: `pip install -r requirements.txt` then `uvicorn app:app`
Env: `EVAL_MODE=1` (test hooks), `OPS_TOKEN`, `TMS_API_KEY` (optional).
Pages: `/` customer chat, `/ops` console. Test: `pip install pytest && pytest`

Polling: ops console button. One automatic reminder after `REMIND_MINUTES` (default 30).
The ₹ figure is an estimate: ₹150 per resolved shipment, not a confirmed delivery.

## Status
Tested only against a fake TMS. Conversations live in memory and are lost on restart.
Not built: webhook intake, LLM understanding, eval on the 300 samples, per-brand config, voice.
The agent is rule-based and will miss free-form phrasing.

## AI use
Claude wrote this code and these documents. Add here what you checked and changed.
