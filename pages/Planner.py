import streamlit as st
import pandas as pd
import os
import sys
import json
import datetime
from google import genai
from google.genai import types

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

import utils

# --- PAGE CONFIG ---
st.set_page_config(page_title="Strategic Planner", page_icon="📅", layout="wide")

# --- GEMINI CLIENT ---
if "GOOGLE_API_KEY" not in os.environ:
    os.environ["GOOGLE_API_KEY"] = st.secrets.get("GOOGLE_API_KEY", "")

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

# --- LOAD DATA ---
data = utils.load_data()
profile = data.get("profile", {})
goals = data.get("goals", [])

# --- NEW FEATURE: AUTO-ALLOCATION (PAYDAY SIMULATOR) ---
def simulate_payday_allocation(data):
    """
    Simulates receiving a salary and autonomously allocating funds to high-priority goals.
    """
    income = data["profile"].get("monthly_income", 0)
    fixed = data["profile"].get("fixed_expenses", 0)
    
    # 1. Add Income to Balance
    data["profile"]["balance"] += income
    
    # 2. Calculate Auto-Debit (e.g., 30% of disposable income)
    disposable = max(0, income - fixed)
    auto_save_amount = disposable * 0.30 
    
    # 3. Find High Priority Goal
    allocated = False
    for goal in data["goals"]:
        if goal["priority"] == "High":
            goal["saved_amount"] += auto_save_amount
            # Deduct from main balance (transfer to goal)
            data["profile"]["balance"] -= auto_save_amount 
            allocated = True
            break 
    
    # Fallback to Medium if no High priority found
    if not allocated:
        for goal in data["goals"]:
             if goal["priority"] == "Medium":
                goal["saved_amount"] += auto_save_amount
                data["profile"]["balance"] -= auto_save_amount
                allocated = True
                break
                
    utils.save_data(data)
    return auto_save_amount

# --- AI STRATEGIST (REALISTIC MODE) ---
def get_ai_strategy(profile, goals):
    balance = profile.get("balance", 0)
    total_target = sum([g.get('target_amount', 0) for g in goals])
    total_saved = sum([g.get('saved_amount', 0) for g in goals])
    gap = total_target - total_saved
    
    inc = profile.get("monthly_income", 0)
    fix = profile.get("fixed_expenses", 0)
    flow = inc - fix
    
    # --- REALISTIC SAVING RATE LOGIC ---
    # Assume max saving capacity is 60% of disposable income (need 40% for food/lifestyle)
    max_realistic_saving = flow * 0.60 
    
    prompt = f"""
    Act as a FINANCIAL STRATEGIST (REALISTIC HUMAN MODE).
    
    USER STATS:
    - Disposable Income (Flow): {flow}/month
    - REALISTIC Max Saving Capacity: {max_realistic_saving}/month (Assume 40% is needed for food/lifestyle).
    - Current Cash Balance: {balance}
    - Total Goals Gap: {gap}
    
    TASKS:
    1. Calculate Time to Goal based on REALISTIC Capacity ({max_realistic_saving}), NOT the full flow.
    2. If Gap > Cash + (Realistic Capacity * 6 months), declare UNREALISTIC/IMPOSSIBLE.
    3. Be harsh. If the user wants to buy a Ferrari with low income, roast them.
    
    OUTPUT JSON:
    {{
        "analysis": "Explanation (English). Explain that you only count 60% of income for savings.",
        "daily_food_limit": 50000,
        "daily_transport_limit": 20000,
        "monthly_savings_suggestion": {int(max_realistic_saving)},
        "verdict": "REALISTIC" or "UNREALISTIC"
    }}
    """
    try:
        response = client.models.generate_content(
            model=utils.MODEL_NAME,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
            contents=prompt
        )
        return json.loads(response.text)
    except: return None

# --- UI START ---
st.title("📅 Strategic Goal Planner")

# --- PAYDAY SIMULATOR (DEMO) ---
with st.expander("💰 Payday Simulator (Autonomous Agent Demo)", expanded=False):
    st.info("Click below to simulate receiving monthly salary & Auto-Allocating 30% to High Priority Goal.")
    if st.button("🚀 Receive Salary & Auto-Save"):
        amt = simulate_payday_allocation(data)
        st.success(f"Salary Received! System autonomously allocated {utils.format_currency(amt)} to your top goal.")
        st.rerun()

# 1. TOP METRICS
col_m1, col_m2, col_m3 = st.columns(3)
total_needed = sum([g.get('target_amount', 0) for g in goals])
total_collected = sum([g.get('saved_amount', 0) for g in goals])

col_m1.metric("💵 Wallet Balance", utils.format_currency(profile.get("balance", 0)))
col_m2.metric("🎯 Total Target", utils.format_currency(total_needed))
col_m3.metric("💰 Total Saved", utils.format_currency(total_collected), delta=f"{(total_collected/total_needed)*100:.1f}%" if total_needed > 0 else "0%")

