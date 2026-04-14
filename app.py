from flask import Flask, render_template, request, redirect
import qrcode
import sqlite3
import os
import uuid
from user_agents import parse

app = Flask(__name__)

# Create DB
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS links (
                    id TEXT PRIMARY KEY,
                    url TEXT
                )''')

    c.execute('''CREATE TABLE IF NOT EXISTS scans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    link_id TEXT,
                    device TEXT
                )''')
    
    conn.commit()
    conn.close()

init_db()

# Home Page
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        url = request.form['url']
        unique_id = str(uuid.uuid4())[:6]

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT INTO links VALUES (?, ?)", (unique_id, url))
        conn.commit()
        conn.close()

        qr_data = f"http://127.0.0.1:5000/r/{unique_id}"
        img = qrcode.make(qr_data)

        path = f"static/qr_codes/{unique_id}.png"
        img.save(path)

        return render_template('index.html', qr=path, link=unique_id)

    return render_template('index.html')


# Redirect + Track
@app.route('/r/<link_id>')
def redirect_link(link_id):
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("SELECT url FROM links WHERE id=?", (link_id,))
    result = c.fetchone()

    if result:
        url = result[0]

        user_agent = parse(request.headers.get('User-Agent'))
        device = "Mobile" if user_agent.is_mobile else "Desktop"

        c.execute("INSERT INTO scans (link_id, device) VALUES (?, ?)", 
                  (link_id, device))
        conn.commit()

        conn.close()
        return redirect(url)

    return "Invalid QR Code"


# Stats Page
@app.route('/stats/<link_id>')
def stats(link_id):
    conn = sqlite3.connect('database.db')
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM scans WHERE link_id=?", (link_id,))
    total = c.fetchone()[0]

    c.execute("SELECT device, COUNT(*) FROM scans WHERE link_id=? GROUP BY device", (link_id,))
    devices = c.fetchall()

    conn.close()

    return render_template('stats.html', total=total, devices=devices)


if __name__ == '__main__':
    app.run(debug=True)