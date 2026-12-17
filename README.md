
# CarePoint – Hospital Management System

A desktop-based Hospital Management System developed using **Python and Tkinter**, designed to simplify hospital operations through a modern graphical interface and role-based access control.

CarePoint brings patient management, appointments, admissions, room allocation, billing, pharmacy inventory and clinical records together in one application.

---

## Project Overview

CarePoint is a Python desktop application designed to help manage essential hospital activities through a centralized interface.

The system supports five user roles:

- Admin
- Doctor
- Nurse
- Receptionist
- Pharmacist

Each role receives access to the modules and actions required for its responsibilities. Administrators can manage users, customize permissions, monitor hospital activity and access operational reports.

The project uses a local data-storage layer and is structured as a learning project that can be extended to use SQLite or MySQL in the future.

## Application Features

### 1. Dashboard and Analytics

The dashboard provides an overview of hospital operations using KPI cards, charts and important statistics.

- Total registered patients
- Total hospital staff
- Doctors currently on duty
- Revenue received
- Outstanding patient balances
- Pharmacy sales
- Available beds
- Low-stock medicine alerts
- Medicine purchase totals
- Pharmacy profit overview
- Appointment activity

The dashboard uses visual charts to make important information easier to understand.

### 2. Patient Management

Manage patient registration and patient-related information.

- Register new patients
- View and search patient records
- Edit patient details
- Track patient age and contact information
- Record the reason for the visit
- Maintain patient status
- Link patients with doctors and nurses
- View medical history
- Track appointments and admissions

### 3. Appointment Management

Manage patient appointments and doctor schedules.

- Create appointments
- Search appointment records
- Select patients and doctors
- Set appointment date and time
- Track booking status
- Reschedule or cancel appointments
- Monitor waiting and completed appointments

### 4. Admission and Discharge Management

Manage inpatient records and hospital stays.

- Register patient admissions
- Allocate available rooms and beds
- Track admission dates
- Record discharge dates
- Maintain admission status
- Add discharge summaries
- Calculate room charges based on the length of stay

### 5. Room and Bed Management

Monitor hospital room availability.

- Create room records
- Add bed details
- Categorize rooms as General, Private or ICU
- Set room charges
- Track available and occupied beds
- Mark rooms under maintenance
- Link room allocation with patient admissions

### 6. Billing and Payment Management

Maintain patient billing records and payment details.

- Generate patient bills
- Add itemized billing descriptions
- Calculate total bill amounts
- Record payments
- Track outstanding balances
- Select payment modes
- Maintain payment history
- Generate text-based receipts

Supported payment modes include:

- Cash
- Card
- UPI
- Insurance

### 7. Medical Records and Prescriptions

Maintain clinical information associated with patients.

- Record diagnoses
- Add consultation notes
- Create prescriptions
- Select medicines
- Record medicine quantities and instructions
- Track prescription status
- Maintain patient medical records

### 8. Laboratory Management

Manage laboratory test requests and results.

- Create laboratory test requests
- Link tests with patient records
- Record test details
- Track request status
- Store test results

### 9. Nursing Management

Support basic nursing record management.

- Record vital signs
- Add nursing notes
- Record patient observations
- Track medication-related activities
- Maintain discharge checklists
- Link nursing records with patients

### 10. Pharmacy and Inventory Management

Manage medicine stock, purchases and pharmacy sales.

- Add and update medicine records
- Maintain medicine purchase and selling prices
- Track available stock
- Record medicine expiry dates
- Manage suppliers
- Record medicine purchases
- Automatically update stock after purchases
- Process pharmacy sales
- Reduce stock after sales
- Identify low-stock medicines
- Prevent sales of expired medicines
- Generate pharmacy receipts

### 11. Staff and Schedule Management

Maintain hospital staff information and schedules.

- Manage doctors
- Manage nurses
- Manage receptionists
- Manage pharmacists
- Record staff departments and contact details
- Maintain staff status
- Create work schedules
- Track staff duty status