st.divider()

# 2. GOALS LIST
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("Your Active Goals")
    
    if not goals:
        st.info("No goals yet. Add one!")
    else:
        for idx, goal in enumerate(goals):
            with st.container(border=True):
                # Header Goal
                c_tit, c_prio = st.columns([3, 1])
                c_tit.markdown(f"### 🚩 {goal.get('name')}")
                
                # Priority Badge
                prio_color = "red" if goal['priority'] == "High" else "orange" if goal['priority'] == "Medium" else "green"
                c_prio.markdown(f":{prio_color}[**{goal['priority']}**]")
                
                # Progress Bar
                tgt = goal.get('target_amount', 1)
                saved = goal.get('saved_amount', 0)
                prog = min(saved / tgt, 1.0) if tgt > 0 else 0
                
                st.progress(prog)
                
                # Details
                c_info1, c_info2 = st.columns(2)
                c_info1.caption(f"Collected: **{utils.format_currency(saved)}**")
                c_info2.caption(f"Target: **{utils.format_currency(tgt)}**")
                
                st.divider()
                
                # Action Buttons
                c_act1, c_act2 = st.columns([3, 1])
                
                with c_act1:
                    # Use unique keys for popover form
                    with st.popover("➕ Manual Save", use_container_width=True):
                        st.write(f"Add savings to **{goal['name']}**")
                        amount_key = f"save_amount_{idx}"
                        amount_to_save = st.number_input("Amount (IDR)", min_value=0, max_value=int(profile.get('balance', 0)), step=50000, key=amount_key)
                        
                        if st.button("Confirm Save", key=f"btn_save_{idx}"):
                            if amount_to_save > 0 and amount_to_save <= profile['balance']:
                                data["profile"]["balance"] -= amount_to_save
                                data["goals"][idx]["saved_amount"] += amount_to_save
                                utils.save_data(data)
                                st.success("Saved!")
                                st.rerun()
                            else:
                                st.error("Invalid amount or insufficient balance.")
                                
                with c_act2:
                    if st.button("🗑️", key=f"del_{idx}", help="Delete Goal"):
                        goals.pop(idx)
                        utils.save_data(data)
                        st.rerun()

# 3. ADD GOAL FORM
with col_right:
    st.subheader("➕ New Goal")
    with st.form("add_goal"):
        name = st.text_input("Goal Name")
        price = st.number_input("Target Price (IDR)", min_value=100000, step=500000)
        # Fix Date Input: Ensure it's not None
        deadline = st.date_input("Target Date", value=datetime.date.today() + datetime.timedelta(days=365))
        prio = st.selectbox("Priority", ["High", "Medium", "Low"])
        
        if st.form_submit_button("Create Goal"):
            if price > 0 and name:
                new_goal = {
                    "name": name,
                    "target_amount": price,
                    "saved_amount": 0,
                    "priority": prio,
                    "deadline": str(deadline)
                }
                if "goals" not in data: data["goals"] = []
                data["goals"].append(new_goal)
                utils.save_data(data)
                st.success("Goal Created!")
                st.rerun()
            else:
                st.warning("Please enter valid name and price.")

# 4. AI STRATEGY CENTER
st.divider()
st.header("🤖 AI Strategy Center")

col_ai1, col_ai2 = st.columns([1, 3])
with col_ai1:
    if st.button("🔄 Recalculate (Realistic Mode)", type="primary", use_container_width=True):
        with st.spinner("Gemini 3 is calculating realistic feasibility..."):
            plan = get_ai_strategy(profile, goals)
            if plan:
                data["budget_plan"] = plan
                utils.save_data(data)
                st.rerun()

with col_ai2:
    plan_db = data.get("budget_plan", {})
    if plan_db:
        # Display Verdict
        verdict = plan_db.get("verdict", "REALISTIC")
        analysis = plan_db.get("analysis", "No analysis yet.")
        
        if verdict == "UNREALISTIC":
            st.error(f"⚠️ **IMPOSSIBLE GOAL DETECTED:**\n\n{analysis}", icon="🔥")
        else:
            st.success(f"✅ **GOAL IS FEASIBLE:**\n\n{analysis}", icon="🌱")
            
        st.write("### 📉 Recommended Daily Limits")
        c1, c2, c3 = st.columns(3)
        c1.metric("🍱 Food Limit", utils.format_currency(plan_db.get('daily_food_limit', 0)))
        c2.metric("🛵 Transport Limit", utils.format_currency(plan_db.get('daily_transport_limit', 0)))
        c3.metric("💰 Realistic Monthly Save", utils.format_currency(plan_db.get('monthly_savings_suggestion', 0)))
    else:
        st.info("Click 'Recalculate' to get an AI assessment of your goals.")