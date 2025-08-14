from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import sqlite3
import os
from datetime import datetime
import matplotlib.pyplot as plt
import numpy as np
from sklearn.linear_model import LinearRegression

app = Flask(__name__)
app.secret_key = 'your_secret_key'  # Needed for session management

DB_NAME = 'finance.db'

# Initialize DB
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    category TEXT,
                    amount REAL,
                    description TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS income (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount REAL
                )''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT * FROM expenses ORDER BY date DESC")
    expenses = [dict(id=row[0], date=row[1], category=row[2], amount=row[3], description=row[4]) for row in c.fetchall()]
    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0
    conn.close()
    return render_template('index.html', expenses=expenses, total_expense=total_expense)

@app.route('/add_expense', methods=['POST'])
def add_expense():
    date = request.form['date']
    category = request.form['category']
    amount = float(request.form['amount'])
    description = request.form['description']

    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("INSERT INTO expenses (date, category, amount, description) VALUES (?, ?, ?, ?)",
              (date, category, amount, description))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/set_income', methods=['POST'])
def set_income():
    income = float(request.form['income'])
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM income")
    c.execute("INSERT INTO income (amount) VALUES (?)", (income,))
    conn.commit()
    conn.close()
    return redirect(url_for('index'))

@app.route('/predict_expenses', methods=['GET'])
def predict_expenses():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT date, amount FROM expenses")
    data = c.fetchall()
    conn.close()

    monthly_totals = {}
    for date_str, amount in data:
        month = date_str[:7]
        monthly_totals[month] = monthly_totals.get(month, 0) + amount

    months = sorted(monthly_totals)
    if len(months) < 2:
        return "Not enough data to predict future expenses."

    X = np.array(range(len(months))).reshape(-1, 1)
    y = np.array([monthly_totals[month] for month in months])

    model = LinearRegression()
    model.fit(X, y)
    next_month = np.array([[len(months)]])
    predicted_amount = model.predict(next_month)[0]

    # Plotting
    plt.figure(figsize=(8, 4))
    plt.plot(months, y, marker='o', label='Actual')
    plt.plot(months + ['Next'], list(y) + [predicted_amount], linestyle='--', color='orange', marker='x', label='Predicted')
    plt.xticks(rotation=45)
    plt.xlabel('Month')
    plt.ylabel('Total Expense (₹)')
    plt.title('Monthly Expense Prediction')
    plt.legend()
    plt.tight_layout()

    plot_path = 'static/prediction_plot.png'
    plt.savefig(plot_path)
    plt.close()

    return render_template('prediction.html', predicted_amount=round(predicted_amount, 2), plot_path=plot_path)

@app.route('/financial_health', methods=['GET'])
def financial_health():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT amount FROM income")
    income = c.fetchone()
    c.execute("SELECT SUM(amount) FROM expenses")
    total_expenses = c.fetchone()[0] or 0
    conn.close()

    income = income[0] if income else 0

    if income == 0:
        score = "N/A (Please set your income)"
    else:
        percent_spent = (total_expenses / income) * 100
        if percent_spent < 50:
            score = "Excellent 🔥"
        elif percent_spent < 75:
            score = "Good 🙂"
        elif percent_spent < 90:
            score = "Average 😐"
        else:
            score = "Poor ⚠️"

    return jsonify({
        "income": income,
        "total_expenses": total_expenses,
        "financial_health": score
    })

@app.route('/voice_input', methods=['POST'])
def voice_input():
    data = request.json
    session[data['field']] = data['value']
    return jsonify({"message": "Voice data saved"})

@app.route('/logout', methods=['POST'])
def logout():
    conn = sqlite3.connect('finance.db')
    c = conn.cursor()
    c.execute('DELETE FROM expenses')
    c.execute('UPDATE income SET amount = 0 WHERE id = 1')
    conn.commit()
    conn.close()
    return redirect('/')


if __name__ == '__main__':
    app.run(debug=True)
