from db_manager import db_connection, hash_password, initial_admin_password


# ===================== CREATE DATABASE =====================

def create_database():

    with db_connection() as conn:
        cursor = conn.cursor()

        print("🔄 Creating/Checking Database Tables...")

        # ---------------- STUDENTS ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                enrollment TEXT PRIMARY KEY,
                name TEXT NOT NULL
            )
        ''')

        # ---------------- ATTENDANCE ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                enrollment TEXT NOT NULL,
                name TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                UNIQUE(enrollment, date)
            )
        ''')

        # ---------------- CREDENTIALS ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS credentials (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE,
                password TEXT NOT NULL
            )
        ''')

        # ---------------- LEAVES ----------------
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS leaves (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                enrollment TEXT NOT NULL,
                leave_date TEXT NOT NULL,
                reason TEXT,
                approved INTEGER DEFAULT 1,
                UNIQUE(enrollment, leave_date)
            )
        ''')

        # ---------------- DEFAULT ADMIN ----------------
        cursor.execute("SELECT COUNT(*) FROM credentials")
        if cursor.fetchone()[0] == 0:
            password, generated = initial_admin_password()
            cursor.execute(
                "INSERT INTO credentials (username, password) VALUES (?, ?)",
                ("admin", hash_password(password))
            )
            if generated:
                print("✅ Admin created | user: admin")
                print(f"🔐 One-time generated password: {password}")
                print("   Save it now and change it after first login.")
            else:
                print("✅ Admin created from ATTENDANCE_ADMIN_PASSWORD")

    print("✅ Database ready (PRODUCTION CLEAN VERSION)")