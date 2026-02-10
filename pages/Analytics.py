import streamlit as st
import pandas as pd
import os
import sys
import json
from google import genai
from google.genai import types

# --- SETUP PATH & UTILS ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

import utils

# --- PAGE CONFIG ---
st.set_page_config(page_title="Forensic Auditor", page_icon="🕵️‍♂️", layout="wide")

# --- GEMINI CLIENT ---
if "GOOGLE_API_KEY" not in os.environ:
    os.environ["GOOGLE_API_KEY"] = st.secrets.get("GOOGLE_API_KEY", "")

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

# --- LOAD DATA ---
data_db = utils.load_data()
history = data_db.get("history", [])

# --- AI FUNCTIONS ---
def parse_csv_gemini(csv_text):
    """
    Parses raw CSV text using Gemini 3 into structured JSON transactions.
    """
    prompt = """
    You are a Data Entry AI.
    TASK: Parse this CSV text. Determine if it's INCOME or EXPENSE based on context.
    Translate item names to English if they are in Indonesian (e.g. "Gaji" -> "Salary").
    
    CSV DATA:
    """ + csv_text + """
    
    OUTPUT JSON FORMAT (Strict):
    {
        "transactions": [
            {
                "date": "YYYY-MM-DD",
                "item": "Item Name (English)",
                "amount": 100000 (Positive Integer),
                "type": "INCOME" or "EXPENSE",
                "category": "Food/Transport/Salary/Subscription/etc"
            }
        ],
        "total_income": 0,
        "total_expense": 0
    }
    """
    try:
        response = client.models.generate_content(
            model=utils.MODEL_NAME,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
            contents=prompt
        )
        return json.loads(response.text)
    except Exception as e:
        st.error(f"AI Parse Error: {str(e)}")
        return None

def get_audit_verdict(df_text):
    """
    Generates a forensic audit report based on transaction history.
    """
    prompt = f"""
    Act as a FORENSIC ACCOUNTANT.
    DATA: {df_text}
    
    TASK:
    1. Give a "Financial Health Score" (0-100).
    2. Identify the "Black Hole" (Most wasteful category).
    3. Provide strategic advice.
    
    Output in Markdown (English).
    """
    try:
        resp = client.models.generate_content(model=utils.MODEL_NAME, contents=prompt)
        return resp.text
    except: return "Audit Failed."

# --- UI LAYOUT ---
st.title("🕵️‍♂️ AI Forensic Audit")
st.caption("Deep dive into your spending habits with Gemini 3 Reasoning.")

# --- DASHBOARD CHARTS ---
if history:
    df = pd.DataFrame(history)
    
    # Ensure correct data types
    if 'amount' in df.columns:
        df['amount'] = pd.to_numeric(df['amount'], errors='coerce').fillna(0)
    
    # Filter only EXPENSES for the bar chart
    expense_df = df[df['status'] == 'EXPENSE'] if 'status' in df.columns else df
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Expenses by Category")
        if not expense_df.empty and 'category' in expense_df.columns:
            # Group by category
            chart_data = expense_df.groupby("category")["amount"].sum()
            st.bar_chart(chart_data)
        else:
            st.info("No expense data to visualize.")
            
    with col2:
        st.subheader("Spending Trend")
        if not df.empty and 'date' in df.columns:
            try:
                df["date"] = pd.to_datetime(df["date"], errors='coerce')
                # Group by date
                trend_data = df.groupby("date")["amount"].sum()
                st.line_chart(trend_data)
            except: 
                st.warning("Could not parse dates for trend chart.")
else:
    st.info("No transaction history available yet.")

st.divider()

# --- IMPORT SECTION ---
with st.expander("📂 Import Bank Statement (CSV)", expanded=True):
    uploaded = st.file_uploader("Upload CSV", type=["csv"])
    if "temp_csv" not in st.session_state: st.session_state.temp_csv = None

    if uploaded and st.button("🚀 Process with Gemini"):
        with st.spinner("AI Reading, Translating & Categorizing..."):
            res = parse_csv_gemini(uploaded.getvalue().decode("utf-8"))
            if res: st.session_state.temp_csv = res

    # Preview & Save
    if st.session_state.temp_csv:
        data_res = st.session_state.temp_csv
        tx_list = data_res.get("transactions", [])
        
        st.write("### AI Analysis Preview")
        st.dataframe(pd.DataFrame(tx_list))
        
        col_a, col_b = st.columns(2)
        with col_a:
             st.metric("Detected Income", utils.format_currency(data_res.get('total_income', 0)))
        with col_b:
             st.metric("Detected Expense", utils.format_currency(data_res.get('total_expense', 0)))

        if st.button("💾 Save to Database", type="primary"):
            for t in tx_list:
                # Update Balance Logic
                if t['type'] == "INCOME":
                    data_db["profile"]["balance"] += t['amount']
                    if "salary" in t['item'].lower():
                        data_db["profile"]["monthly_income"] = t['amount']
                else:
                    data_db["profile"]["balance"] -= t['amount']
                
                # Append to History
                if "history" not in data_db: data_db["history"] = []
                
                data_db["history"].append({
                    "date": t['date'],
                    "item": t['item'],
                    "amount": t['amount'],
                    "category": t['category'],
                    "status": t['type'],  # INCOME / EXPENSE
                    "ai_comment": "Imported via AI Forensic Audit"
                })
                
            utils.save_data(data_db)
            st.session_state.temp_csv = None
            st.success("Database Updated Successfully!")
            st.rerun()

st.divider()

# --- FULL AUDIT REPORT ---
if st.button("🔍 Run Full Forensic Audit"):
    if history:
        with st.spinner("Gemini 3 is analyzing your financial patterns..."):
            # Prepare safe summary for AI context
            df_safe = pd.DataFrame(history)
            cols = ["date", "item", "amount", "category", "status"]
            existing_cols = [c for c in cols if c in df_safe.columns]
            
            # Limit to last 50 transactions to save tokens
            summary = df_safe[existing_cols].tail(50).to_csv(index=False)
            
            report = get_audit_verdict(summary)
            
            with st.container(border=True):
                st.markdown("### 📑 AI Forensic Report")
                st.markdown(report)
    else:
        st.warning("Not enough data to run an audit.")