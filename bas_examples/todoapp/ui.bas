' =============================================================
' todoapp/ui.bas — the task list window and its event handlers
' =============================================================

' ---- UI event handlers -------------------------------------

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

' ---- GUI ----------------------------------------------------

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
        LISTVIEW view
            LABEL "Tasks"
            SEL sel
            EXPAND TRUE
        END LISTVIEW
        ROW
            BUTTON "Toggle Done"
                ONCLICK DO_TOGGLE_DONE()
            END BUTTON
            BUTTON "Delete"
                ONCLICK DO_DELETE()
            END BUTTON
            BUTTON "Clear Done"
                ONCLICK DO_CLEAR_DONE()
            END BUTTON
        END ROW
    END LAYOUT
END WINDOW