### 12. User Accounts and Role-Based Access

CarePoint supports role-based access management.

| Role | Main responsibilities |
|---|---|
| Admin | Complete system management |
| Doctor | Patient records, consultations, prescriptions and laboratory requests |
| Nurse | Patient observations, nursing notes and vital records |
| Receptionist | Patient registration, appointments, admissions and billing |
| Pharmacist | Medicines, purchases, prescriptions and pharmacy sales |

The Admin can configure access permissions for different roles, including viewing, adding, editing and deleting records where permitted.

### 13. Administration and System Management

Additional administrator tools include:

- User account management
- Role-based access configuration
- Application settings
- Activity logs
- Data backup
- Data restoration
- Export records to CSV

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Tkinter | Desktop graphical user interface |
| ttk | Interface widgets and styling |
| JSON | Local data storage |
| CSV | Data export |
| File Handling | Reading and writing application records |
| OOP | Classes and object-oriented structure |
| Datetime | Dates, appointments and schedules |

## Project Structure

```text
carepoint-hospital-management-system/
│
├── app.py
├── database.py
├── README.md
├── requirements.txt
│
├── data/
│
├── receipts/
│
└── backups/
```

The exact folders may be created automatically when the application runs. Keep all supplied Python files together in the same project directory.

## Installation and Setup

### Requirements

- Python 3.10 or newer recommended
- Windows, macOS or Linux
- Tkinter support
- No SQL server is required for the current local-storage version

### Step 1: Clone the repository

```bash
git clone https://github.com/anooj-77/CarePoint-Hospital-Management-System-Python-Tkinter.git
```

### Step 2: Open the project folder

```bash
cd carepoint-hospital-management-system
```

### Step 3: Run the application

```bash
python app.py
```

If your system uses the Python launcher on Windows, you can also try:

```bash
py app.py
```

Use the initial administrator account supplied with the project. Change the initial password before using the application with any non-demo information.

## How to Use

1. Launch the application.
2. Sign in with an active user account.
3. The system displays the dashboard available to that role.
4. Use the sidebar to open permitted modules.
5. Add, view, edit or manage records according to the assigned permissions.
6. Administrators can manage user accounts and role access.
7. Use the backup option to create a copy of the local data.


## Access details(id and password(demo A/c))
1. admin - admin123
2. doctor - doctor123
3. nurse - nurse123
4. reception - reception123
5. pharma - pharma123

## Data Storage

The current application uses a local data-storage layer rather than a live hospital SQL server.

The storage implementation is separated into `database.py`, allowing the project to be extended later.

Planned database improvements:

- SQLite integration
- MySQL integration
- Relational tables
- Primary and foreign keys
- Database transactions
- Improved data validation
- Multi-user database access

## Future Improvements

- Complete SQL database integration
- Advanced patient search and filtering
- Printable PDF invoices
- More detailed hospital analytics
- Doctor-specific patient assignment
- Nurse-specific patient assignment
- Advanced appointment availability management
- Improved audit and security controls
- Automated database backup
- Enhanced reporting and data visualization

## Learning Objectives

This project demonstrates practical use of:

- Python fundamentals
- Conditional statements
- Loops and functions
- Lists and dictionaries
- Object-oriented programming
- File handling
- GUI development using Tkinter
- Data validation
- Role-based access concepts
- Basic application architecture

## Important Disclaimer

CarePoint is an educational software project and portfolio demonstration. It is not certified or intended for real hospital operations.

Do not use real patient information, medical records or financial data. Production deployment would require stronger security, privacy controls, auditability, reliable database transactions, clinical validation and compliance with applicable regulations.

GitHub: https://github.com/anooj-77

---

If you find this project useful, consider giving the repository a ⭐ on GitHub.

**CarePoint – Simplifying Hospital Operations Through Technology.**
