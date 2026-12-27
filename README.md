# Delivery complaint desk
Run: `pip install -r requirements.txt` then `streamlit run app.py`
Test: `pip install pytest` then `pytest`

Flow: message -> keyword rules (agent.py) -> reply, or hand over to a person.
Limits: keywords miss spelling variants and mixed issues (first match wins).
No live order lookup. If ANTHROPIC_API_KEY is set, AI labels only messages the rules cannot. Replies stay fixed templates.
AI use: an AI assistant (Claude) drafted the starter code. Add what you changed and checked.
https://delivery-complaint-support-agent-55naesqg3nsapxrvsvcfcb.streamlit.app/
