import os
from dotenv import load_dotenv
import csv
import io
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash, abort, session, Response
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-this-secret")

DB = dict(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=int(os.environ.get("DB_PORT", "3306")),
    user=os.environ.get("DB_USER", "root"),
    password=os.environ.get("DB_PASSWORD", ""),
    database=os.environ.get("DB_NAME", "hospital_db"),
    use_pure=True,
)


def q(sql, args=(), write=False):
    con = mysql.connector.connect(**DB)
    cur = con.cursor(dictionary=True)
    try:
        cur.execute(sql, args)
        if write:
            con.commit()
            return None
        return cur.fetchall()
    finally:
        cur.close()
        con.close()


APPT = ("SELECT a.appointment_id, p.name AS patient, d.name AS doctor, a.appt_date "
        "FROM Appointment a JOIN Patient p ON a.patient_id=p.patient_id "
        "JOIN Doctor d ON a.doctor_id=d.doctor_id ORDER BY a.appt_date DESC")

T = {
    "patients": dict(table="Patient", pk="patient_id", title="Patients", one="patient",
                     cols=["name", "age", "gender", "phone", "address"], fk={},
                     choices={"gender": ["Male", "Female"]}, sql="SELECT * FROM Patient"),
    "doctors": dict(table="Doctor", pk="doctor_id", title="Doctors", one="doctor",
                    cols=["name", "specialization", "phone", "department_id"],
                    fk={"department_id": ("Department", "department_id", "name")}, choices={},
                    sql="SELECT d.doctor_id, d.name, d.specialization, d.phone, p.name AS department "
                        "FROM Doctor d LEFT JOIN Department p ON d.department_id=p.department_id"),
    "departments": dict(table="Department", pk="department_id", title="Departments", one="department",
                        cols=["name"], fk={}, choices={}, sql="SELECT * FROM Department"),
    "appointments": dict(table="Appointment", pk="appointment_id", title="Appointments", one="appointment",
                         cols=["patient_id", "doctor_id", "appt_date"],
                         fk={"patient_id": ("Patient", "patient_id", "name"),
                             "doctor_id": ("Doctor", "doctor_id", "name")}, choices={}, sql=APPT),
    "rooms": dict(table="Room", pk="room_id", title="Rooms", one="room",
                  cols=["room_type", "status"], fk={},
                  choices={"room_type": ["General", "Private", "ICU"], "status": ["Available", "Occupied"]},
                  sql="SELECT * FROM Room"),
    "admissions": dict(table="Admission", pk="admission_id", title="Admissions", one="admission",
                       cols=["patient_id", "room_id", "admit_date", "discharge_date"],
                       fk={"patient_id": ("Patient", "patient_id", "name"),
                           "room_id": ("Room", "room_id", "CONCAT(room_id,' - ',room_type)")}, choices={},
                       sql="SELECT a.admission_id, p.name AS patient, a.room_id AS room, a.admit_date, a.discharge_date "
                           "FROM Admission a JOIN Patient p ON a.patient_id=p.patient_id ORDER BY a.admit_date DESC"),
    "bills": dict(table="Bill", pk="bill_id", title="Bills", one="bill",
                  cols=["patient_id", "amount", "status"],
                  fk={"patient_id": ("Patient", "patient_id", "name")}, choices={"status": ["Paid", "Pending"]},
                  sql="SELECT b.bill_id, p.name AS patient, b.amount, b.status "
                      "FROM Bill b JOIN Patient p ON b.patient_id=p.patient_id ORDER BY b.bill_id"),
}


@app.errorhandler(mysql.connector.Error)
def db_error(e):
    hints = {1045: "MySQL rejected the user name or password in the DB line of app.py.",
             2003: "MySQL is not running, or the port is wrong. Start MySQL and check port 3306.",
             1146: "A table is missing. Stop the site and run python app.py again so it is created.",
             1049: "The database hospital_db does not exist. Run hospital_complete.sql in Workbench first."}
    return render_template("dberror.html", e=e, hint=hints.get(e.errno, "Check the DB line in app.py.")), 500


@app.context_processor
def inject():
    return dict(T=T, dbinfo=f"{DB['database']} @ {DB['host']}:{DB['port']}",
                user=session.get("user"), role=session.get("role"))


@app.template_filter("label")
def label(c):
    return c.replace("_id", "").replace("_", " ").capitalize()


@app.template_filter("money")
def money(v):
    return f"{float(v):,.0f}"


def get_t(key):
    if key not in T:
        abort(404)
    return T[key]


