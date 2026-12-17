"""Data layer. The only file that touches storage: swap it for SQLite/MySQL later."""
import json, os, hashlib, secrets
from datetime import date, datetime

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hospital_data.json")

def hash_pw(password, salt=None):
    salt = salt or secrets.token_hex(8)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()

def check_pw(password, stored):
    return hash_pw(password, stored.split("$")[0]) == stored

class Database:
    def __init__(self, path=FILE):
        self.path = path
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                self.data = json.load(f)
        else:
            self.data = {}
            self.seed()

    def save(self):
        with open(self.path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=1)
        os.replace(self.path + ".tmp", self.path)   # never leaves a half-written file

    def all(self, table):
        return self.data.setdefault(table, [])

    def get(self, table, rid):
        return next((r for r in self.all(table) if r["id"] == rid), None)

    def insert(self, table, row):
        prefix = "".join(w[0] for w in table.split())[:2].upper() if " " in table else table[:3].upper()
        last = max([int(r["id"].split("-")[1]) for r in self.all(table)], default=0)
        row["id"] = f"{prefix}-{last + 1:04d}"
        self.all(table).append(row)
        self.save()
        return row

    def delete(self, table, rid):
        self.data[table] = [r for r in self.all(table) if r["id"] != rid]
        self.save()

    def log(self, user, action):
        self.all("Logs").append({"time": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "user": user, "action": action})
        self.save()

    def settings(self):
        return self.data.setdefault("Settings", {"hospital": "City Care Hospital", "currency": "Rs", "low_stock": "10"})

    def seed(self):
        today = str(date.today())
        self.settings()
        for user, role, name in [("admin", "Admin", "Administrator"), ("doctor", "Doctor", "Dr. Anil"),
                ("nurse", "Nurse", "Nurse Maya"), ("reception", "Receptionist", "Riya"), ("pharma", "Pharmacist", "Farhan")]:
            self.insert("Users", {"username": user, "password": hash_pw(user + "123"), "role": role, "staff": name, "status": "Active"})
            if role != "Admin":
                self.insert("Staff", {"name": name, "role": role, "department": "General", "phone": "9000000000", "status": "Active"})
        p = self.insert("Patients", {"name": "Sample Patient", "age": "34", "phone": "9876543210", "reason": "Fever",
                                     "status": "Outpatient", "doctor": "Dr. Anil", "nurse": "Nurse Maya", "history": ""})
        self.insert("Rooms", {"room": "101", "bed": "A", "type": "General", "rate": "800", "status": "Available"})
        self.insert("Medicines", {"name": "Paracetamol 500", "price": "2", "stock": "100", "expiry": "2028-01-31"})
        self.insert("Schedules", {"staff": "Dr. Anil", "date": today, "start": "09:00", "end": "17:00", "status": "On_duty"})
