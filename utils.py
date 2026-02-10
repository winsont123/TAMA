import json
import os
import datetime


DB_FILE = "data.json"

MODEL_NAME = "gemini-3-flash-preview" 

def load_data():
    """
    Load database JSON. Jika file tidak ada atau rusak, kembalikan struktur default.
    """
    default_data = {
        "profile": {
            "balance": 0, 
            "monthly_income": 0, 
            "fixed_expenses": 0
        },
        "history": [],
        "goals": [],
        "budget_plan": {}
    }

    if not os.path.exists(DB_FILE):
        return default_data
    
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        return default_data # Reset jika file rusak

def save_data(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)

def format_currency(amount):
    try:
        return f"IDR {amount:,.0f}"
    except:
        return "IDR 0"

def calculate_today_spending(history):
    """
    Hitung pengeluaran HARI INI berdasarkan tanggal & kata kunci kategori.
    """
    today = datetime.date.today().isoformat()
    food_spent = 0
    transport_spent = 0
    
    for tx in history:
        # 1. Cek Tanggal (Harus Hari Ini) & Status Expense
        if tx.get('date') == today and tx.get('status') == 'EXPENSE':
            
            # 2. Gabung Category & Item biar pencarian lebih luas
            cat = str(tx.get('category', '')).lower()
            item = str(tx.get('item', '')).lower()
            combined = cat + " " + item 
            
            # LOGIC PINTAR: Cari kata kunci FOOD
            food_keywords = ['food', 'makan', 'drink', 'minum', 'coffee', 'kopi', 'lunch', 'dinner', 'snack', 'roti', 'restaurant', 'cafe', 'needs', 'groceries']
            if any(word in combined for word in food_keywords):
                food_spent += tx.get('amount', 0)
                
            # LOGIC PINTAR: Cari kata kunci TRANSPORT
            transport_keywords = ['transport', 'ojek', 'grab', 'gojek', 'uber', 'bensin', 'gasoline', 'fuel', 'parking', 'parkir', 'tol', 'train', 'bus']
            if any(word in combined for word in transport_keywords):
                transport_spent += tx.get('amount', 0)
                
    return food_spent, transport_spent

def calculate_projection(data):
    """
    Menghitung sisa bulan untuk mencapai goal utama.
    """
    profile = data.get("profile", {})
    goals = data.get("goals", [])
    
    if goals:
        goal = goals[0]
        target = goal.get("target_amount", 1)
        collected = goal.get("saved_amount", 0)
    else:
        # Default dummy goal
        target = 1
        collected = 0
    
    inc = profile.get("monthly_income", 0)
    exp = profile.get("fixed_expenses", 0)
    
    power = inc - exp
    remaining = target - collected
    
    # Hindari pembagian dengan nol atau minus
    if power <= 0: 
        months = 99.9 
    else: 
        months = remaining / power
        
    return power, months