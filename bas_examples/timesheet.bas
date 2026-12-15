' =============================================================
' timesheet.bas — Professional Timesheet App for QBX
' Full port of the AnikaLang "Professional Timesheet v4.3"
'
' Tabs:  Timer | Week | History | Reports | Settings
' Storage: SQLite (timesheet_pro.db next to this script)
' Run:  python -m qbx bas_examples/timesheet.bas
' =============================================================

' -------------------------------------------------------------
' GLOBAL STATE
' -------------------------------------------------------------
DIM DB_PATH AS STRING = SYSTEM.APPDIR() + "/timesheet_pro.db"

' active timer state
DIM active_start_ts AS STRING = ""
DIM active_category AS STRING = ""
DIM active_title_txt AS STRING = ""
DIM timer_running AS BOOL = FALSE
DIM timer_label AS STRING = "  No Active Task"
DIM timer_cat AS STRING = ""

' viewed day for the Timer tab
DIM current_view_date AS STRING = DATE.TODAY()
DIM day_label AS STRING = "  Today: " + DATE.TODAY()
DIM today_total AS STRING = "  Total: 00:00:00"

' listview row sources (LIST of DICT from DB.QUERY)
DIM today_rows AS LIST = []
DIM hist_rows AS LIST = []
DIM cat_rows AS LIST = []
DIM report_rows AS LIST = []

' dropdown items for category pickers
DIM cat_names AS LIST = ["Miscellaneous"]

' history tab filters
DIM hist_from AS STRING = DATE.TODAY()
DIM hist_to AS STRING = DATE.TODAY()
DIM hist_search AS STRING = ""

' report tab range
DIM rep_from AS STRING = DATE.TODAY()
DIM rep_to AS STRING = DATE.TODAY()

' HTML report content (rendered by HTMLVIEW on the Reports tab)
DIM report_html AS STRING = "<html><body><h3>Timesheet Report</h3><p>Press Generate to build a report.</p></body></html>"

' entry form state (bound to the EntryEditor dialog widgets)
DIM edit_id AS INT = -1
DIM f_date AS STRING = ""
DIM f_cat AS STRING = ""
DIM f_title AS STRING = ""
DIM f_start AS STRING = ""
DIM f_end AS STRING = ""
DIM f_notes AS STRING = ""

' category form state (bound to the CategoryDialog widgets)
DIM new_cat_name AS STRING = ""
DIM new_cat_color AS STRING = "#3498db"

' -------------------------------------------------------------
' HELPERS
' -------------------------------------------------------------

' pad to two digits: 7 -> "07"
FUNCTION PAD2(n AS INT) AS STRING
    IF n < 10 THEN
        RETURN "0" + TOSTRING(n)
    END IF
    RETURN TOSTRING(n)
END FUNCTION

' "HH:MM:SS" zero-padded from total minutes
FUNCTION HMS(mins AS INT) AS STRING
    DIM h AS INT = TOINT(mins / 60)
    DIM m AS INT = mins - (h * 60)
    RETURN PAD2(h) + ":" + PAD2(m) + ":00"
END FUNCTION

' seconds since midnight from "HH:MM:SS", "HH:MM" or a full timestamp
FUNCTION TO_SECS(ts AS STRING) AS INT
    DIM t AS STRING = ts
    IF CONTAINS(t, " ") THEN
        DIM pp AS LIST = SPLIT(t, " ")
        t = pp[pp.COUNT - 1]
    END IF
    DIM p AS LIST = SPLIT(t, ":")
    IF p.COUNT < 2 THEN RETURN 0
    DIM s AS INT = 0
    IF p.COUNT > 2 THEN s = TOINT(p[2])
    RETURN (TOINT(p[0]) * 3600) + (TOINT(p[1]) * 60) + s
END FUNCTION

' duration between two timestamps as "HH:MM:SS"
FUNCTION CALC_DURATION(t1 AS STRING, t2 AS STRING) AS STRING
    DIM s AS INT = TO_SECS(t2) - TO_SECS(t1)
    IF s < 0 THEN s = 0
    RETURN HMS(TOINT(s / 60))
END FUNCTION

' minutes from a duration value that is either "HH:MM:SS" or plain minutes
FUNCTION PARSE_DUR(d AS STRING) AS INT
    IF d == "" THEN RETURN 0
    IF CONTAINS(d, ":") THEN
        DIM p AS LIST = SPLIT(d, ":")
        RETURN (TOINT(p[0]) * 60) + TOINT(p[1])
    END IF
    RETURN TOINT(d)
END FUNCTION

