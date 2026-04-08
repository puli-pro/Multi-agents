from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import re
import os
import pandas as pd
import pickle
import os
import numpy as np
import sqlite3
import hashlib
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_session import Session
import requests

app = Flask(__name__)


app.secret_key = os.urandom(24)  # Secure secret key
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

import random

# Generate OTP
def generate_otp():
    return str(random.randint(100000, 999999))

# Database initialization
def init_db():
    conn = sqlite3.connect('users.db',timeout=10)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,pyt 
            location TEXT NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

# Update forgot_password route to use flash messages
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']

        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()
            c.execute("SELECT id FROM users WHERE email = ?", (email,))
            user = c.fetchone()
            conn.close()

            if user:
                otp = generate_otp()
                session['otp'] = otp
                session['email'] = email
                print("hellow",email)
                send_otp_email(email, otp)
                flash("OTP has been sent to your email")
                return redirect(url_for('verify_otp'))
            else:
                flash("Email not registered")
                return render_template('forgot_password.html')

        except Exception as e:
            flash(f"An error occurred: {str(e)}")
            return render_template('forgot_password.html')

    return render_template('forgot_password.html')

# Update verify_otp route
@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if request.method == 'POST':
        entered_otp = request.form['otp']

        if 'otp' in session and session['otp'] == entered_otp:
            flash("OTP verified successfully")
            return redirect(url_for('reset_password'))
        else:
            flash("Invalid OTP")
            return render_template('verify_otp.html')

    return render_template('verify_otp.html')

def get_db_connection():
    conn = sqlite3.connect('users.db', timeout=30)  # Increase timeout to 30 seconds
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.row_factory = sqlite3.Row
    return conn

# Update reset_password route
@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        new_password = request.form['new_password']
        confirm_password = request.form['confirm_password']

        if new_password != confirm_password:
            print("Password not matched")
            flash("Passwords do not match")
            return render_template('reset_password.html')

        if not validate_password(new_password):
            flash("Password must be at least 8 characters with uppercase, lowercase, and number")
            return render_template('reset_password.html')

        try:
            email = session.get('email')
            if not email:
                print('Email not found')
                flash("Session expired. Please try again.")
                return redirect(url_for('forgot_password'))

            # Store the password as plain text (not recommended)
            conn = get_db_connection()
            print("connection",conn)
            c = conn.cursor()
            print("1111", email,new_password)
            c.execute("UPDATE users SET password = ? WHERE email = ?", (new_password, email))
            print("2222", email)
            conn.commit()

            session.pop('otp', None)
            session.pop('email', None)
            flash("Password reset successfully")
            return redirect(url_for('login'))
        except Exception as e:
            flash(f"An error occurred: {str(e)}")
            return render_template('reset_password.html')
        finally:
            conn.close()

    return render_template('reset_password.html')

# Helper function to send OTP email
def send_otp_email(email, otp):
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_HOST_USER
        msg['To'] = email
        msg['Subject'] = 'Your OTP for Password Reset'

        body = f"""
        Dear User,

        Your OTP for password reset is: {otp}

        Please use this OTP to reset your password. The OTP is valid for a limited time.

        Stay safe,
        Flood Risk Management System
        """
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
            server.send_message(msg)

    except Exception as e:
        print(f"Failed to send OTP email: {str(e)}")



# Email validation
def validate_email(email):
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None

# Password validation
def validate_password(password):
    return (len(password) >= 8 and 
            any(c.isupper() for c in password) and 
            any(c.islower() for c in password) and 
            any(c.isdigit() for c in password))

