import streamlit as st
import utils
import os
import json
import datetime
from google import genai
from google.genai import types

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="T.A.M.A Dashboard", page_icon="🛡️", layout="wide")

# --- GEMINI CLIENT SETUP ---
# Ensure API Key is set in environment or secrets
if "GOOGLE_API_KEY" not in os.environ:
    os.environ["GOOGLE_API_KEY"] = st.secrets.get("GOOGLE_API_KEY", "")

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

# --- LOAD DATA ---
data = utils.load_data()
profile = data.get("profile", {})
goals = data.get("goals", [])

# Handle Empty Goal (Fallback)
main_goal = goals[0] if goals else {"name": "No Goal", "target_amount": 1, "saved_amount": 0}

# --- SESSION STATE ---
if "draft_transaction" not in st.session_state: 
    st.session_state.draft_transaction = None
if "last_processed_audio" not in st.session_state: 
    st.session_state.last_processed_audio = None

# --- CORE FUNCTION: VOICE PROCESSING ---
def process_voice_to_transaction(audio_bytes, financial_data):
    """
    Uses Gemini 3 Multimodal to process audio directly into structured JSON transaction data.
    """
    user_prof = financial_data.get("profile", {})
    inc = user_prof.get("monthly_income", 0)
    exp = user_prof.get("fixed_expenses", 0)
    power = inc - exp
    
    current_goal = main_goal.get('name', 'General Saving')

    # System Instructions for the AI Agent
    prompt = f"""
    Act as an AI Financial Assistant.
    User speaks in Indonesian/English.
    
    TASKS:
    1. Extract items & prices.
    2. TRANSLATE items to English (e.g., "Bensin" -> "Gasoline").
    3. Categorize: "NEEDS", "WANTS", "EMERGENCY".
    4. Context: User has IDR {power} saving power. Goal: {current_goal}.
    
    OUTPUT JSON:
    {{
        "items": [{{"name": "Item (Eng)", "price": 10000, "category": "WANTS"}}],
        "total": 10000,
        "consequence_message": "Brief analysis of spending impact."
    }}
    """
    
    try:
        response = client.models.generate_content(
            model=utils.MODEL_NAME, 
            config=types.GenerateContentConfig(response_mime_type="application/json"),
            contents=[prompt, types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")]
        )
        return json.loads(response.text)
    except Exception as e:
        st.error(f"❌ AI Error: {e}")
        return None

# --- UI LAYOUT ---
st.title("🛡️ T.A.M.A Command Center")

# Header Section
col_head1, col_head2 = st.columns([4, 1])

with col_head1:
    st.markdown(f"""
    <div style='background-color: #1F2937; padding: 15px; border-radius: 10px; border-left: 5px solid #00FF94;'>
        <h4>👋 Welcome back, {profile.get('name', 'User')}!</h4>
        <p style='margin:0; color: #9CA3AF;'>
            System Status: <span style='color: #00FF94; font-weight: bold;'>ONLINE</span> • 
            AI Model: <span style='color: #60A5FA; font-weight: bold;'>{utils.MODEL_NAME}</span>
        </p>
    </div>
    """, unsafe_allow_html=True)

st.write("")

# Financial Metrics
saving_power, months_left = utils.calculate_projection(data)
progress = main_goal["saved_amount"] / main_goal["target_amount"] if main_goal["target_amount"] > 0 else 0

col1, col2, col3 = st.columns(3)
col1.metric("💰 Balance", utils.format_currency(profile.get("balance", 0)))
col2.metric("⚠️ Fixed Exp", utils.format_currency(profile.get("fixed_expenses", 0)))
col3.metric(f"🎯 {main_goal.get('name')}", f"{progress*100:.1f}%", f"{months_left:.1f} Mo. Left")
st.progress(progress)
st.divider()

# --- DAILY TRACKER SECTION ---
st.subheader("📊 Today's Limit Tracker")

# Get Budget Plan
plan = data.get("budget_plan", {})
limit_food = plan.get("daily_food_limit", 50000) 
limit_transport = plan.get("daily_transport_limit", 20000)

# Calculate Spending
spent_food, spent_transport = utils.calculate_today_spending(data.get("history", []))

col_track1, col_track2 = st.columns(2)

with col_track1:
    st.write(f"🍱 **Food & Drink** ({utils.format_currency(spent_food)} / {utils.format_currency(limit_food)})")
    # Calculate percentage (max 1.0)
    prog_food = min(spent_food / limit_food, 1.0) if limit_food > 0 else 0.0
    st.progress(prog_food)
    if spent_food > limit_food:
        st.caption("❌ OVER LIMIT!")

with col_track2:
    st.write(f"🛵 **Transport** ({utils.format_currency(spent_transport)} / {utils.format_currency(limit_transport)})")
    prog_trans = min(spent_transport / limit_transport, 1.0) if limit_transport > 0 else 0.0
    st.progress(prog_trans)

# --- VOICE LOGGING SECTION ---
st.subheader("🎙️ Quick Log (AI Translator)")
with st.container(border=True):
    audio_val = st.audio_input("Record Voice")
    
    # Process Audio if New
    if audio_val and st.session_state.last_processed_audio != audio_val.getvalue():
        with st.spinner("AI Translating & Processing..."):
            res = process_voice_to_transaction(audio_val.getvalue(), data)
            if res:
                st.session_state.draft_transaction = res
                st.session_state.last_processed_audio = audio_val.getvalue()

    # Transaction Confirmation
    if st.session_state.draft_transaction:
        draft = st.session_state.draft_transaction
        st.write(f"**Analysis:** {draft.get('consequence_message')}")
        st.table(draft.get('items'))
        
        if st.button("✅ SAVE (English Database)", type="primary"):
            # Update Balance
            data["profile"]["balance"] -= draft['total']
            
            # Save History
            if "history" not in data: data["history"] = []
            
            for item in draft['items']:
                data["history"].append({
                    "date": datetime.date.today().isoformat(),
                    "item": item["name"],
                    "amount": item["price"],
                    "status": "EXPENSE",
                    "category": item["category"],
                    "ai_comment": draft.get('consequence_message')
                })
            
            utils.save_data(data)
            st.success("Transaction Saved Successfully!")
            st.session_state.draft_transaction = None
            st.rerun()

# --- SIDEBAR (DEV TOOLS) ---
with st.sidebar:
    st.divider()
    with st.expander("🔧 Developer Tools (Hidden)", expanded=False):
        new_balance = st.number_input("Set Balance", value=10000000)
        if st.button("Update Balance"):
            data["profile"]["balance"] = new_balance
            utils.save_data(data)
            st.rerun()