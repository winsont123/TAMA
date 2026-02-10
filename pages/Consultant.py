import streamlit as st
import sys
import os
import io
from google import genai
from google.genai import types 
from PIL import Image
from gtts import gTTS # Ensure: pip install gTTS

# --- PATH SETUP ---
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

import utils 

# --- PAGE CONFIG ---
st.set_page_config(page_title="T.A.M.A Consultant", page_icon="💬", layout="wide")

# --- GEMINI CLIENT ---
if "GOOGLE_API_KEY" not in os.environ:
    os.environ["GOOGLE_API_KEY"] = st.secrets.get("GOOGLE_API_KEY", "")

client = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])

# --- LOAD DATA ---
data = utils.load_data()
profile = data.get("profile", {})
goals = data.get("goals", [])
main_goal = goals[0] if goals else {"name": "No Goal Set", "target_amount": 0, "saved_amount": 0}

# --- SIDEBAR (PERSONA SETTINGS) ---
with st.sidebar:
    st.header("⚙️ AI Personality")
    persona_mode = st.radio(
        "Choose Consultant Style:",
        ["😈 Strict Guardian", "😇 Supportive Bestie", "🤖 Logical Robot"],
        index=0
    )
    st.divider()
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# --- AI FUNCTION (GEMINI 3) ---
def get_consultation(user_input, image_path, history, persona):
    bal = utils.format_currency(profile.get('balance', 0))
    inc = utils.format_currency(profile.get('monthly_income', 0))
    
    # Context for the AI
    finance_context = f"""
    [USER FINANCIAL DATA]
    - Current Balance: {bal}
    - Monthly Income: {inc}
    - PRIMARY GOAL: {main_goal.get('name')} (Target: {utils.format_currency(main_goal.get('target_amount', 0))})
    """
    
    # Determine Style
    if "Strict" in persona:
        style = "STYLE: STERN, SARCASTIC, TOUGH LOVE. Scold user for bad spending. Remind them they are broke."
    elif "Supportive" in persona:
        style = "STYLE: GENTLE, EMOJI-FILLED 💖, SUPPORTIVE BESTIE. Give wise but kind advice."
    else:
        style = "STYLE: ROBOTIC, CONCISE, DATA-DRIVEN. No emotion."

    system_instruction = f"""
    You are T.A.M.A (Transaction Analysis & Monitoring Agent).
    {style}
    
    CONTEXT: {finance_context}
    
    TASK:
    Analyze user's question/image. Decide if they should buy it based on their financial health.
    Keep the answer short (max 3 sentences) so it's easy to listen to.
    ALWAYS REPLY IN ENGLISH.
    """
    
    try:
        contents = []
        
        # Handle Text Input
        if isinstance(user_input, str):
             contents.append(user_input)
             
        # Handle Audio Input (Bytes)
        elif isinstance(user_input, bytes):
             contents.append("User asks via voice:")
             contents.append(types.Part.from_bytes(data=user_input, mime_type="audio/wav"))

        # Handle Image Input
        if image_path:
             # Convert UploadedFile/CameraInput to Bytes
             img_bytes = image_path.getvalue()
             contents.append("User shows this product image:")
             contents.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))
        
        # Call Gemini API
        response = client.models.generate_content(
            model=utils.MODEL_NAME,
            config=types.GenerateContentConfig(system_instruction=system_instruction),
            contents=contents
        )
        return response.text
    except Exception as e:
        return f"System Error: {str(e)}"

# --- TEXT-TO-SPEECH FUNCTION ---
def stream_audio(text):
    """
    Converts text to speech using gTTS (Online)
    """
    try:
        # Create gTTS object
        tts = gTTS(text=text, lang='en', slow=False)
        # Save to memory buffer
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp
    except Exception as e:
        print(f"TTS Error: {e}")
        return None

# --- MAIN UI ---
st.title("💬 AI Consultant")
st.caption(f"Current Persona: **{persona_mode}**")

# 1. INPUT AREA (Camera & Mic)
col_cam, col_mic = st.columns(2)
with col_cam:
    img_file = st.camera_input("📸 Scan Product")
with col_mic:
    audio_val = st.audio_input("🎙️ Ask via Voice")

# 2. DISPLAY CHAT HISTORY
if "messages" not in st.session_state: st.session_state.messages = []

# Display previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]): 
        st.markdown(msg["content"])
        # If message has audio, show player
        if msg.get("audio_data"):
             st.audio(msg["audio_data"], format="audio/mp3")

# 3. HANDLE USER INPUT
user_query = None
input_type = None

# Chat Input (Text) - Always visible at bottom
text_prompt = st.chat_input("Type your question here...")

# Logic: Prioritize Text > New Audio
if text_prompt:
    user_query = text_prompt
    input_type = "text"
elif audio_val:
    # Check if audio is new
    if "last_audio_id" not in st.session_state: st.session_state.last_audio_id = None
    
    # Use audio value as unique ID (simple check)
    current_audio_id = audio_val.getvalue()[:20] # Check first 20 bytes
    
    if st.session_state.last_audio_id != current_audio_id:
        user_query = audio_val.getvalue()
        input_type = "audio"
        st.session_state.last_audio_id = current_audio_id

# 4. EXECUTE AI RESPONSE
if user_query:
    # Add User Message to UI
    with st.chat_message("user"):
        if input_type == "text":
            st.markdown(user_query)
        else:
            st.markdown("🎙️ *Voice Message Sent*")
    
    # Add User Message to History
    st.session_state.messages.append({
        "role": "user", 
        "content": user_query if input_type == "text" else "🎙️ *Voice Message Sent*"
    })
    
    # Generate AI Response
    with st.chat_message("assistant"):
        with st.spinner(f"T.A.M.A ({persona_mode}) is analyzing..."):
            
            # A. Get Text Answer
            resp_text = get_consultation(user_query, img_file, st.session_state.messages, persona_mode)
            st.markdown(resp_text)
            
            # B. Generate Voice (TTS)
            audio_fp = stream_audio(resp_text)
            if audio_fp:
                st.audio(audio_fp, format="audio/mp3", autoplay=True)
            
            # C. Save to History
            st.session_state.messages.append({
                "role": "assistant", 
                "content": resp_text,
                "audio_data": audio_fp
            })