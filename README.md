# 🛡️ T.A.M.A (Transaction Analysis & Monitoring Agent)

> **"Your AI Financial Bodyguard: An autonomous agent that stops impulsive buying via voice & vision, and actively plans your wealth — powered by Gemini 3 Multimodal Reasoning."**

🏆 **Built for Google Gemini 3 Global Hackathon 2026**

---

## 📖 Overview
**T.A.M.A** is not just an expense tracker. It is an **Active AI Agent** that intervenes in your financial decisions before you make them. 

Leveraging the bleeding-edge **Gemini 3.0 Flash Preview**, T.A.M.A acts as a "Strict Guardian" or "Supportive Bestie", analyzing your real-time financial health through Voice, Vision, and Reasoning to prevent impulsive spending and secure your long-term goals.

## ✨ Key Features

### 1. 🎙️ Multimodal Logger (Voice-to-JSON)
* **Speak Naturally:** "I bought Nasi Goreng for 25k." (Indonesian/English supported).
* **Zero-Friction:** Gemini 3 listens, translates, extracts price & category, and updates your database instantly.

### 2. 😈 The Consultant (Vision & Reasoning)
* **Snap & Ask:** Take a photo of a product you want to buy.
* **Real-time Roast:** The AI analyzes the item's necessity against your **current bank balance** and **goal deadlines**.
* **Persona Mode:** Choose between *Strict Guardian* (Roasts you) or *Supportive Bestie* (Encourages you).

### 3. 📅 Strategic Planner (Agentic Action)
* **Impossible Goal Detection:** Uses mathematical logic to detect unrealistic goals (e.g., buying a Ferrari in 1 month).
* **Payday Simulator:** An autonomous agent that automatically allocates salary to high-priority goals *before* you can spend it.

---

## 🛠️ Tech Stack
* **AI Engine:** Google Gemini 3 API (`gemini-3.0-flash-preview`)
* **Framework:** Streamlit (Python)
* **Voice:** gTTS (Google Text-to-Speech)
* **Data Processing:** Pandas & JSON
* **Vision:** Pillow (PIL)

---

## 🚀 How to Run Locally

1.  **Clone this repository**
    ```bash
    git clone [https://github.com/YOUR_USERNAME/TAMA-Agent.git](https://github.com/YOUR_USERNAME/TAMA-Agent.git)
    cd TAMA-Agent
    ```

2.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Set up API Key**
    * Open `utils.py` or `Home.py`.
    * Replace `MY_API_KEY` with your valid **Google AI Studio API Key**.
    * *Note: Ensure your API Key has access to `gemini-3.0-flash-preview`.*

4.  **Run the App**
    ```bash
    streamlit run Home.py
    ```

---

## 📸 Demo Scenarios
1.  **Consultant Page:** Select "Strict Mode", upload a photo of a gadget, and ask via voice "Can I buy this?".
2.  **Home Page:** Record voice "Beli Kopi 50 ribu" to see auto-logging.
3.  **Planner Page:** Click "Payday Simulator" to see the agent auto-allocate funds.

---
*Made with ❤️ by [Nama Kamu/Tim Kamu]*