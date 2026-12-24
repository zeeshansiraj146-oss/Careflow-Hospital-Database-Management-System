-- Hospital Database Management System (complete script)

DROP DATABASE IF EXISTS hospital_db;
CREATE DATABASE hospital_db;
USE hospital_db;

CREATE TABLE Department (department_id INT PRIMARY KEY, name VARCHAR(50) NOT NULL);
CREATE TABLE Doctor (doctor_id INT PRIMARY KEY, name VARCHAR(50) NOT NULL, specialization VARCHAR(50), phone VARCHAR(15), department_id INT, FOREIGN KEY (department_id) REFERENCES Department(department_id));
CREATE TABLE Patient (patient_id INT PRIMARY KEY, name VARCHAR(50) NOT NULL, age INT, gender VARCHAR(10), phone VARCHAR(15), address VARCHAR(100));
CREATE TABLE Appointment (appointment_id INT PRIMARY KEY, patient_id INT, doctor_id INT, appt_date DATE, FOREIGN KEY (patient_id) REFERENCES Patient(patient_id), FOREIGN KEY (doctor_id) REFERENCES Doctor(doctor_id));
CREATE TABLE Room (room_id INT PRIMARY KEY, room_type VARCHAR(30), status VARCHAR(20));
CREATE TABLE Admission (admission_id INT PRIMARY KEY, patient_id INT, room_id INT, admit_date DATE, discharge_date DATE, FOREIGN KEY (patient_id) REFERENCES Patient(patient_id), FOREIGN KEY (room_id) REFERENCES Room(room_id));
CREATE TABLE Bill (bill_id INT PRIMARY KEY, patient_id INT, amount DECIMAL(10,2), status VARCHAR(20), FOREIGN KEY (patient_id) REFERENCES Patient(patient_id));

INSERT INTO Department VALUES (1,'Cardiology'),(2,'Neurology'),(3,'Orthopedics'),(4,'Pediatrics');
INSERT INTO Doctor VALUES (1,'Dr. Ali Khan','Heart Specialist','03001111111',1),(2,'Dr. Sara Ahmed','Neurologist','03002222222',2),(3,'Dr. Usman Raza','Bone Specialist','03003333333',3),(4,'Dr. Ayesha Malik','Child Specialist','03004444444',4);
INSERT INTO Patient VALUES (1,'Ahmed Ali',35,'Male','03111111111','Murree'),(2,'Fatima Noor',28,'Female','03122222222','Rawalpindi'),(3,'Bilal Hassan',45,'Male','03133333333','Islamabad'),(4,'Zainab Shah',8,'Female','03144444444','Murree'),(5,'Hamza Tariq',52,'Male','03155555555','Lahore');
INSERT INTO Appointment VALUES (1,1,1,'2026-11-25'),(2,2,2,'2026-11-26'),(3,3,3,'2026-11-26'),(4,4,4,'2026-11-27'),(5,5,1,'2026-11-28');
INSERT INTO Room VALUES (101,'General','Occupied'),(102,'General','Available'),(201,'Private','Occupied'),(202,'ICU','Available');
INSERT INTO Admission VALUES (1,1,101,'2026-11-20','2026-11-24'),(2,3,201,'2026-11-21',NULL),(3,5,202,'2026-11-22',NULL);
INSERT INTO Bill VALUES (1,1,15000.00,'Paid'),(2,2,3000.00,'Pending'),(3,3,45000.00,'Pending'),(4,4,2000.00,'Paid'),(5,5,60000.00,'Pending');