@app.route("/")
def home():
    n = lambda t, w="": q(f"SELECT COUNT(*) AS c FROM {t} {w}")[0]["c"]
    stats = [("Patients", n("Patient")), ("Doctors", n("Doctor")),
             ("Admitted now", n("Admission", "WHERE discharge_date IS NULL")),
             ("Pending bills (PKR)", money(q("SELECT COALESCE(SUM(amount),0) AS c FROM Bill WHERE status='Pending'")[0]["c"]))]
    rooms = q("SELECT r.room_id, r.room_type, r.status, p.name AS patient FROM Room r "
              "LEFT JOIN Admission a ON a.room_id=r.room_id AND a.discharge_date IS NULL "
              "LEFT JOIN Patient p ON p.patient_id=a.patient_id ORDER BY r.room_id")
    charts = [("Appointments per doctor", q("SELECT d.name AS label, COUNT(a.appointment_id) AS value FROM Doctor d "
                                            "LEFT JOIN Appointment a ON a.doctor_id=d.doctor_id GROUP BY d.name")),
              ("Bills by status (PKR)", q("SELECT status AS label, SUM(amount) AS value FROM Bill GROUP BY status")),
              ("Patients by gender", q("SELECT gender AS label, COUNT(*) AS value FROM Patient GROUP BY gender"))]
    return render_template("dashboard.html", stats=stats, rooms=rooms, charts=charts, recent=q(APPT + " LIMIT 5"))


@app.route("/status")
def status():
    info = q("SELECT @@hostname AS hostname, @@port AS port, @@version AS version, "
             "DATABASE() AS db, CURRENT_USER() AS user, @@datadir AS datadir")[0]
    last = q("SELECT patient_id, name FROM Patient ORDER BY patient_id DESC LIMIT 3")
    return render_template("status.html", info=info, last=last)


@app.route("/<key>")
def lst(key):
    t = get_t(key)
    rows = q(t["sql"])
    s = request.args.get("s", "").strip().lower()
    if s:
        rows = [r for r in rows if s in " ".join(str(v) for v in r.values()).lower()]
    return render_template("list.html", t=t, key=key, rows=rows, s=s)


@app.route("/<key>/new", methods=["GET", "POST"])
@app.route("/<key>/<int:id>/edit", methods=["GET", "POST"])
def form(key, id=None):
    t = get_t(key)
    row = {c: request.form.get(c, "") for c in t["cols"]} if request.method == "POST" else {}
    if request.method == "POST":
        vals = [request.form.get(c) or None for c in t["cols"]]
        try:
            if id is None:
                new = q(f"SELECT COALESCE(MAX({t['pk']}),0)+1 AS n FROM {t['table']}")[0]["n"]
                q(f"INSERT INTO {t['table']} ({t['pk']},{','.join(t['cols'])}) VALUES (%s{',%s' * len(vals)})",
                  [new] + vals, True)
                flash(f"{t['one'].capitalize()} added (ID {new}). Saved in {DB['database']}.{t['table']}.")
            else:
                q(f"UPDATE {t['table']} SET {','.join(c + '=%s' for c in t['cols'])} WHERE {t['pk']}=%s",
                  vals + [id], True)
                flash(f"{t['one'].capitalize()} updated.")
            return redirect(url_for("lst", key=key))
        except mysql.connector.Error as e:
            flash(f"Could not save: {e.msg}", "error")
    elif id is not None:
        r = q(f"SELECT * FROM {t['table']} WHERE {t['pk']}=%s", (id,))
        if not r:
            abort(404)
        row = {c: ("" if r[0][c] is None else r[0][c]) for c in t["cols"]}
    opts = {c: q(f"SELECT {f[1]} AS id, {f[2]} AS label FROM {f[0]} ORDER BY {f[1]}") for c, f in t["fk"].items()}
    return render_template("form.html", t=t, key=key, row=row, opts=opts, editing=id is not None)


@app.post("/<key>/<int:id>/delete")
def delete(key, id):
    t = get_t(key)
    if session.get("role") != "admin":
        flash("Only an admin can delete records.", "error")
        return redirect(url_for("lst", key=key))
    try:
        q(f"DELETE FROM {t['table']} WHERE {t['pk']}=%s", (id,), True)
        flash(f"{t['one'].capitalize()} deleted.")
    except mysql.connector.Error as e:
        if e.errno == 1451:
            flash(f"This {t['one']} is linked to other records, so it cannot be deleted.", "error")
        else:
            flash(f"Could not delete: {e.msg}", "error")
    return redirect(url_for("lst", key=key))


def transaction(steps):
    con = mysql.connector.connect(**DB)
    cur = con.cursor(dictionary=True)
    try:
        for sql, args in steps:
            cur.execute(sql, args)
        con.commit()
    except mysql.connector.Error:
        con.rollback()
        raise
    finally:
        cur.close()
        con.close()


