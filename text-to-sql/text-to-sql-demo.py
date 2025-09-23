import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from vanna.openai.openai_chat import OpenAI_Chat
from vanna.chromadb.chromadb_vector import ChromaDB_VectorStore

class MyVanna(ChromaDB_VectorStore, OpenAI_Chat):
    def __init__(self, config=None):
        ChromaDB_VectorStore.__init__(self, config=config)
        OpenAI_Chat.__init__(self, config=config)

# Check if API key exists
api_key = os.getenv('OPENAI_API_KEY')
if not api_key:
    raise ValueError("OPENAI_API_KEY environment variable is not set. Please create a .env file with OPENAI_API_KEY=your_api_key")

vn = MyVanna(config={
    'model': 'gpt-4o-mini',
    'api_key': os.getenv('OPENAI_API_KEY'),
})

# hospital_schema = """
# CREATE TABLE Patients (
#     patient_id INT PRIMARY KEY AUTO_INCREMENT,
#     first_name VARCHAR(50),
#     last_name VARCHAR(50),
#     dob DATE,
#     gender VARCHAR(10),
#     phone VARCHAR(20),
#     address VARCHAR(255)
# );

# CREATE TABLE Doctors (
#     doctor_id INT PRIMARY KEY AUTO_INCREMENT,
#     first_name VARCHAR(50),
#     last_name VARCHAR(50),
#     specialization VARCHAR(100),
#     phone VARCHAR(20),
#     email VARCHAR(100)
# );

# CREATE TABLE Departments (
#     department_id INT PRIMARY KEY AUTO_INCREMENT,
#     name VARCHAR(100),
#     location VARCHAR(100)
# );

# CREATE TABLE Rooms (
#     room_id INT PRIMARY KEY AUTO_INCREMENT,
#     department_id INT,
#     room_number VARCHAR(10),
#     room_type VARCHAR(50),
#     FOREIGN KEY (department_id) REFERENCES Departments(department_id)
# );

# CREATE TABLE Appointments (
#     appointment_id INT PRIMARY KEY AUTO_INCREMENT,
#     patient_id INT,
#     doctor_id INT,
#     appointment_date DATETIME,
#     status VARCHAR(20),
#     FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
#     FOREIGN KEY (doctor_id) REFERENCES Doctors(doctor_id)
# );

# CREATE TABLE Admissions (
#     admission_id INT PRIMARY KEY AUTO_INCREMENT,
#     patient_id INT,
#     room_id INT,
#     admission_date DATE,
#     discharge_date DATE,
#     FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
#     FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
# );

# CREATE TABLE Medications (
#     medication_id INT PRIMARY KEY AUTO_INCREMENT,
#     name VARCHAR(100),
#     description VARCHAR(255),
#     dosage VARCHAR(50)
# );

# CREATE TABLE Prescriptions (
#     prescription_id INT PRIMARY KEY AUTO_INCREMENT,
#     patient_id INT,
#     doctor_id INT,
#     medication_id INT,
#     prescribed_date DATE,
#     FOREIGN KEY (patient_id) REFERENCES Patients(patient_id),
#     FOREIGN KEY (doctor_id) REFERENCES Doctors(doctor_id),
#     FOREIGN KEY (medication_id) REFERENCES Medications(medication_id)
# );

# CREATE TABLE Bills (
#     bill_id INT PRIMARY KEY AUTO_INCREMENT,
#     patient_id INT,
#     amount DECIMAL(10,2),
#     bill_date DATE,
#     status VARCHAR(20),
#     FOREIGN KEY (patient_id) REFERENCES Patients(patient_id)
# );

# CREATE TABLE Nurses (
#     nurse_id INT PRIMARY KEY AUTO_INCREMENT,
#     first_name VARCHAR(50),
#     last_name VARCHAR(50),
#     department_id INT,
#     phone VARCHAR(20),
#     FOREIGN KEY (department_id) REFERENCES Departments(department_id)
# );
# """

# vn.train(ddl=hospital_schema)

# vn.train(documentation="""
# Our hospital database defines Patients, Doctors, Departments, Nurses, Rooms, Admissions, Appointments, Medications, Prescriptions, and Bills.
# Patients can have appointments with doctors or be admitted into rooms belonging to a department. 
# Doctors prescribe medications, which are stored as prescriptions. 
# Admissions track room allocations and lengths of stay. 
# Bills track patient charges and payment status. 
# Nurses are assigned to departments. 
# """)

# vn.train(sql="SELECT p.first_name, p.last_name FROM Patients p;")
# vn.train(sql="SELECT d.first_name, d.last_name, COUNT(*) as num_patients FROM Doctors d JOIN Appointments a ON d.doctor_id=a.doctor_id GROUP BY d.doctor_id;")
# vn.train(sql="SELECT m.name, COUNT(*) FROM Prescriptions pr JOIN Medications m ON pr.medication_id=m.medication_id GROUP BY m.name;")

# Example: Get SQL for scheduled appointments
sql1 = vn.ask("List all patients with their assigned doctor in upcoming appointments")
print(sql1)

# Example: Patients admitted in Cardiology
sql2 = vn.ask("Get all patients currently admitted in the Cardiology department")
print(sql2)

# Example: Revenue per department
sql3 = vn.ask("Show the total billing revenue per department")
print(sql3)

# Example: Which medication is most prescribed?
sql4 = vn.ask("Find the most prescribed medication")
# print(sql4)

