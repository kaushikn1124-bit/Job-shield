import streamlit as st
import detector

st.set_page_config(page_title="Job Shield", page_icon="🛡️")
st.title("🛡️ Job Shield")
st.caption("AI-powered fake job & internship detector")

text = st.text_area("Paste the job / internship posting", height=250)
col1, col2 = st.columns(2)
email = col1.text_input("Recruiter email (optional)")
url = col2.text_input("Apply link (optional)")

if st.button("Scan posting", type="primary"):
    if not text.strip():
        st.warning("Please paste a posting first.")
    else:
        r = detector.check(text, email, url)
        icon = {"LIKELY FAKE": "🚨", "SUSPICIOUS": "⚠️", "LOOKS LEGIT": "✅"}[r["verdict"]]
        st.subheader(f"{icon} {r['verdict']}")
        st.progress(int(r["score"]), text=f"Risk score: {r['score']}/100")

        m1, m2 = st.columns(2)
        m1.metric("AI model score", "n/a" if r["ml_score"] is None else r["ml_score"])
        m2.metric("Red-flag score", r["rule_score"])

        if r["reasons"]:
            st.markdown("**Red flags found:**")
            for reason in r["reasons"]:
                st.write(f"- {reason}")
        else:
            st.info("No obvious red flags, but always verify the company independently.")

st.divider()
st.caption("This is a screening aid, not proof. Never pay money to get a job, "
           "and verify companies on their official website / LinkedIn.")