@app.before_request
def require_login():
    if request.endpoint not in ("login", "static") and "user" not in session:
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        rows = q("SELECT * FROM Users WHERE username=%s", (request.form["username"],))
        if rows and check_password_hash(rows[0]["password_hash"], request.form["password"]):
            session["user"], session["role"] = rows[0]["username"], rows[0]["role"]
            return redirect(url_for("home"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/patients/<int:id>/profile")
def profile(id):
    p = q("SELECT * FROM Patient WHERE patient_id=%s", (id,))
    if not p:
        abort(404)
    appts = q("SELECT a.appt_date, d.name AS doctor, d.specialization FROM Appointment a "
              "JOIN Doctor d ON a.doctor_id=d.doctor_id WHERE a.patient_id=%s ORDER BY a.appt_date DESC", (id,))
    adm = q("SELECT a.room_id, r.room_type, a.admit_date, a.discharge_date FROM Admission a "
            "JOIN Room r ON a.room_id=r.room_id WHERE a.patient_id=%s ORDER BY a.admit_date DESC", (id,))
    bills = q("SELECT bill_id, amount, status FROM Bill WHERE patient_id=%s", (id,))
    return render_template("profile.html", p=p[0], appts=appts, adm=adm, bills=bills)


@app.post("/bills/<int:id>/pay")
def pay_bill(id):
    q("UPDATE Bill SET status='Paid' WHERE bill_id=%s", (id,), True)
    flash("Bill marked as paid.")
    return redirect(url_for("lst", key="bills"))


@app.route("/bills/<int:id>/invoice")
def invoice(id):
    b = q("SELECT b.bill_id, b.amount, b.status, p.patient_id, p.name, p.phone, p.address "
          "FROM Bill b JOIN Patient p ON b.patient_id=p.patient_id WHERE b.bill_id=%s", (id,))
    if not b:
        abort(404)
    return render_template("invoice.html", b=b[0])


@app.route("/admit", methods=["GET", "POST"])
def admit():
    if request.method == "POST":
        f = request.form
        new = q("SELECT COALESCE(MAX(admission_id),0)+1 AS n FROM Admission")[0]["n"]
        try:
            transaction([("INSERT INTO Admission (admission_id, patient_id, room_id, admit_date) VALUES (%s,%s,%s,CURDATE())",
                          (new, f["patient_id"], f["room_id"])),
                         ("UPDATE Room SET status='Occupied' WHERE room_id=%s", (f["room_id"],))])
            flash("Patient admitted. Room marked as Occupied.")
            return redirect(url_for("lst", key="admissions"))
        except mysql.connector.Error as e:
            flash(f"Could not admit: {e.msg}", "error")
    return render_template("admit.html", patients=q("SELECT patient_id, name FROM Patient ORDER BY name"),
                           rooms=q("SELECT room_id, room_type FROM Room WHERE status='Available' ORDER BY room_id"))


@app.post("/admissions/<int:id>/discharge")
def discharge(id):
    a = q("SELECT room_id FROM Admission WHERE admission_id=%s AND discharge_date IS NULL", (id,))
    if a:
        transaction([("UPDATE Admission SET discharge_date=CURDATE() WHERE admission_id=%s", (id,)),
                     ("UPDATE Room SET status='Available' WHERE room_id=%s", (a[0]["room_id"],))])
        flash("Patient discharged. Room is available again.")
    return redirect(url_for("lst", key="admissions"))


@app.route("/<key>/export.csv")
def export(key):
    rows = q(get_t(key)["sql"])
    out = io.StringIO()
    if rows:
        w = csv.writer(out)
        w.writerow(rows[0].keys())
        for r in rows:
            w.writerow(r.values())
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={key}.csv"})


def ensure_db():
    cfg = {k: v for k, v in DB.items() if k != "database"}
    try:
        con = mysql.connector.connect(**cfg)
    except mysql.connector.Error as e:
        print(f"\n[!] Cannot connect to MySQL: {e.errno} {e.msg}")
        print("    Check DB environment variables and that MySQL is running.\n")
        return
    cur = con.cursor()
    cur.execute("SHOW DATABASES LIKE 'hospital_db'")
    if not cur.fetchall():
        print("hospital_db not found. Creating it from database.sql ...")
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.sql")
        script = "\n".join(l for l in open(path, encoding="utf-8").read().splitlines() if not l.strip().startswith("--"))
        for stmt in (s.strip() for s in script.split(";")):
            if stmt:
                cur.execute(stmt)
        con.commit()
    cur.execute("USE hospital_db")
    cur.execute("CREATE TABLE IF NOT EXISTS Users (user_id INT AUTO_INCREMENT PRIMARY KEY, "
                "username VARCHAR(30) UNIQUE NOT NULL, password_hash VARCHAR(255) NOT NULL, role VARCHAR(20) NOT NULL)")
    cur.execute("SELECT COUNT(*) FROM Users")
    if cur.fetchone()[0] == 0:
        for u, p, r in [("admin", "admin123", "admin"), ("staff", "staff123", "staff")]:
            cur.execute("INSERT INTO Users (username, password_hash, role) VALUES (%s, %s, %s)",
                        (u, generate_password_hash(p), r))
    con.commit()
    print("Connected to MySQL. Database hospital_db is ready.")
    print("Open http://127.0.0.1:5000 in your browser.\n")
    con.close()


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        ensure_db()
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
