from fastapi import FastAPI
from database import get_connection

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Module 33 API running"}

@app.get("/patients")
def get_patients():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Patient")
    data = cursor.fetchall()
    conn.close()
    return {"patients": data}

@app.get("/progression")
def get_progression():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM Progression")
    data = cursor.fetchall()
    conn.close()
    return {"progression": data}
