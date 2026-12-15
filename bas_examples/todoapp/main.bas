' =============================================================
' QBX TodoApp — main entry point
'
' This app is split across module files, spliced in at parse
' time by INCLUDE:
'   storage.bas — JSON load/save of the task store
'   logic.bas   — pure helpers (counts, next id, find)
'   ui.bas      — the task window and its event handlers
'
' Run:  python -m qbx todoapp/main.bas
' =============================================================

DIM DATA_FILE AS STRING = SYSTEM.APPDIR() + "/todo_data.json"
DIM tasks AS LIST = []
DIM view AS LIST = []
DIM filter_mode AS STRING = "ALL"
DIM sel AS DICT = NULL
DIM new_title AS STRING = ""
DIM new_pri AS STRING = "NORM"
DIM app_status AS STRING = "Ready"

INCLUDE "storage.bas"
INCLUDE "logic.bas"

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

INCLUDE "ui.bas"

STORAGE_LOAD()
REFRESH_VIEW()
