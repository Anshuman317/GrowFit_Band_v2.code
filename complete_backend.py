from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from datetime import datetime, timedelta
import sqlite3
import hashlib
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'

# Database setup
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  password TEXT NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  age INTEGER,
                  weight REAL,
                  height REAL,
                  goal TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Food logs table
    c.execute('''CREATE TABLE IF NOT EXISTS food_logs
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  food_name TEXT NOT NULL,
                  calories INTEGER NOT NULL,
                  protein REAL,
                  carbs REAL,
                  fats REAL,
                  servings REAL DEFAULT 1,
                  logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    # Activities table
    c.execute('''CREATE TABLE IF NOT EXISTS activities
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  activity_type TEXT NOT NULL,
                  duration INTEGER,
                  calories_burned INTEGER,
                  logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    # Achievements table
    c.execute('''CREATE TABLE IF NOT EXISTS achievements
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  achievement_name TEXT NOT NULL,
                  earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id))''')
    
    conn.commit()
    conn.close()

# Comprehensive Asian/Indian cuisine database
ASIAN_FOODS = {
    # Rice & Rice Dishes
    'white rice': {'calories': 130, 'protein': 2.7, 'carbs': 28, 'fats': 0.3},
    'brown rice': {'calories': 112, 'protein': 2.6, 'carbs': 24, 'fats': 0.9},
    'jeera rice': {'calories': 150, 'protein': 3, 'carbs': 30, 'fats': 2},
    'fried rice': {'calories': 228, 'protein': 5, 'carbs': 40, 'fats': 5.5},
    'lemon rice': {'calories': 165, 'protein': 3, 'carbs': 32, 'fats': 3},
    'curd rice': {'calories': 140, 'protein': 4, 'carbs': 25, 'fats': 2.5},
    'biryani': {'calories': 290, 'protein': 8, 'carbs': 45, 'fats': 8},
    'pulao': {'calories': 210, 'protein': 5, 'carbs': 38, 'fats': 4},
    'khichdi': {'calories': 120, 'protein': 4, 'carbs': 22, 'fats': 1.5},
    
    # Breads
    'roti': {'calories': 71, 'protein': 3, 'carbs': 15, 'fats': 0.4},
    'chapati': {'calories': 71, 'protein': 3, 'carbs': 15, 'fats': 0.4},
    'phulka': {'calories': 70, 'protein': 3, 'carbs': 15, 'fats': 0.3},
    'paratha': {'calories': 126, 'protein': 3, 'carbs': 18, 'fats': 5},
    'aloo paratha': {'calories': 180, 'protein': 4, 'carbs': 25, 'fats': 7},
    'paneer paratha': {'calories': 210, 'protein': 8, 'carbs': 22, 'fats': 10},
    'naan': {'calories': 262, 'protein': 9, 'carbs': 45, 'fats': 5},
    'garlic naan': {'calories': 280, 'protein': 9, 'carbs': 47, 'fats': 6},
    'butter naan': {'calories': 310, 'protein': 9, 'carbs': 48, 'fats': 9},
    'kulcha': {'calories': 200, 'protein': 6, 'carbs': 35, 'fats': 4},
    'puri': {'calories': 125, 'protein': 2, 'carbs': 16, 'fats': 6},
    'bhatura': {'calories': 385, 'protein': 7, 'carbs': 52, 'fats': 16},
    
    # Dals & Lentils
    'dal': {'calories': 116, 'protein': 9, 'carbs': 20, 'fats': 0.4},
    'dal tadka': {'calories': 130, 'protein': 9, 'carbs': 20, 'fats': 2.5},
    'dal fry': {'calories': 135, 'protein': 9, 'carbs': 20, 'fats': 3},
    'dal makhani': {'calories': 175, 'protein': 8, 'carbs': 18, 'fats': 8},
    'moong dal': {'calories': 105, 'protein': 7, 'carbs': 19, 'fats': 0.4},
    'masoor dal': {'calories': 116, 'protein': 9, 'carbs': 20, 'fats': 0.4},
    'chana dal': {'calories': 120, 'protein': 8, 'carbs': 21, 'fats': 0.6},
    'rajma': {'calories': 140, 'protein': 8, 'carbs': 25, 'fats': 0.5},
    'chole': {'calories': 160, 'protein': 8, 'carbs': 27, 'fats': 2.5},
    'sambar': {'calories': 95, 'protein': 4, 'carbs': 16, 'fats': 2},
    
    # Curries & Gravies
    'chicken curry': {'calories': 220, 'protein': 25, 'carbs': 8, 'fats': 11},
    'butter chicken': {'calories': 280, 'protein': 20, 'carbs': 10, 'fats': 18},
    'chicken tikka masala': {'calories': 250, 'protein': 22, 'carbs': 12, 'fats': 14},
    'chicken korma': {'calories': 290, 'protein': 20, 'carbs': 13, 'fats': 18},
    'mutton curry': {'calories': 250, 'protein': 22, 'carbs': 6, 'fats': 16},
    'fish curry': {'calories': 180, 'protein': 22, 'carbs': 6, 'fats': 8},
    'prawn curry': {'calories': 165, 'protein': 20, 'carbs': 8, 'fats': 6},
    'egg curry': {'calories': 190, 'protein': 13, 'carbs': 8, 'fats': 12},
    'paneer butter masala': {'calories': 265, 'protein': 12, 'carbs': 10, 'fats': 20},
    'palak paneer': {'calories': 230, 'protein': 14, 'carbs': 8, 'fats': 16},
    'kadai paneer': {'calories': 240, 'protein': 13, 'carbs': 9, 'fats': 17},
    'shahi paneer': {'calories': 275, 'protein': 12, 'carbs': 11, 'fats': 20},
    
    # South Indian
    'dosa': {'calories': 168, 'protein': 4, 'carbs': 30, 'fats': 3.7},
    'masala dosa': {'calories': 230, 'protein': 6, 'carbs': 40, 'fats': 5},
    'idli': {'calories': 39, 'protein': 2, 'carbs': 8, 'fats': 0.1},
    'vada': {'calories': 145, 'protein': 4, 'carbs': 16, 'fats': 7},
    'medu vada': {'calories': 145, 'protein': 4, 'carbs': 16, 'fats': 7},
    'uttapam': {'calories': 190, 'protein': 5, 'carbs': 32, 'fats': 4},
    'upma': {'calories': 150, 'protein': 4, 'carbs': 27, 'fats': 3},
    'pongal': {'calories': 175, 'protein': 5, 'carbs': 30, 'fats': 4},
    'appam': {'calories': 120, 'protein': 2, 'carbs': 25, 'fats': 1},
    'puttu': {'calories': 130, 'protein': 3, 'carbs': 28, 'fats': 0.5},
    
    # Snacks & Street Food
    'samosa': {'calories': 252, 'protein': 3.5, 'carbs': 23, 'fats': 17},
    'kachori': {'calories': 235, 'protein': 4, 'carbs': 25, 'fats': 13},
    'pakora': {'calories': 180, 'protein': 4, 'carbs': 18, 'fats': 10},
    'bhaji': {'calories': 165, 'protein': 3, 'carbs': 20, 'fats': 8},
    'spring roll': {'calories': 140, 'protein': 4, 'carbs': 18, 'fats': 6},
    'momos': {'calories': 180, 'protein': 7, 'carbs': 25, 'fats': 5},
    'pav bhaji': {'calories': 250, 'protein': 6, 'carbs': 38, 'fats': 8},
    'vada pav': {'calories': 290, 'protein': 7, 'carbs': 42, 'fats': 10},
    'chaat': {'calories': 200, 'protein': 5, 'carbs': 30, 'fats': 7},
    'pani puri': {'calories': 25, 'protein': 1, 'carbs': 5, 'fats': 0.3},
    
    # Noodles & Chinese
    'noodles': {'calories': 138, 'protein': 4.5, 'carbs': 25, 'fats': 2},
    'hakka noodles': {'calories': 220, 'protein': 6, 'carbs': 38, 'fats': 5},
    'chow mein': {'calories': 240, 'protein': 7, 'carbs': 40, 'fats': 6},
    'manchurian': {'calories': 210, 'protein': 8, 'carbs': 28, 'fats': 7},
    'fried wontons': {'calories': 190, 'protein': 6, 'carbs': 20, 'fats': 9},
    
    # Vegetables
    'aloo gobi': {'calories': 110, 'protein': 3, 'carbs': 18, 'fats': 3.5},
    'bhindi masala': {'calories': 95, 'protein': 2, 'carbs': 12, 'fats': 4.5},
    'baingan bharta': {'calories': 125, 'protein': 2, 'carbs': 14, 'fats': 7},
    'mix veg': {'calories': 90, 'protein': 3, 'carbs': 14, 'fats': 2.5},
    'matar paneer': {'calories': 220, 'protein': 11, 'carbs': 15, 'fats': 13},
    'aloo matar': {'calories': 135, 'protein': 4, 'carbs': 22, 'fats': 3.5},
    
    # Breakfast Items
    'poha': {'calories': 180, 'protein': 3, 'carbs': 35, 'fats': 3},
    'paratha stuffed': {'calories': 180, 'protein': 4, 'carbs': 25, 'fats': 7},
    'poori sabzi': {'calories': 280, 'protein': 6, 'carbs': 40, 'fats': 10},
    'omelette': {'calories': 154, 'protein': 13, 'carbs': 1, 'fats': 11},
    'boiled egg': {'calories': 78, 'protein': 6, 'carbs': 0.6, 'fats': 5.3},
    'bread toast': {'calories': 80, 'protein': 3, 'carbs': 15, 'fats': 1},
    'sandwich': {'calories': 250, 'protein': 10, 'carbs': 35, 'fats': 8},
    
    # Sweets & Desserts
    'gulab jamun': {'calories': 175, 'protein': 3, 'carbs': 28, 'fats': 6},
    'rasgulla': {'calories': 105, 'protein': 3, 'carbs': 20, 'fats': 1.5},
    'jalebi': {'calories': 150, 'protein': 1, 'carbs': 30, 'fats': 3.5},
    'ladoo': {'calories': 130, 'protein': 2, 'carbs': 22, 'fats': 4},
    'barfi': {'calories': 140, 'protein': 3, 'carbs': 20, 'fats': 5},
    'kheer': {'calories': 120, 'protein': 3, 'carbs': 20, 'fats': 3.5},
    'halwa': {'calories': 185, 'protein': 2, 'carbs': 28, 'fats': 7},
    
    # Drinks & Beverages
    'lassi': {'calories': 115, 'protein': 4, 'carbs': 18, 'fats': 3},
    'buttermilk': {'calories': 40, 'protein': 2, 'carbs': 5, 'fats': 1},
    'chai': {'calories': 60, 'protein': 2, 'carbs': 10, 'fats': 1.5},
    'coffee': {'calories': 55, 'protein': 2, 'carbs': 9, 'fats': 1.5},
    
    # Others
    'papad': {'calories': 45, 'protein': 2, 'carbs': 8, 'fats': 0.5},
    'pickle': {'calories': 25, 'protein': 0.5, 'carbs': 3, 'fats': 1.5},
    'raita': {'calories': 60, 'protein': 3, 'carbs': 7, 'fats': 2.5},
    'salad': {'calories': 50, 'protein': 2, 'carbs': 10, 'fats': 0.5},
    'soup': {'calories': 80, 'protein': 3, 'carbs': 12, 'fats': 2},
    'pasta': {'calories': 220, 'protein': 8, 'carbs': 43, 'fats': 1.3},
    'pizza slice': {'calories': 285, 'protein': 12, 'carbs': 36, 'fats': 10},
    'burger': {'calories': 295, 'protein': 15, 'carbs': 30, 'fats': 12},
}

# Common activities database
ACTIVITIES = {
    'Walking': {'calories_per_min': 3.5},
    'Running': {'calories_per_min': 10},
    'Cycling': {'calories_per_min': 7},
    'Swimming': {'calories_per_min': 8},
    'Yoga': {'calories_per_min': 3},
    'Weight Training': {'calories_per_min': 6},
    'Dancing': {'calories_per_min': 5},
    'Football': {'calories_per_min': 9},
    'Cricket': {'calories_per_min': 5},
    'Badminton': {'calories_per_min': 7},
    'Tennis': {'calories_per_min': 8},
    'Basketball': {'calories_per_min': 8},
    'Hiking': {'calories_per_min': 6},
    'Jumping Rope': {'calories_per_min': 12},
    'Aerobics': {'calories_per_min': 7},
}

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def check_and_award_achievements(user_id):
    """Check user progress and award achievements"""
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # Get existing achievements
    c.execute('SELECT achievement_name FROM achievements WHERE user_id = ?', (user_id,))
    existing = set(row[0] for row in c.fetchall())
    
    new_achievements = []
    
    # Check food logging achievements
    c.execute('SELECT COUNT(*) FROM food_logs WHERE user_id = ?', (user_id,))
    food_count = c.fetchone()[0]
    
    if food_count >= 1 and 'First Food Logged! 🎉' not in existing:
        new_achievements.append('First Food Logged! 🎉')
    if food_count >= 10 and '10 Foods Logged 📝' not in existing:
        new_achievements.append('10 Foods Logged 📝')
    if food_count >= 50 and '50 Foods Logged 🌟' not in existing:
        new_achievements.append('50 Foods Logged 🌟')
    
    # Check activity achievements
    c.execute('SELECT SUM(calories_burned) FROM activities WHERE user_id = ?', (user_id,))
    total_burned = c.fetchone()[0] or 0
    
    if total_burned >= 100 and 'First 100 Calories Burned 🔥' not in existing:
        new_achievements.append('First 100 Calories Burned 🔥')
    if total_burned >= 1000 and '1000 Calories Burned 💪' not in existing:
        new_achievements.append('1000 Calories Burned 💪')
    
    # Check streak achievements
    c.execute('''SELECT COUNT(DISTINCT DATE(logged_at)) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) >= DATE('now', '-7 days')''', (user_id,))
    week_days = c.fetchone()[0]
    
    if week_days >= 3 and '3 Day Streak 🎯' not in existing:
        new_achievements.append('3 Day Streak 🎯')
    if week_days >= 7 and '7 Day Streak ⭐' not in existing:
        new_achievements.append('7 Day Streak ⭐')
    
    # Add new achievements
    for achievement in new_achievements:
        c.execute('INSERT INTO achievements (user_id, achievement_name) VALUES (?, ?)',
                 (user_id, achievement))
    
    conn.commit()
    conn.close()
    
    return new_achievements

def calculate_growfit_score(user_id):
    """Calculate GrowFit Score out of 100"""
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute('SELECT age, weight, height, goal FROM users WHERE id = ?', (user_id,))
    user_data = c.fetchone()
    
    if not user_data:
        conn.close()
        return 0
    
    age, weight, height, goal = user_data
    score = 0
    today = datetime.now().date()
    
    # Calorie Balance (30 points)
    c.execute('''SELECT SUM(calories) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (user_id, today))
    today_calories = c.fetchone()[0] or 0
    
    if height and weight and age:
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
        if goal == 'lose':
            target_calories = bmr * 1.2 - 500
        elif goal == 'gain':
            target_calories = bmr * 1.2 + 500
        else:
            target_calories = bmr * 1.2
        
        if target_calories > 0:
            calorie_ratio = today_calories / target_calories
            if 0.9 <= calorie_ratio <= 1.1:
                score += 30
            elif 0.8 <= calorie_ratio <= 1.2:
                score += 20
            elif 0.7 <= calorie_ratio <= 1.3:
                score += 10
    
    # Nutrition Balance (25 points)
    c.execute('''SELECT SUM(protein), SUM(carbs), SUM(fats) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (user_id, today))
    nutrition = c.fetchone()
    protein, carbs, fats = nutrition[0] or 0, nutrition[1] or 0, nutrition[2] or 0
    
    total_macros = protein + carbs + fats
    if total_macros > 0:
        protein_pct = (protein / total_macros) * 100
        carbs_pct = (carbs / total_macros) * 100
        fats_pct = (fats / total_macros) * 100
        
        if 20 <= protein_pct <= 35:
            score += 10
        if 45 <= carbs_pct <= 65:
            score += 10
        if 20 <= fats_pct <= 35:
            score += 5
    
    # Consistency (20 points)
    week_ago = today - timedelta(days=7)
    c.execute('''SELECT COUNT(DISTINCT DATE(logged_at)) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) >= ?''', (user_id, week_ago))
    days_logged = c.fetchone()[0] or 0
    score += min(20, days_logged * 3)
    
    # Activity (15 points)
    c.execute('''SELECT SUM(calories_burned) FROM activities 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (user_id, today))
    calories_burned = c.fetchone()[0] or 0
    
    if calories_burned >= 500:
        score += 15
    elif calories_burned >= 300:
        score += 10
    elif calories_burned >= 150:
        score += 5
    
    # Achievements (10 points)
    c.execute('SELECT COUNT(*) FROM achievements WHERE user_id = ?', (user_id,))
    achievement_count = c.fetchone()[0] or 0
    score += min(10, achievement_count * 2)
    
    conn.close()
    return min(100, score)

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = hash_password(request.form['password'])
        email = request.form['email']
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        
        try:
            c.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                     (username, password, email))
            conn.commit()
            conn.close()
            return redirect(url_for('index'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Username or email already exists!"
    
    return render_template('signup.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = hash_password(request.form['password'])
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('SELECT id FROM users WHERE username = ? AND password = ?', (username, password))
    user = c.fetchone()
    conn.close()
    
    if user:
        session['user_id'] = user[0]
        return redirect(url_for('dashboard'))
    
    return "Invalid credentials!"

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    user_id = session['user_id']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    # Get user info
    c.execute('SELECT username, email FROM users WHERE id = ?', (user_id,))
    user_info = c.fetchone()
    
    if not user_info:
        session.pop('user_id', None)
        return redirect(url_for('index'))
    
    today = datetime.now().date()
    
    # Get today's nutrition
    c.execute('''SELECT SUM(calories), SUM(protein), SUM(carbs), SUM(fats) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', (user_id, today))
    nutrition_data = c.fetchone()
    today_calories = nutrition_data[0] or 0
    today_protein = nutrition_data[1] or 0
    today_carbs = nutrition_data[2] or 0
    today_fats = nutrition_data[3] or 0
    
    # Get recent food logs
    c.execute('''SELECT food_name, calories, protein, carbs, fats, logged_at FROM food_logs 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 5''', (user_id,))
    recent_foods = c.fetchall()
    
    # Get recent activities
    c.execute('''SELECT activity_type, duration, calories_burned, logged_at FROM activities 
                 WHERE user_id = ? ORDER BY logged_at DESC LIMIT 5''', (user_id,))
    recent_activities = c.fetchall()
    
    # Get achievements
    c.execute('''SELECT achievement_name, earned_at FROM achievements 
                 WHERE user_id = ? ORDER BY earned_at DESC''', (user_id,))
    achievements = c.fetchall()
    
    # Calculate GrowFit Score
    growfit_score = calculate_growfit_score(user_id)
    
    # Get food and activity names
    food_names = sorted(ASIAN_FOODS.keys())
    activity_names = sorted(ACTIVITIES.keys())
    
    conn.close()
    
    return render_template('dashboard.html', 
                         username=user_info[0],
                         today_calories=today_calories,
                         today_protein=today_protein,
                         today_carbs=today_carbs,
                         today_fats=today_fats,
                         recent_foods=recent_foods,
                         recent_activities=recent_activities,
                         achievements=achievements,
                         growfit_score=growfit_score,
                         food_names=food_names,
                         activity_names=activity_names)

@app.route('/log_food', methods=['POST'])
def log_food():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    food_name = request.form['food_name'].lower()
    servings = float(request.form.get('servings', 1))
    
    if food_name in ASIAN_FOODS:
        food_data = ASIAN_FOODS[food_name]
        
        calories = int(food_data['calories'] * servings)
        protein = food_data['protein'] * servings
        carbs = food_data['carbs'] * servings
        fats = food_data['fats'] * servings
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute('''INSERT INTO food_logs (user_id, food_name, calories, protein, carbs, fats, servings)
                     VALUES (?, ?, ?, ?, ?, ?, ?)''',
                 (session['user_id'], food_name, calories, protein, carbs, fats, servings))
        conn.commit()
        conn.close()
        
        # Check for new achievements
        check_and_award_achievements(session['user_id'])
    
    return redirect(url_for('dashboard'))

@app.route('/log_activity', methods=['POST'])
def log_activity():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    activity_type = request.form['activity_type']
    duration = int(request.form['duration'])
    
    # Calculate calories if activity is in database
    if activity_type in ACTIVITIES:
        calories_burned = int(ACTIVITIES[activity_type]['calories_per_min'] * duration)
    else:
        calories_burned = int(request.form.get('calories_burned', duration * 5))
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''INSERT INTO activities (user_id, activity_type, duration, calories_burned)
                 VALUES (?, ?, ?, ?)''',
             (session['user_id'], activity_type, duration, calories_burned))
    conn.commit()
    conn.close()
    
    # Check for new achievements
    check_and_award_achievements(session['user_id'])
    
    return redirect(url_for('dashboard'))

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return redirect(url_for('index'))
    
    age = int(request.form['age'])
    weight = float(request.form['weight'])
    height = float(request.form['height'])
    goal = request.form['goal']
    
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''UPDATE users SET age = ?, weight = ?, height = ?, goal = ?
                 WHERE id = ?''', (age, weight, height, goal, session['user_id']))
    conn.commit()
    conn.close()
    
    return redirect(url_for('dashboard'))

@app.route('/api/stats')
def api_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Not logged in'}), 401
    
    user_id = session['user_id']
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    week_ago = datetime.now().date() - timedelta(days=7)
    c.execute('''SELECT DATE(logged_at), SUM(calories) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) >= ?
                 GROUP BY DATE(logged_at)''', (user_id, week_ago))
    weekly_data = c.fetchall()
    
    c.execute('''SELECT SUM(protein), SUM(carbs), SUM(fats) FROM food_logs 
                 WHERE user_id = ? AND DATE(logged_at) = ?''', 
             (user_id, datetime.now().date()))
    nutrition = c.fetchone()
    
    growfit_score = calculate_growfit_score(user_id)
    
    conn.close()
    
    return jsonify({
        'weekly_calories': weekly_data,
        'nutrition': {
            'protein': nutrition[0] or 0,
            'carbs': nutrition[1] or 0,
            'fats': nutrition[2] or 0
        },
        'growfit_score': growfit_score
    })

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', debug=True)
