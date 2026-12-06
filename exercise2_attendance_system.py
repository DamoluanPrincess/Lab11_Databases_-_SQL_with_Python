"""
Additional Exercise 2: Attendance Recording System (CLI)
"""
import sqlite3

DB_FILE = "attendance.db"


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def setup_database(conn):
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL UNIQUE
    );
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        att_date TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('Present', 'Absent')),
        UNIQUE (student_id, att_date),
        FOREIGN KEY (student_id) REFERENCES students(id)
    );
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        names = ["Anna Reyes", "Mika Santos", "Princess Nicole Damoluan",
                 "Jose Rizal", "Maria Clara Delos Santos"]
        cur.executemany("INSERT INTO students (full_name) VALUES (?)", [(n,) for n in names])
        conn.commit()


def find_student(conn, text):
    """Find a student by ID (digits) or by exact name (case-insensitive)."""
    text = text.strip()
    if text.isdigit():
        return conn.execute("SELECT id, full_name FROM students WHERE id = ?",
                            (int(text),)).fetchone()
    return conn.execute("SELECT id, full_name FROM students WHERE LOWER(full_name) = LOWER(?)",
                        (text,)).fetchone()


def normalize_date(conn, text):
    """Use SQLite DATE() to validate/normalize. Blank = today. Returns None if invalid."""
    text = text.strip()
    if text == "":
        return conn.execute("SELECT DATE('now', 'localtime')").fetchone()[0]
    return conn.execute("SELECT DATE(?)", (text,)).fetchone()[0]


def show_students(conn):
    print("\nStudents:")
    for sid, name in conn.execute("SELECT id, full_name FROM students ORDER BY id"):
        print(f"  [{sid}] {name}")


def mark_attendance(conn):
    show_students(conn)
    student = find_student(conn, input("Enter student name or ID: "))
    if student is None:
        print("  Student not found.")
        return

    att_date = normalize_date(conn, input("Enter date (YYYY-MM-DD, blank = today): "))
    if att_date is None:
        print("  Invalid date. Use the format YYYY-MM-DD.")
        return

    status_in = input("Status - (P)resent or (A)bsent: ").strip().lower()
    if status_in in ("p", "present"):
        status = "Present"
    elif status_in in ("a", "absent"):
        status = "Absent"
    else:
        print("  Invalid status. Enter P or A.")
        return

    existing = conn.execute(
        "SELECT status FROM attendance WHERE student_id = ? AND att_date = ?",
        (student[0], att_date)).fetchone()
    if existing:
        conn.execute("UPDATE attendance SET status = ? WHERE student_id = ? AND att_date = ?",
                     (status, student[0], att_date))
        print(f"  Record updated: {student[1]} on {att_date} changed from {existing[0]} to {status}.")
    else:
        conn.execute("INSERT INTO attendance (student_id, att_date, status) VALUES (?, ?, ?)",
                     (student[0], att_date, status))
        print(f"  Recorded: {student[1]} - {att_date} - {status}")
    conn.commit()


def view_by_student(conn):
    show_students(conn)
    student = find_student(conn, input("Enter student name or ID: "))
    if student is None:
        print("  Student not found.")
        return
    rows = conn.execute("""
        SELECT att_date, status FROM attendance
        WHERE student_id = ? ORDER BY att_date
    """, (student[0],)).fetchall()
    print(f"\nAttendance of {student[1]}:")
    if not rows:
        print("  (no records yet)")
    for d, s in rows:
        print(f"  {d}  {s}")


def view_by_date(conn):
    att_date = normalize_date(conn, input("Enter date (YYYY-MM-DD, blank = today): "))
    if att_date is None:
        print("  Invalid date. Use the format YYYY-MM-DD.")
        return
    rows = conn.execute("""
        SELECT s.full_name, a.status
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE DATE(a.att_date) = DATE(?)
        ORDER BY s.full_name
    """, (att_date,)).fetchall()
    print(f"\nAttendance on {att_date}:")
    if not rows:
        print("  (no records for this date)")
    for name, status in rows:
        print(f"  {name:<28}{status}")


def summary(conn):
    rows = conn.execute("""
        SELECT s.full_name,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present,
               SUM(CASE WHEN a.status = 'Absent'  THEN 1 ELSE 0 END) AS absent
        FROM students s
        LEFT JOIN attendance a ON a.student_id = s.id
        GROUP BY s.id
        ORDER BY s.full_name
    """).fetchall()
    print("\nAttendance Summary:")
    print(f"  {'Student':<28}{'Present':>8}{'Absent':>8}")
    for name, p, a in rows:
        print(f"  {name:<28}{(p or 0):>8}{(a or 0):>8}")


def add_student(conn):
    name = input("Enter new student full name: ").strip()
    if not name:
        print("  Name cannot be empty.")
        return
    try:
        conn.execute("INSERT INTO students (full_name) VALUES (?)", (name,))
        conn.commit()
        print(f"  Student '{name}' added.")
    except sqlite3.IntegrityError:
        print(f"  WARNING: '{name}' already exists.")


def main():
    conn = get_connection()
    setup_database(conn)

    while True:
        print("\n===== ATTENDANCE RECORDING SYSTEM =====")
        print("1. Mark attendance")
        print("2. View attendance of a student")
        print("3. View attendance on a date")
        print("4. Attendance summary")
        print("5. Add a new student")
        print("6. Exit")
        choice = input("Choose an option (1-6): ").strip()

        if choice == "1":
            mark_attendance(conn)
        elif choice == "2":
            view_by_student(conn)
        elif choice == "3":
            view_by_date(conn)
        elif choice == "4":
            summary(conn)
        elif choice == "5":
            add_student(conn)
        elif choice == "6":
            print("Goodbye!")
            break
        else:
            print("  Invalid choice. Please enter 1 to 6.")

    conn.close()


if __name__ == "__main__":
    main()