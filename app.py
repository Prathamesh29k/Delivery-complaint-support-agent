import pandas as pd
import streamlit as st
from ai import smart_handle as handle

st.set_page_config(page_title="Delivery complaint desk", layout="wide")
st.title("Delivery complaint desk")

msg = st.text_area("Try one complaint", "Where is my order ORD12345? It is late.")
if st.button("Draft reply"):
    r = handle(msg)
    (st.warning if r["handoff"] else st.success)(r["reply"])
    st.write(f"Issue: {r['issue']} | Needs a person: {'yes' if r['handoff'] else 'no'}")

st.subheader("Triage a complaint file")
up = st.file_uploader("CSV with a 'message' column", type="csv")
df = pd.read_csv(up if up else "sample_complaints.csv")
if "message" not in df.columns:
    st.error("Add a column named 'message' and upload again.")
    st.stop()
if not up:
    st.caption("Showing made-up sample data.")
out = pd.concat([df[["message"]], pd.DataFrame([handle(m) for m in df["message"].fillna("")])], axis=1)
PRIORITY = {"legal_or_safety": 1, "refund": 2, "damaged": 2, "not_received": 2, "unclear": 3}
out["priority"] = out["issue"].map(PRIORITY).fillna(4).astype(int)
out = out.sort_values("priority")
a, b, c = st.columns(3)
a.metric("Complaints", len(out))
b.metric("Need a person", int(out["handoff"].sum()))
c.metric("Most common issue", out["issue"].mode().iat[0] if len(out) else "none")
st.bar_chart(out["issue"].value_counts())
st.dataframe(out, use_container_width=True)
st.download_button("Download results", out.to_csv(index=False), "triaged.csv")
