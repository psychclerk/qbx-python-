' =============================================================
' QBX TodoApp — a professional task manager written in QBX
'
' Modules (sections in this file):
'   STORAGE  — JSON load/save of the task store
'   LOGIC    — pure helpers: counts, next id, view filter
'   EVENTS   — GUI event handlers (add, toggle, delete, filter)
'
' Run:  python -m qbx todoapp/main.bas
' =============================================================

DIM DATA_FILE AS STRING = "todo_data.json"
DIM tasks AS LIST = []
DIM view AS LIST = []
DIM filter_mode AS STRING = "ALL"
DIM sel AS DICT = NULL
DIM new_title AS STRING = ""
DIM new_pri AS STRING = "NORM"
DIM app_status AS STRING = "Ready"

' ---------------- module: STORAGE ----------------------------

SUB STORAGE_LOAD()
    TRY
        DIM raw AS STRING = FILE.READ(DATA_FILE)
        IF TRIM(raw) != "" THEN
            tasks = JSON.PARSE(raw)
        END IF
    CATCH e
        tasks = []
    END TRY
END SUB

SUB STORAGE_SAVE()
    FILE.WRITE(DATA_FILE, JSON.STRINGIFY(tasks))
END SUB

' ---------------- module: LOGIC ------------------------------

FUNCTION COUNT_OPEN() AS INT
    DIM n AS INT = 0
    FOR EACH t IN tasks
        IF t.done = FALSE THEN n = n + 1
    NEXT
    RETURN n
END FUNCTION

FUNCTION NEXT_ID() AS INT
    DIM mx AS INT = 0
    FOR EACH t IN tasks
        IF t.id > mx THEN mx = t.id
    NEXT
    RETURN mx + 1
END FUNCTION

FUNCTION FIND_TASK(i AS INT) AS DICT
    FOR EACH t IN tasks
        IF t.id = i THEN RETURN t
    NEXT
    RETURN NULL
END FUNCTION

SUB REFRESH_VIEW()
    IF filter_mode = "OPEN" THEN
        DIM open_rows AS LIST = []
        FOR EACH t IN tasks
            IF t.done = FALSE THEN open_rows.ADD(t)
        NEXT
        view = open_rows
    ELSEIF filter_mode = "DONE" THEN
        DIM done_rows AS LIST = []
        FOR EACH t IN tasks
            IF t.done = TRUE THEN done_rows.ADD(t)
        NEXT
        view = done_rows
    ELSE
        view = tasks
    END IF
    app_status = TOSTRING(COUNT_OPEN()) + " open, " + TOSTRING(COUNT_DONE()) + " done"
END SUB

' ---------------- module: UI EVENTS --------------------------

SUB DO_ADD()
    IF TRIM(new_title) = "" THEN
        GUI.ALERT("Enter a task title first.")
        RETURN
    END IF
    DIM t AS DICT = {"id": NEXT_ID(), "title": TRIM(new_title), "done": FALSE, "pri": new_pri, "due": ""}
    tasks.ADD(t)
    new_title = ""
    STORAGE_SAVE()
    REFRESH_VIEW()
END SUB

SUB DO_TOGGLE_DONE()
    IF sel = NULL THEN
        GUI.ALERT("Select a task first.")
        RETURN
    END IF
    sel.done = NOT sel.done
    STORAGE_SAVE()
    REFRESH_VIEW()
END SUB

SUB DO_DELETE()
    IF sel = NULL THEN
        GUI.ALERT("Select a task first.")
        RETURN
    END IF
    DIM i AS INT = 0
    FOR EACH t IN tasks
        IF t.id = sel.id THEN
            tasks.REMOVE(i)
            EXIT FOR
        END IF
        i = i + 1
    NEXT
    STORAGE_SAVE()
    REFRESH_VIEW()
END SUB

SUB DO_CLEAR_DONE()
    DIM keep AS LIST = []
    FOR EACH t IN tasks
        IF t.done = FALSE THEN keep.ADD(t)
    NEXT
    tasks = keep
    STORAGE_SAVE()
    REFRESH_VIEW()
END SUB

' ---------------- GUI ----------------------------------------

WINDOW TodoApp
    TITLE "QBX TodoApp"
    SIZE 640, 480

    LAYOUT VERTICAL
        ROW
            TEXTBOX new_title
                LABEL "New Task"
                EXPAND TRUE
            END TEXTBOX
            DROPDOWN new_pri
                ITEMS ["HIGH", "NORM", "LOW"]
            END DROPDOWN
            BUTTON "Add"
                ONCLICK DO_ADD()
            END BUTTON
        END ROW
        LISTVIEW tasks
            LABEL "Tasks"
            EXPAND TRUE
        END LISTVIEW
        ROW
            BUTTON "Done"
                ONCLICK DO_TOGGLE_DONE()
            END BUTTON
            BUTTON "Delete"
                ONCLICK DO_DELETE()
            END BUTTON
        END ROW
    END LAYOUT
END WINDOW

STORAGE_LOAD()
REFRESH_VIEW()