FUNCTION GET_CAT_COLOR(name AS STRING) AS STRING
    DIM r AS LIST = DB.QUERY("SELECT color FROM categories WHERE name = '" + ESCAPE_S(name) + "'")
    IF r.COUNT > 0 THEN
        RETURN r[0]["color"]
    END IF
    RETURN "#95a5a6"
END FUNCTION

FUNCTION ESCAPE_S(t AS STRING) AS STRING
    RETURN REPLACE(t, "'", "''")
END FUNCTION

FUNCTION ESCAPE_HTML(t AS STRING) AS STRING
    DIM s AS STRING = t
    s = REPLACE(s, "&", "&amp;")
    s = REPLACE(s, "<", "&lt;")
    s = REPLACE(s, ">", "&gt;")
    RETURN s
END FUNCTION

FUNCTION ESCAPE_CSV(t AS STRING) AS STRING
    DIM s AS STRING = t
    s = REPLACE(s, "\"", "\"\"")
    IF CONTAINS(s, ",") OR CONTAINS(s, "\"") OR CONTAINS(s, "\n") THEN
        s = "\"" + s + "\""
    END IF
    RETURN s
END FUNCTION

' -------------------------------------------------------------
' DATABASE
' -------------------------------------------------------------

SUB INIT_DB()
    DB.OPEN(DB_PATH)
    DB.EXECUTE("CREATE TABLE IF NOT EXISTS timesheet (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, category TEXT, start_time TEXT, end_time TEXT, duration_mins TEXT, notes TEXT, entry_date TEXT, created_at TEXT DEFAULT (datetime('now','localtime')))")
    DB.EXECUTE("CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE NOT NULL, color TEXT DEFAULT '#3498db', is_active INTEGER DEFAULT 1)")
    DIM c AS LIST = DB.QUERY("SELECT COUNT(*) AS c FROM categories")
    IF c[0]["c"] = 0 THEN
        DB.EXECUTE("INSERT INTO categories (name, color) VALUES ('Patient Care', '#e74c3c'), ('UG Teaching (Clinic)', '#3498db'), ('UG Lecture', '#16a085'), ('PG Lecture', '#27ae60'), ('Physiotherapy Lecture', '#f39c12'), ('Other Lecture', '#d35400'), ('Research', '#9b59b6'), ('Admin Work', '#34495e'), ('Journal Work', '#8e44ad'), ('CME/Conference', '#1abc9c'), ('Miscellaneous', '#95a5a6')")
    END IF
END SUB

' -------------------------------------------------------------
' DATA LOADING
' -------------------------------------------------------------

SUB LOAD_CATS()
    cat_rows = DB.QUERY("SELECT id, name, color, is_active FROM categories ORDER BY name ASC")
    cat_names = []
    FOR EACH c IN cat_rows
        cat_names.ADD(c.name)
    NEXT
END SUB

SUB LOAD_TODAY()
    today_rows = DB.QUERY("SELECT id, title, category, start_time, end_time, duration_mins, notes FROM timesheet WHERE entry_date = '" + ESCAPE_S(current_view_date) + "' ORDER BY start_time ASC")
    DIM t AS INT = 0
    FOR EACH e IN today_rows
        t = t + PARSE_DUR(e["duration_mins"])
    NEXT
    today_total = "  Total for " + current_view_date + ": " + HMS(t) + "  (" + TOSTRING(today_rows.COUNT) + " entries)"
END SUB

SUB LOAD_WEEK()
    week_summary = ""
    DIM ws AS STRING = DATE.ADDDAYS(DATE.TODAY(), -6)
    DIM wtotal AS INT = 0
    DIM i AS INT = 0
    DIM names AS LIST = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    WHILE i < 7
        DIM d AS STRING = DATE.ADDDAYS(ws, i)
        DIM day_rows AS LIST = DB.QUERY("SELECT duration_mins FROM timesheet WHERE entry_date = '" + ESCAPE_S(d) + "'")
        DIM dt AS INT = 0
        FOR EACH r IN day_rows
            dt = dt + PARSE_DUR(r["duration_mins"])
        NEXT
        wtotal = wtotal + dt
        week_summary = week_summary + names[i] + " " + d + ": " + HMS(dt) + "   "
        i = i + 1
    WEND
    week_summary = week_summary + "||  WEEK TOTAL: " + HMS(wtotal)
END SUB