@app.route('/')
def index():
    return render_template('landing.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        location = request.form['location']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # Validation checks
        if not username or not email or not location or not password:
            return "All fields are required", 400

        if not validate_email(email):
            return "Invalid email format", 400

        if not validate_password(password):
            return "Password must be at least 8 characters with uppercase, lowercase, and number", 400

        if password != confirm_password:
            return "Passwords do not match", 400

        # Database connection
        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()

            # Check if user already exists
            c.execute("SELECT * FROM users WHERE email = ?", (email,))
            if c.fetchone():
                return "Email already registered", 400

            # Insert new user
            c.execute("INSERT INTO users (username, email, location, password) VALUES (?, ?, ?, ?)", 
                      (username, email, location, password))
            conn.commit()
            conn.close()

            return redirect(url_for('login'))
        except Exception as e:
            return f"An error occurred: {str(e)}", 500

    return render_template('signup.html')
    
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        try:
            conn = sqlite3.connect('users.db')
            c = conn.cursor()

            # Verify user credentials
            c.execute("SELECT id, username, email, location FROM users WHERE email = ? AND password = ?", (email, password))
            user = c.fetchone()
            conn.close()

            if user:
                session['id'] = user[0]
                session['username'] = user[1]
                session['email'] = user[2]
                session['location'] = user[3]

                return redirect(url_for('land'))  # Redirect to index.html
            else:
                return "Invalid email or password", 401

        except Exception as e:
            return f"An error occurred: {str(e)}", 500

    return render_template('login.html')



@app.route('/index')
def land():
    return render_template('index.html', 
        username=session['username'], 
        email=session['email'],
        city=session['location']
    )




# Load the trained model
model_path = 'results/mymodel.pkl'
if os.path.exists(model_path):
    with open(model_path, 'rb') as file:
        model_data = pickle.load(file)
        model = model_data['model']
        label_encoder = model_data['label_encoder']
else:
    print("Model file not found!")
    model = None
    label_encoder = None

@app.route("/ress")
def res():
    return render_template('res.html')

@app.route("/dash")
def dash():
    return render_template('dashboard.html')


import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Email configuration
EMAIL_HOST = 'smtp.gmail.com'  # Replace with your SMTP server
EMAIL_PORT = 587  # Replace with your SMTP port
EMAIL_HOST_USER = 'chidvilasmargana@gmail.com'  # Replace with your email
EMAIL_HOST_PASSWORD = 'eqjxypupkazbuybp'  # Use an app password for security

def send_location_notifications(location, prediction):
    """
    Send email notifications to all users in a specific location
    about the flood prediction.
    """
    try:
        # Connect to the database
        conn = sqlite3.connect('users.db')
        c = conn.cursor()

        # Find all users in the same location
        c.execute("SELECT email, username FROM users WHERE location = ?", (location,))
        users = c.fetchall()
        print(users)
        conn.close()

        # If no users found, return
        if not users:
            return

        # Create email message
        for email, username in users:
            try:
                # Create message container
                msg = MIMEMultipart()
                msg['From'] = EMAIL_HOST_USER
                msg['To'] = email
                msg['Subject'] = f'Flood Risk Alert for {location}'

                # Compose email body
                body = f"""
                Dear {username},

                An important flood risk assessment has been conducted for {location}.

                Prediction Result: {prediction}

                Please take necessary precautions and stay informed about potential flood risks.

                Stay safe,
                Flood Risk Management System
                """

                # Attach body to email
                msg.attach(MIMEText(body, 'plain'))

                # Send email
                with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
                    server.starttls()  # Enable TLS encryption
                    server.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
                    server.send_message(msg)

            except Exception as email_error:
                print(f"Failed to send email to {email}: {str(email_error)}")

    except Exception as db_error:
        print(f"Database error: {str(db_error)}")




@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if request.method == 'POST':
        try:
            # Predefined categories to ensure all columns exist
            monsoon_categories = ['Low', 'Low-Medium', 'Medium', 'Medium-High', 'High']
            deforestation_categories = ['Low', 'Low-Medium', 'Medium', 'Medium-High', 'High']

            # Get form data
            monsoon_intensity = request.form.get('monsoonIntensity', 'Medium')
            deforestation = request.form.get('deforestation', 'Medium')
            
            # Create a dictionary with input data
            input_data = {
                # Include original categorical columns
                'MonsoonIntensity': monsoon_intensity,
                'Deforestation': deforestation,
                
                # Numeric features
                'ClimateChange': float(request.form.get('climateChange', 0.0)),
                'Urbanization': int(request.form.get('urbanization', 0)),
                'DamsQuality': int(request.form.get('damsQuality', 0)),
                'DrainageSystems': int(request.form.get('drainageSystems', 0)),
                'CoastalVulnerability': int(request.form.get('coastalVulnerability', 0)),
                'Landslides': int(request.form.get('landslides', 0)),
                'PopulationScore': int(request.form.get('populationScore', 0)),
                'WetlandLoss': int(request.form.get('wetlandLoss', 0)),
                'InfrastructureQuality': float(request.form.get('infrastructureQuality', 0.0))
            }

            # Convert to DataFrame
            input_df = pd.DataFrame([input_data])

            # Make prediction
            if model is not None and label_encoder is not None:
                prediction = model.predict(input_df)[0]
                print(prediction)
                prediction_label = label_encoder.inverse_transform([prediction])[0]
                send_location_notifications(session['location'], prediction_label)
                return render_template('result.html', prediction=prediction_label,pred=prediction)
            else:
                return "Model not loaded correctly."

        except Exception as e:
            # Print full error for debugging
            import traceback
            print(traceback.format_exc())
            return f"Prediction error: {str(e)}"
    
    return render_template('predict.html')







@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))




if __name__ == '__main__':
    init_db()
    app.run(debug=True) 
    




https://nnxggjwryhvqspgksxtp.supabase.co