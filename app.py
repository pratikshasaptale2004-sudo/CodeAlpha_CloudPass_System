from flask import Flask, render_template, request, redirect
import sqlite3
import random
import qrcode
import os
from flask import send_file
from reportlab.pdfgen import canvas

app = Flask(__name__)


# ==========================
# DATABASE CREATE
# ==========================
def create_db():

    conn = sqlite3.connect('cloudpass.db')
    cur = conn.cursor()

    # Users Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            password TEXT,
            role TEXT DEFAULT 'user'
        )
    ''')

    # Bus Pass Table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS bus_pass(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            source_city TEXT,
            destination_city TEXT,
            pass_type TEXT,
            amount INTEGER,
            pass_id TEXT,
            qr_path TEXT,
            status TEXT DEFAULT 'Pending'
        )
    ''')

    conn.commit()
    conn.close()


# ==========================
# HOME
# ==========================
@app.route('/')
def home():
    return render_template('index.html')


# ==========================
# REGISTER
# ==========================
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        password = request.form['password']

        conn = sqlite3.connect('cloudpass.db')
        cur = conn.cursor()

        cur.execute(
            "INSERT INTO users(name,email,phone,password) VALUES(?,?,?,?)",
            (name, email, phone, password)
        )

        conn.commit()
        conn.close()

        return "Registration Successful"

    return render_template('register.html')


# ==========================
# LOGIN
# ==========================
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('cloudpass.db')
        cur = conn.cursor()

        cur.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )
        
        user = cur.fetchone()

        conn.close()

        if user:
            return redirect('/dashboard')

        return "Invalid Credentials"

    return render_template('login.html')


@app.route('/dashboard')
def dashboard():

    conn = sqlite3.connect('cloudpass.db')
    cur = conn.cursor()

    # Total Passes
    cur.execute("SELECT COUNT(*) FROM bus_pass")
    total = cur.fetchone()[0]

    # Pending Passes
    cur.execute(
        "SELECT COUNT(*) FROM bus_pass WHERE status='Pending'"
    )
    pending = cur.fetchone()[0]

    # Approved Passes
    cur.execute(
        "SELECT COUNT(*) FROM bus_pass WHERE status='Approved'"
    )
    approved = cur.fetchone()[0]

    # Recent Passes
    cur.execute(
        """
        SELECT pass_id,
               source_city,
               destination_city,
               pass_type,
               status
        FROM bus_pass
        ORDER BY id DESC
        LIMIT 5
        """
    )

    recent = cur.fetchall()

    conn.close()

    return render_template(
        'user_dashboard.html',
        total=total,
        pending=pending,
        approved=approved,
        recent=recent
    )
# ==========================
# APPLY BUS PASS
# ==========================
@app.route('/apply', methods=['GET', 'POST'])
def apply():

    if request.method == 'POST':

        source = request.form['source']
        destination = request.form['destination']
        pass_type = request.form['pass_type']

        # Generate Pass ID
        pass_id = "CP" + str(random.randint(10000, 99999))

        # Create QR folder if not exists
        os.makedirs("static/qr", exist_ok=True)

        # Generate QR Code
        qr = qrcode.make(pass_id)

        qr_path = f"static/qr/{pass_id}.png"

        qr.save(qr_path)

        # Amount Calculation
        if pass_type == "Monthly":
            amount = 500

        elif pass_type == "Quarterly":
            amount = 1200

        else:
            amount = 4000

        # Save to database
        conn = sqlite3.connect('cloudpass.db')
        cur = conn.cursor()

        cur.execute(
            '''
            INSERT INTO bus_pass
            (
                user_id,
                source_city,
                destination_city,
                pass_type,
                amount,
                pass_id,
                qr_path
            )
            VALUES(?,?,?,?,?,?,?)
            ''',
            (
                1,
                source,
                destination,
                pass_type,
                amount,
                pass_id,
                qr_path
            )
        )

        conn.commit()
        conn.close()

        return render_template(
            'pass_card.html',
            pass_id=pass_id,
            source=source,
            destination=destination,
            pass_type=pass_type,
            amount=amount,
            qr_path=qr_path
        )

    return render_template('apply_pass.html')
# ==========================
# MY PASSES
# ==========================
@app.route('/mypasses')
def mypasses():

    conn = sqlite3.connect('cloudpass.db')
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT pass_id,
               source_city,
               destination_city,
               pass_type,
               amount,
               status
        FROM bus_pass
        '''
    )

    passes = cur.fetchall()

    conn.close()

    return render_template(
        'my_passes.html',
        passes=passes
    )
# ==========================
# ADMIN DASHBOARD
# ==========================
@app.route('/admin')
def admin():

    conn = sqlite3.connect('cloudpass.db')
    cur = conn.cursor()

    # Total Users
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]

    # Total Passes
    cur.execute("SELECT COUNT(*) FROM bus_pass")
    total_passes = cur.fetchone()[0]

    # Pending
    cur.execute(
        "SELECT COUNT(*) FROM bus_pass WHERE status='Pending'"
    )
    pending = cur.fetchone()[0]

    # Approved
    cur.execute(
        "SELECT COUNT(*) FROM bus_pass WHERE status='Approved'"
    )
    approved = cur.fetchone()[0]

    # All Passes
    cur.execute("""
        SELECT
            id,
            pass_id,
            source_city,
            destination_city,
            pass_type,
            status
        FROM bus_pass
    """)

    passes = cur.fetchall()

    conn.close()

    return render_template(
        'admin_dashboard.html',
        total_users=total_users,
        total_passes=total_passes,
        pending=pending,
        approved=approved,
        passes=passes
    )
# ==========================
# DOWNLOAD PDF PASS
# ==========================
@app.route('/download/<pass_id>')
def download(pass_id):

    filename = f"{pass_id}.pdf"

    c = canvas.Canvas(filename)

    c.setFont("Helvetica-Bold", 20)
    c.drawString(150, 800, "CloudPass Digital Bus Pass")

    c.setFont("Helvetica", 14)
    c.drawString(50, 740, f"Pass ID: {pass_id}")
    c.drawString(50, 710, "Status: Approved")
    c.drawString(50, 680, "Cloud Verified: YES")

    c.line(40, 660, 550, 660)

    c.drawString(50, 620, "Thank you for using CloudPass System")

    c.save()

    return send_file(
        filename,
        as_attachment=True
    )
# ==========================
# VERIFY PASS
# ==========================
@app.route('/verify', methods=['GET', 'POST'])
def verify():

    result = None

    if request.method == 'POST':

        pass_id = request.form['pass_id']

        conn = sqlite3.connect('cloudpass.db')
        cur = conn.cursor()

        cur.execute(
            '''
            SELECT
                pass_id,
                source_city,
                destination_city,
                pass_type,
                amount,
                status
            FROM bus_pass
            WHERE pass_id=?
            ''',
            (pass_id,)
        )

        result = cur.fetchone()

        conn.close()

    return render_template(
        'verify_pass.html',
        result=result
    )

# ==========================
# MAIN
# ==========================
if __name__ == '__main__':
    create_db()
    app.run(debug=True)