SUB LOAD_HISTORY()
    hist_rows = DB.QUERY("SELECT id, entry_date, title, category, start_time, end_time, duration_mins, notes FROM timesheet WHERE entry_date >= '" + ESCAPE_S(rep_from) + "' AND entry_date <= '" + ESCAPE_S(rep_to) + "' ORDER BY entry_date DESC, start_time ASC")
    DIM t AS INT = 0
    FOR EACH e IN hist_rows
        t = t + PARSE_DUR(e["duration_mins"])
    NEXT
    hist_total = "  " + TOSTRING(hist_rows.COUNT) + " entries, " + HMS(t)
END SUB

SUB LOAD_REPORT()
    DIM rows AS LIST = DB.QUERY("SELECT id, entry_date, title, category, start_time, end_time, duration_mins, notes FROM timesheet WHERE entry_date >= '" + ESCAPE_S(rep_from) + "' AND entry_date <= '" + ESCAPE_S(rep_to) + "' ORDER BY entry_date ASC, start_time ASC")
    report_rows = rows
    DIM t AS INT = 0
    FOR EACH e IN rows
        t = t + PARSE_DUR(e["duration_mins"])
    NEXT
    report_summary = "  Period " + rep_from + " to " + rep_to + ": " + TOSTRING(rows.COUNT) + " entries, " + HMS(t)
END SUB

' -------------------------------------------------------------
' TIMER
' -------------------------------------------------------------

SUB START_TIMER()
    IF timer_running THEN
        GUI.ALERT("A timer is already running. Stop it first.")
        RETURN
    END IF
    IF TRIM(active_title) = "" THEN
        GUI.ALERT("Enter a task title first.")
        RETURN
    END IF
    IF TRIM(active_cat) = "" THEN
        GUI.ALERT("Please select a category first.")
        RETURN
    END IF
    active_start_ts = DATE.NOW()
    timer_running = TRUE
    status_msg = "  RUNNING: " + active_cat + " - " + active_title
END SUB

SUB STOP_TIMER()
    IF NOT timer_running THEN
        GUI.ALERT("No active timer to stop.")
        RETURN
    END IF
    DIM end_ts AS STRING = DATE.NOW()
    DIM dur AS STRING = CALC_DURATION(active_start_ts, end_ts)
    DB.EXECUTE("INSERT INTO timesheet (title, category, start_time, end_time, duration_mins, notes, entry_date) VALUES (?, ?, ?, ?, ?, ?, ?)", [active_title, active_cat, active_start_ts, end_ts, dur, current_view_date])
    timer_running = FALSE
    active_start_ts = ""
    active_cat = ""
    active_title = ""
    status_msg = "  Saved: " + active_title + " (" + dur + ")"
    LOAD_TODAY()
END SUB

' -------------------------------------------------------------
' ENTRY CRUD
' -------------------------------------------------------------

SUB SAVE_ENTRY()
    IF TRIM(f_title) = "" OR TRIM(f_start) = "" OR TRIM(f_end) = "" THEN
        GUI.ALERT("Title, start and end times are required.")
        RETURN
    END IF
    DIM dur AS STRING = CALC_DURATION(f_start, f_end)
    IF edit_id = -1 THEN
        DB.EXECUTE("INSERT INTO timesheet (title, category, start_time, end_time, duration_mins, notes, entry_date) VALUES (?, ?, ?, ?, ?, ?, ?)", [f_title, f_cat, f_start, f_end, dur, f_notes, current_view_date])
    ELSE
        DB.EXECUTE("UPDATE timesheet SET title = ?, category = ?, start_time = ?, end_time = ?, duration_mins = ?, notes = ? WHERE id = " + TOSTRING(edit_id), [f_title, f_cat, f_start, f_end, dur, f_notes])
    END IF
    edit_id = -1
    LOAD_TODAY()
    LOAD_WEEK()
    LOAD_HISTORY()
    LOAD_REPORT()
    status_msg = "  Entry saved"
END SUB

SUB DELETE_SELECTED()
    IF sel_id = -1 THEN
        GUI.ALERT("Select an entry to delete.")
        RETURN
    END IF
    IF GUI.CONFIRM("Delete this entry?") THEN
        DB.EXECUTE("DELETE FROM timesheet WHERE id = " + TOSTRING(sel_id))
        sel_id = -1
        LOAD_TODAY()
        LOAD_WEEK()
        LOAD_HISTORY()
        LOAD_REPORT()
        status_msg = "  Entry deleted"
    END IF
END SUB

' -------------------------------------------------------------
' DAY NAVIGATION (Timer tab)
' -------------------------------------------------------------

SUB DO_PREV_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, -1)
    LOAD_TODAY()
END SUB

SUB DO_NEXT_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, 1)
    LOAD_TODAY()
END SUB

