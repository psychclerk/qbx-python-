' =============================================================
' timesheet.bas — Professional Timesheet App for QBX
'
' Features:
'   - Start/stop activity timer (category + title)
'   - Today view with day navigation (Prev / Next / Today)
'   - SQLite storage (timesheet_pro.db next to this script)
'   - Category filter dropdown
'   - Live status line with daily total
'
' Run:  python -m qbx bas_examples/timesheet.bas
' =============================================================

DIM DB_PATH AS STRING = SYSTEM.APPDIR() + "/timesheet_pro.db"
DIM current_view_date AS STRING = DATE.TODAY()
DIM active_start AS STRING = ""
DIM active_title AS STRING = ""
DIM active_cat AS STRING = ""
DIM timer_running AS BOOL = FALSE
DIM entries AS LIST = []
DIM total_mins AS INT = 0
DIM status_msg AS STRING = "No active task"
DIM cat_choice AS STRING = ""
DIM task_title AS STRING = ""

' ---- helpers -------------------------------------------------

FUNCTION ESCAPE_S(t AS STRING) AS STRING
    RETURN REPLACE(t, "'", "''")
END FUNCTION

FUNCTION HHMM(mins AS INT) AS STRING
    DIM h AS INT = TOINT(mins / 60)
    DIM m AS INT = mins - (h * 60)
    DIM hs AS STRING = TOSTRING(h)
    DIM ms AS STRING = TOSTRING(m)
    IF h < 10 THEN hs = "0" + hs
    IF m < 10 THEN ms = "0" + ms
    RETURN hs + ":" + ms
END FUNCTION

FUNCTION TO_SECS(ts AS STRING) AS INT
    DIM parts AS LIST = SPLIT(ts, " ")
    IF parts.COUNT < 2 THEN RETURN 0
    DIM hms AS LIST = SPLIT(parts[1], ":")
    RETURN (TOINT(hms[0]) * 3600) + (TOINT(hms[1]) * 60) + TOINT(hms[2])
END FUNCTION

FUNCTION CALC_DURATION(t1 AS STRING, t2 AS STRING) AS STRING
    DIM s AS INT = TO_SECS(t2) - TO_SECS(t1)
    IF s < 0 THEN s = 0
    DIM h AS INT = TOINT(s / 3600)
    DIM m AS INT = TOINT((s - (h * 3600)) / 60)
    DIM sec AS INT = s - (h * 3600) - (m * 60)
    DIM hs AS STRING = TOSTRING(h)
    DIM ms AS STRING = TOSTRING(m)
    DIM ss AS STRING = TOSTRING(sec)
    IF h < 10 THEN hs = "0" + hs
    IF m < 10 THEN ms = "0" + ms
    IF sec < 10 THEN ss = "0" + ss
    RETURN hs + ":" + ms + ":" + ss
END FUNCTION

' ---- DB operations -------------------------------------------

SUB INIT_DB()
    DB.OPEN(DB_PATH)
    DB.EXECUTE("CREATE TABLE IF NOT EXISTS timesheet (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, category TEXT, start_time TEXT, end_time TEXT, duration_mins TEXT, notes TEXT, entry_date TEXT)")
    DB.EXECUTE("CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, color TEXT DEFAULT '#3498db', is_active INTEGER DEFAULT 1)")
    DIM c AS LIST = DB.QUERY("SELECT COUNT(*) AS c FROM categories")
    IF c[0]["c"] = 0 THEN
        DB.EXECUTE("INSERT INTO categories (name, color) VALUES ('Patient Care', '#e74c3c'), ('UG Teaching (Clinic)', '#3498db'), ('Research', '#9b59b6'), ('Admin Work', '#34495e'), ('Miscellaneous', '#95a5a6')")
    END IF
END SUB

SUB LOAD_ENTRIES()
    entries = DB.QUERY("SELECT id, title, category, start_time, end_time, duration_mins, notes FROM timesheet WHERE entry_date = '" + ESCAPE_S(current_view_date) + "' ORDER BY start_time ASC")
    total_mins = 0
    FOR EACH e IN entries
        total_mins = total_mins + PARSE_MINS(e["duration_mins"])
    NEXT
    status_msg = HHMM(total_mins) + " logged on " + current_view_date
END SUB

' ---- timer events --------------------------------------------

SUB DO_START()
    IF TRIM(active_title) = "" THEN
        status_msg = "Enter a task title first"
        RETURN
    END IF
    IF timer_running THEN
        status_msg = "Timer already running"
        RETURN
    END IF
    active_start = DATE.NOW() + " " + DATE.TIME()
    timer_running = TRUE
    status_msg = "RUNNING: " + active_cat + " - " + active_title
END SUB

SUB DO_STOP()
    IF NOT timer_running THEN
        status_msg = "No active timer to stop"
        RETURN
    END IF
    DIM end_ts AS STRING = DATE.NOW() + " " + DATE.TIME()
    DIM dur AS STRING = CALC_DURATION(active_start, end_ts)
    DB.EXECUTE("INSERT INTO timesheet (title, category, start_time, end_time, duration_mins, notes, entry_date) VALUES ('" + ESCAPE_S(active_title) + "', '" + ESCAPE_S(active_cat) + "', '" + ESCAPE_S(active_start) + "', '" + ESCAPE_S(end_ts) + "', '" + ESCAPE_S(dur) + "', '', '" + ESCAPE_S(current_view_date) + "')")
    timer_running = FALSE
    status_msg = "Saved: " + active_title + " (" + dur + ")"
    LOAD_ENTRIES()
END SUB

' ---- day navigation events ------------------------------------

SUB DO_PREV_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, -1)
    LOAD_ENTRIES()
END SUB

SUB DO_NEXT_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, 1)
    LOAD_ENTRIES()
END SUB

SUB DO_TODAY()
    current_view_date = DATE.TODAY()
    LOAD_ENTRIES()
END SUB

' =============================================================
' UI
' =============================================================

WINDOW Timesheet
    TITLE "QBX Timesheet Pro"
    SIZE 1100, 720

    LAYOUT VERTICAL
        ROW
            TEXTBOX task_title
                LABEL "Task Title"
                EXPAND TRUE
                PLACEHOLDER "What are you working on?"
            END TEXTBOX
            DROPDOWN cat_choice
                ITEMS ["Patient Care", "UG Teaching (Clinic)", "Research", "Admin Work", "Miscellaneous"]
            END DROPDOWN
            BUTTON "Start Timer"
                ONCLICK DO_START()
            END BUTTON
            BUTTON "Stop"
                ONCLICK DO_STOP()
            END BUTTON
        END ROW

        LISTVIEW entries
            LABEL "Entries for viewed date"
            EXPAND TRUE
        END LISTVIEW

        ROW
            BUTTON "Previous Day"
                ONCLICK DO_PREV_DAY()
            END BUTTON
            BUTTON "Next Day"
                ONCLICK DO_NEXT_DAY()
            END BUTTON
            BUTTON "Today"
                ONCLICK DO_TODAY()
            END BUTTON
        END ROW
    END LAYOUT
END WINDOW

INIT_DB()
LOAD_ENTRIES()
