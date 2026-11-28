"""Sample student project used by the viva-prep and readme-polish demos."""
import csv
import io
import sqlite3

from flask import Flask, request, Response

app = Flask(__name__)
DB = "attendance.db"


def get_db(path=DB):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS attendance (roll TEXT, day TEXT, present INTEGER)")
    return con


def mark_attendance(con, roll, day, present):
    con.execute("INSERT INTO attendance VALUES (?, ?, ?)", (roll, day, int(present)))
    con.commit()


def monthly_percentage(con, roll, month):
    rows = con.execute("SELECT present FROM attendance WHERE roll=? AND day LIKE ?", (roll, f"{month}%")).fetchall()
    return round(100 * sum(r[0] for r in rows) / len(rows), 1) if rows else 0.0


def export_csv(con, month):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["roll", "percentage"])
    for (roll,) in con.execute("SELECT DISTINCT roll FROM attendance ORDER BY roll"):
        w.writerow([roll, monthly_percentage(con, roll, month)])
    return buf.getvalue()


@app.post("/mark")
def mark():
    mark_attendance(get_db(), request.form["roll"], request.form["day"], request.form.get("present") == "1")
    return {"ok": True}


@app.get("/report/<month>.csv")
def report(month):
    return Response(export_csv(get_db(), month), mimetype="text/csv")


if __name__ == "__main__":
    app.run(debug=True)
