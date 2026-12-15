' PatientManager.bas — complete application: GUI + SQLite + table view
DIM app_title AS STRING = "Patient Manager"
DIM patients AS LIST = []
DIM patient_name AS STRING = ""
DIM patient_age AS INT = 0
DIM search_text AS STRING = ""
DIM status_text AS STRING = "Ready."
DIM db_file AS STRING = SYSTEM.APPDIR() + "/patients.db"
DIM selected_patient AS DICT = NULL

DB.OPEN(db_file)
DB.EXECUTE("CREATE TABLE IF NOT EXISTS patients (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
LOAD_PATIENTS()

WINDOW Main
    TITLE app_title
    SIZE 640, 480

    LAYOUT VERTICAL
        HEADING "Patient Registration"

        TEXTBOX patient_name
            EXPAND TRUE
            LABEL "Patient Name"
            PLACEHOLDER "Enter name"
        END TEXTBOX

        NUMBERBOX patient_age
            EXPAND TRUE
            LABEL "Age"
            MIN 0
            MAX 120
        END NUMBERBOX

        ROW
            BUTTON "Save"
                ONCLICK SAVE_PATIENT()
            END BUTTON
            BUTTON "Delete Selected"
                ONCLICK DELETE_PATIENT()
            END BUTTON
            BUTTON "Refresh"
                ONCLICK LOAD_PATIENTS()
            END BUTTON
        END ROW

        TABLEVIEW patients
            SEL selected_patient
        END TABLEVIEW

        LABEL status_text
    END LAYOUT
END WINDOW

SUB LOAD_PATIENTS()
    patients = DB.QUERY("SELECT id, name, age FROM patients ORDER BY name")
    status_text = patients.COUNT + " patient(s)."
END SUB

SUB SAVE_PATIENT()
    IF patient_name = "" THEN
        GUI.ALERT("Please enter a patient name.")
        RETURN
    END IF
    DB.EXECUTE("INSERT INTO patients(name, age) VALUES (?, ?)", [patient_name, patient_age])
    patient_name = ""
    patient_age = 0
    LOAD_PATIENTS()
END SUB

SUB DELETE_PATIENT()
    IF selected_patient = NULL THEN
        GUI.ALERT("Select a patient row first.")
        RETURN
    END IF
    DB.EXECUTE("DELETE FROM patients WHERE id = ?", [selected_patient.id])
    selected_patient = NULL
    LOAD_PATIENTS()
END SUB

SUB ON_EXIT()
    DB.CLOSE()
    GUI.QUIT()
END SUB
