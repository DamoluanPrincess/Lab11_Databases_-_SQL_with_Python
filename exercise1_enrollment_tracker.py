"""
Additional Exercise 1: Course Enrollment Tracker (CLI)
Many-to-many relationship using a junction table (enrollments).
Run:  py exercise1_enrollment_tracker.py
"""
import sqlite3

DB_FILE = "enrollment.db"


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
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS enrollments (
        student_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        PRIMARY KEY (student_id, course_id),
        FOREIGN KEY (student_id) REFERENCES students(id),
        FOREIGN KEY (course_id) REFERENCES courses(id)
    );
    """)
    conn.commit()

    # Seed data only once (10 students, 5 courses, 18 enrollments)
    cur.execute("SELECT COUNT(*) FROM students")
    if cur.fetchone()[0] == 0:
        students = [
            "Anna Reyes", "Mika Santos", "Princess Nicole Damoluan", "Jose Rizal",
            "Maria Clara Delos Santos", "Ben Tan", "Carlos Dela Cruz", "Liza Soberano",
            "Juan Luna", "Andres Bonifacio",
        ]
        courses = [
            ("COMPROG1", "Computer Programming 1"),
            ("MATH1", "Calculus 1"),
            ("PHYS1", "Physics for Engineers"),
            ("CIRC1", "Circuit Theory 1"),
            ("TECHCOM", "Technical Communication"),
        ]
        enrollments = [
            (1, 1), (1, 2), (1, 4),
            (2, 1), (2, 3),
            (3, 1), (3, 2), (3, 5),
            (4, 2), (4, 3),
            (5, 1), (5, 5),
            (6, 4), (7, 1), (8, 2),
            (9, 3), (10, 5), (10, 1),
        ]
        cur.executemany("INSERT INTO students (full_name) VALUES (?)", [(s,) for s in students])
        cur.executemany("INSERT INTO courses (code, title) VALUES (?, ?)", courses)
        cur.executemany("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)", enrollments)
        conn.commit()


def ask_int(prompt):
    while True:
        raw = input(prompt).strip()
        if raw.isdigit():
            return int(raw)
        print("  Please enter a valid number.")


def show_students(conn):
    print("\nStudents:")
    for sid, name in conn.execute("SELECT id, full_name FROM students ORDER BY id"):
        print(f"  [{sid}] {name}")


def show_courses(conn):
    print("\nCourses:")
    for cid, code, title in conn.execute("SELECT id, code, title FROM courses ORDER BY id"):
        print(f"  [{cid}] {code} - {title}")


def register_student(conn):
    name = input("Enter student full name: ").strip()
    if not name:
        print("  Name cannot be empty.")
        return
    try:
        conn.execute("INSERT INTO students (full_name) VALUES (?)", (name,))
        conn.commit()
        print(f"  Student '{name}' registered.")
    except sqlite3.IntegrityError:
        print(f"  WARNING: '{name}' is already registered.")


def enroll_student(conn):
    show_students(conn)
    student_id = ask_int("Enter student ID: ")
    if conn.execute("SELECT 1 FROM students WHERE id = ?", (student_id,)).fetchone() is None:
        print("  Student ID not found.")
        return

    show_courses(conn)
    course_id = ask_int("Enter course ID: ")
    if conn.execute("SELECT 1 FROM courses WHERE id = ?", (course_id,)).fetchone() is None:
        print("  Course ID not found.")
        return

    # Duplicate check
    exists = conn.execute(
        "SELECT 1 FROM enrollments WHERE student_id = ? AND course_id = ?",
        (student_id, course_id)).fetchone()
    if exists:
        print("  WARNING: Duplicate enrollment! This student is already enrolled in that course.")
        return

    conn.execute("INSERT INTO enrollments (student_id, course_id) VALUES (?, ?)",
                 (student_id, course_id))
    conn.commit()
    print("  Enrollment successful.")


def courses_of_student(conn):
    show_students(conn)
    student_id = ask_int("Enter student ID: ")
    row = conn.execute("SELECT full_name FROM students WHERE id = ?", (student_id,)).fetchone()
    if row is None:
        print("  Student ID not found.")
        return
    rows = conn.execute("""
        SELECT c.code, c.title
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        WHERE e.student_id = ?
        ORDER BY c.code
    """, (student_id,)).fetchall()
    print(f"\nCourses of {row[0]}:")
    if not rows:
        print("  (not enrolled in any course)")
    for code, title in rows:
        print(f"  - {code}: {title}")


def students_in_course(conn):
    show_courses(conn)
    course_id = ask_int("Enter course ID: ")
    row = conn.execute("SELECT code, title FROM courses WHERE id = ?", (course_id,)).fetchone()
    if row is None:
        print("  Course ID not found.")
        return
    rows = conn.execute("""
        SELECT s.full_name
        FROM enrollments e
        JOIN students s ON e.student_id = s.id
        WHERE e.course_id = ?
        ORDER BY s.full_name
    """, (course_id,)).fetchall()
    print(f"\nStudents enrolled in {row[0]} ({row[1]}):")
    if not rows:
        print("  (no students enrolled)")
    for (name,) in rows:
        print(f"  - {name}")


def main():
    conn = get_connection()
    setup_database(conn)

    while True:
        print("\n===== COURSE ENROLLMENT TRACKER =====")
        print("1. Register a new student")
        print("2. Enroll a student in a course")
        print("3. List all courses of a student")
        print("4. List all students in a course")
        print("5. Exit")
        choice = input("Choose an option (1-5): ").strip()

        if choice == "1":
            register_student(conn)
        elif choice == "2":
            enroll_student(conn)
        elif choice == "3":
            courses_of_student(conn)
        elif choice == "4":
            students_in_course(conn)
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("  Invalid choice. Please enter 1 to 5.")

    conn.close()


if __name__ == "__main__":
    main()