SUB DO_TODAY()
    current_view_date = DATE.TODAY()
    LOAD_TODAY()
END SUB

' -------------------------------------------------------------
' EXPORTS
' -------------------------------------------------------------

SUB EXPORT_CSV()
    DIM csv AS STRING = "Date,Category,Title,Start,End,Duration,Notes\n"
    FOR EACH e IN report_rows
        csv = csv + ESCAPE_CSV(e["entry_date"]) + ","
        csv = csv + ESCAPE_CSV(e["category"]) + ","
        csv = csv + ESCAPE_CSV(e["title"]) + ","
        csv = csv + ESCAPE_CSV(e["start_time"]) + ","
        csv = csv + ESCAPE_CSV(e["end_time"]) + ","
        csv = csv + ESCAPE_CSV(e["duration_mins"]) + ","
        csv = csv + ESCAPE_CSV(e["notes"]) + "\n"
    NEXT
    FILE.WRITE(SYSTEM.APPDIR() + "/timesheet_export.csv", csv)
    GUI.ALERT("CSV exported.")
END SUB

' -------------------------------------------------------------
' UI
' -------------------------------------------------------------

SUB DO_PREV_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, -1)
    LOAD_TODAY()
END SUB

SUB DO_NEXT_DAY()
    current_view_date = DATE.ADDDAYS(current_view_date, 1)
    LOAD_TODAY()
END SUB

SUB DO_TODAY()
    current_view_date = DATE.TODAY()
    LOAD_TODAY()
END SUB

FUNCTION WEEK_START(d AS STRING) AS STRING
    ' Zeller's congruence: h = 0 Sat, 1 Sun, 2 Mon ...
    DIM p AS LIST = SPLIT(d, "-")
    DIM y AS INT = TOINT(p[0])
    DIM m AS INT = TOINT(p[1])
    DIM q AS INT = TOINT(p[2])
    IF m < 3 THEN
        m = m + 12
        y = y - 1
    END IF
    DIM k AS INT = y - (TOINT(y / 100) * 100)
    DIM j AS INT = TOINT(y / 100)
    DIM h AS INT = (q + TOINT((13 * (m + 1)) / 5) + k + TOINT(k / 4) + TOINT(j / 4) + (5 * j))
    DIM wd AS INT = h - (TOINT(h / 7) * 7)
    DIM offset AS INT = wd - 2
    IF offset < 0 THEN offset = offset + 7
    RETURN DATE.ADDDAYS(d, -offset)
END FUNCTION

WINDOW Timesheet
    TITLE "Professional Timesheet v4.3 (QBX)"
    SIZE 1100, 720
    STATUSBAR status_msg

    TABCONTROL
        TAB "Today"
            LAYOUT VERTICAL
                ROW
                    TEXTBOX active_title
                        LABEL "Task Title"
                        EXPAND TRUE
                    END TEXTBOX
                    DROPDOWN active_cat
                        ITEMS ["Patient Care", "UG Teaching (Clinic)", "Research", "Admin Work", "Miscellaneous"]
                    END DROPDOWN
                    BUTTON "Start Timer"
                        ONCLICK START_TIMER()
                    END BUTTON
                    BUTTON "Stop"
                        ONCLICK STOP_TIMER()
                    END BUTTON
                END ROW
                LISTVIEW today_rows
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
        END TAB

        TAB "Week"
            LAYOUT VERTICAL
                LABEL week_summary
                    EXPAND TRUE
                END LABEL
            END LAYOUT
        END TAB

        TAB "History"
            LAYOUT VERTICAL
                ROW
                    BUTTON "Load"
                        ONCLICK LOAD_HISTORY()
                    END BUTTON
                END ROW
                LISTVIEW hist_rows
                    LABEL "All entries in selected range"
                    EXPAND TRUE
                END LISTVIEW
            END LAYOUT
        END TAB

        TAB "Reports"
            LAYOUT VERTICAL
                ROW
                    BUTTON "Generate"
                        ONCLICK LOAD_REPORT()
                    END BUTTON
                    BUTTON "Export CSV"
                        ONCLICK EXPORT_CSV()
                    END BUTTON
                END ROW
                LABEL report_summary
                    EXPAND TRUE
                END LABEL
            END LAYOUT
        END TAB

        TAB "Settings"
            LAYOUT VERTICAL
                LABEL "Category Management"
                    EXPAND TRUE
                END LABEL
            END LAYOUT
        END TAB
    END TABCONTROL
END WINDOW

INIT_DB()
LOAD_TODAY()
LOAD_WEEK()
LOAD_HISTORY()
LOAD_REPORT()
