' 05_database.bas — SQLite CRUD
DB.OPEN("patients_demo.db")

DB.EXECUTE("DROP TABLE IF EXISTS patients")
DB.EXECUTE("CREATE TABLE patients (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
DB.EXECUTE("INSERT INTO patients(name, age) VALUES (?, ?)", ["Amit", 25])
DB.EXECUTE("INSERT INTO patients(name, age) VALUES (?, ?)", ["Meera", 17])
DB.EXECUTE("INSERT INTO patients(name, age) VALUES (?, ?)", ["Jagdish", 45])

DIM rows AS LIST = DB.QUERY("SELECT * FROM patients")
FOR EACH r IN rows
    PRINT r.name + " is " + r.age
NEXT

DIM adults AS LIST = DB.QUERY("SELECT * FROM patients WHERE age >= ?", [18])
PRINT "Adults: " + adults.COUNT

DB.BACKUP("patients_demo.db", "patients_backup.db")
DB.CLOSE()

FILE.DELETE("patients_demo.db")
FILE.DELETE("patients_backup.db")
PRINT "Database demo done"
