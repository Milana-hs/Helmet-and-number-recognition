import mysql.connector
import os
import pytesseract
from PIL import Image
from tabulate import tabulate
from twilio.rest import Client
import csv
from datetime import datetime

# Twilio account credentials
TWILIO_ACCOUNT_SID = 'YOUR_TWILIO_SID'
TWILIO_AUTH_TOKEN = 'YOUR_TWILIO_AUTH_TOKEN'
TWILIO_PHONE_NUMBER = 'YOUR_TWILIO_NUMBER'

# Twilio client setup
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# Folder to save CSV file
save_folder = 'flask app edited'
csv_file_path = os.path.join(save_folder, 'helmet_defaulters.csv')

# Ensure the folder exists
os.makedirs(save_folder, exist_ok=True)

# Global set to store processed bike numbers
processed_numbers = set()

def extract_text_from_image(image_path):
    try:
        with Image.open(image_path) as img:
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            extracted_text = pytesseract.image_to_string(img)
            extracted_text = extracted_text.replace('.', '').replace(',', '').replace(' ', '').replace('-', '')

            if len(extracted_text) > 1 and extracted_text[:2] != 'TN':
                extracted_text = extracted_text[1:]

            return extracted_text.strip()
    except Exception as e:
        print(f"Error processing image '{image_path}': {e}")
        return ''

def send_message(bike_number, recipient_phone):
    try:
        message = f"You have not worn a helmet, and your vehicle number is {bike_number}."
        client.messages.create(
            body=message,
            from_=TWILIO_PHONE_NUMBER,
            to=f"+91{recipient_phone}"
        )
        print(f"Message sent successfully to {recipient_phone}")
    except Exception as e:
        print(f"Failed to send message: {e}")

def save_data_locally(bike_number, student_details):
    file_exists = os.path.isfile(csv_file_path)

    with open(csv_file_path, mode='a', newline='') as file:
        writer = csv.writer(file)

        if not file_exists or os.path.getsize(csv_file_path) == 0:
            writer.writerow(['Name', 'Register Number', 'Department', 'Email', 'Mobile Number', 'Bike Number', 'Date'])

        writer.writerow([*student_details, bike_number, datetime.now().strftime("%Y-%m-%d %H:%M:%S")])

def check_bike_number_with_database(bike_number):
    # Skip if the bike number has already been processed
    if bike_number in processed_numbers:
        return  # Exit without printing the "already processed" message

    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="root",
            password="YOUR_DB_PASSWORD",
            database="student"
        )

        cursor = connection.cursor()
        query = "SELECT Name, RegisterNum, Department, Email, MobileNum FROM student_info WHERE Bikeno = %s"
        cursor.execute(query, (bike_number,))
        result = cursor.fetchone()

        if result:
            name, register_num, department, email, mobile_number = result
            student_details = [name, register_num, department, email, mobile_number]

            save_data_locally(bike_number, student_details)

            data = [student_details]
            headers = ["Name", "Register Number", "Department", "Email", "Mobile Number"]
            print(tabulate(data, headers=headers, tablefmt="pretty"))

            # Send message to the student
            send_message(bike_number, mobile_number)
            processed_numbers.add(bike_number)  # Mark as processed after sending the message
        else:
            print(f"Bike number {bike_number} not found in the database")

    except mysql.connector.Error as err:
        print(f"Error: {err}")
    finally:
        cursor.close()
        connection.close()

# Folder containing the images of number plates
folder_path = 'number_plates'

if not os.path.exists(folder_path):
    print(f"Folder '{folder_path}' not found.")
else:
    for filename in os.listdir(folder_path):
        if filename.endswith('.jpg') or filename.endswith('.png'):
            image_path = os.path.join(folder_path, filename)
            extracted_text = extract_text_from_image(image_path)

            if extracted_text and extracted_text.startswith('TN'):
                print(f"Image name: {filename}, Number plate: {extracted_text}")
                check_bike_number_with_database(extracted_text)

print("License plate recognition complete.")
