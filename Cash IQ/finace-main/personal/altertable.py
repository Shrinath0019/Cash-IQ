import sqlite3

# Connect to your existing database
conn = sqlite3.connect('expenses.db')
cur = conn.cursor()

# Try adding the 'description' column
try:
    cur.execute("ALTER TABLE expenses ADD COLUMN description TEXT")
    print("✅ 'description' column added successfully!")
except sqlite3.OperationalError as e:
    print("⚠️ Could not add column:", e)

conn.commit()
conn.close()
