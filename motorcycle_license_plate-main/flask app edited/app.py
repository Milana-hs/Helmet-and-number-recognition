from flask import Flask, render_template, request, redirect, url_for, send_file
import pandas as pd
import os
import csv
from collections import Counter

app = Flask(__name__)

# Basic in-memory user for admin login
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'CHANGE_ME'  # Change this for security

students = []

# Define file paths relative to the project directory
STUDENT_CSV_PATH = os.path.join(os.path.dirname(__file__), 'students.csv')
HELMET_CSV_PATH = os.path.join(os.path.dirname(__file__), 'helmet_defaulters.csv')


@app.route('/')
def home():
    return redirect(url_for('student_registration'))


@app.route('/register', methods=['GET', 'POST'])
def student_registration():
    if request.method == 'POST':
        student_data = {
            'name': request.form['name'],
            'register_number': request.form['register_number'],
            'department': request.form['department'],
            'vehicle_number': request.form['vehicle_number'],
            'mobile_number': request.form['mobile_number'],
            'email': request.form['email']
        }
        students.append(student_data)
        pd.DataFrame(students).to_csv(STUDENT_CSV_PATH, index=False)
        return redirect(url_for('student_registration'))

    return render_template('student_registration.html')


@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            return redirect(url_for('admin_dashboard'))

    return render_template('admin_login.html')


@app.route('/admin_dashboard')
def admin_dashboard():
    return render_template('admin_dashboard.html')


@app.route('/download_students')
def download_students():
    return send_file(STUDENT_CSV_PATH, as_attachment=True)


@app.route('/defaulters')
def defaulters():
    if os.path.exists(HELMET_CSV_PATH):
        try:
            # Read CSV file
            df = pd.read_csv(HELMET_CSV_PATH)

            # Ensure correct column names are present
            required_columns = ['Name', 'Register Number', 'Department', 'Bike Number']
            if not all(col in df.columns for col in required_columns):
                return render_template('defaulters.html', defaulters=[])

            # Count occurrences and prepare final defaulters list
            defaulters = df.to_dict(orient='records')
            register_counts = Counter(df['Register Number'])

            # Add 'count' field to each defaulter's record
            unique_defaulters = []
            for defaulter in defaulters:
                if defaulter['Register Number'] not in [d['Register Number'] for d in unique_defaulters]:
                    defaulter['count'] = register_counts[defaulter['Register Number']]
                    unique_defaulters.append(defaulter)

            return render_template('defaulters.html', defaulters=unique_defaulters)
        except Exception as e:
            return render_template('defaulters.html', defaulters=[])
    else:
        return render_template('defaulters.html', defaulters=[])



if __name__ == '__main__':
    app.run(port=5001, debug=True)
