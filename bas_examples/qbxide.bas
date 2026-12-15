' qbxide.bas — the QBX IDE, written in QBX itself.
' A code editor with syntax highlighting (CODEEDITOR), a console pane,
' and Run/Open/Save — using SYSTEM.RUN + SYSTEM.CAPTURE to execute code
' in a child interpreter.  Run it with:  python -m qbx bas_examples/qbxide.bas

DIM code AS STRING = "DIM name AS STRING = \"World\"\n\nFOR i = 1 TO 3\n    PRINT \"Hello {{name}} \" + i\nNEXT\n\nPRINT \"Done\"\n"
DIM console_text AS STRING = "QBX IDE ready.\n"
DIM status AS STRING = "untitled.bas"
DIM current_file AS STRING = ""
DIM func_search AS STRING = ""
DIM func_list AS STRING = ""
DIM func_items AS LIST = []
DIM func_lines AS DICT = {}
DIM code_line AS INT = 0

WINDOW IDE
    TITLE "QBX IDE"
    SIZE 980, 680
    STATUSBAR status

    MENUBAR
        MENU "File"
            MENUITEM "New"
                ONCLICK DO_NEW()
            END MENUITEM
            MENUITEM "Open..."
                ONCLICK DO_OPEN()
            END MENUITEM
            MENUITEM "Save..."
                ONCLICK DO_SAVE()
            END MENUITEM
            MENUITEM "-"
            MENUITEM "Exit"
                ONCLICK DO_EXIT()
            END MENUITEM
        END MENU
        MENU "Run"
            MENUITEM "Run program"
                ONCLICK DO_RUN()
            END MENUITEM
        END MENU
        MENU "Help"
            MENUITEM "About"
                ONCLICK DO_ABOUT()
            END MENUITEM
        END MENU
    END MENUBAR

    TOOLBAR
        TOOL "New" ICON ART_NEW
            ONCLICK DO_NEW()
        END TOOL
        TOOL "Open" ICON ART_FILE_OPEN
            ONCLICK DO_OPEN()
        END TOOL
        TOOL "Save" ICON ART_FILE_SAVE
            ONCLICK DO_SAVE()
        END TOOL
        TOOL "Run" ICON ART_GO_FORWARD
            ONCLICK DO_RUN()
        END TOOL
    END TOOLBAR

    LAYOUT VERTICAL
        SPLITTER HORIZONTAL
            SASHPOS 430
            SPLITTER VERTICAL
                SASHPOS 680
                CODEEDITOR code
                    LABEL "Source"
                    LINEVAR code_line
                    EXPAND TRUE
                    ONCHANGE UPDATE_FUNCS()
                END CODEEDITOR
                LAYOUT VERTICAL
                    TEXTBOX func_search
                        EXPAND TRUE
                        LABEL "Search Functions"
                        ONCHANGE UPDATE_FUNCS()
                        PLACEHOLDER "type to filter"
                    END TEXTBOX
                    LISTBOX func_list
                        LABEL "Functions"
                        ITEMS func_items
                        EXPAND TRUE
                        ONCHANGE NAV_TO()
                    END LISTBOX
                END LAYOUT
            END SPLITTER
            LAYOUT VERTICAL
                ROW
                    BUTTON "Clear"
                        ONCLICK DO_CLEAR()
                    END BUTTON
                END ROW
                TEXTAREA console_text
                    LABEL "Console"
                    EXPAND TRUE
                END TEXTAREA
            END LAYOUT
        END SPLITTER
    END LAYOUT
END WINDOW

' ---- File operations -------------------------------------------------

SUB DO_NEW()
    code = ""
    current_file = ""
    status = "untitled.bas"
    console_text = console_text + "\n[new buffer]\n"
    UPDATE_FUNCS()
END SUB

SUB DO_OPEN()
    DIM f AS STRING = GUI.FILEOPEN("Open QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", current_file)
    IF f = "" THEN
        status = "Open cancelled"
        RETURN
    END IF
    TRY
        code = FILE.READ(f)
        current_file = f
        status = f
        console_text = console_text + "\n[opened " + f + "]\n"
        UPDATE_FUNCS()
    CATCH e
        console_text = console_text + "\nERROR: " + e + "\n"
        GUI.ALERT("Cannot open file: " + e)
    END TRY
END SUB

SUB DO_SAVE()
    DIM f AS STRING = GUI.FILESAVE("Save QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", current_file)
    IF f = "" THEN
        status = "Save cancelled"
        RETURN
    END IF
    TRY
        FILE.WRITE(f, code)
        current_file = f
        status = f
        console_text = console_text + "\n[saved " + f + "]\n"
    CATCH e
        console_text = console_text + "\nERROR: " + e + "\n"
        GUI.ALERT("Cannot save file: " + e)
    END TRY
END SUB

' ---- Run ---------------------------------------------------------------

SUB DO_RUN()
    console_text = console_text + "\n---- run ----\n"
    SYSTEM.CAPTURE("ON")
    DIM failed AS BOOL = FALSE
    DIM err_text AS STRING = ""
    DIM target AS STRING = current_file
    IF target = "" THEN
        target = "<buffer>"
    END IF
    TRY
        SYSTEM.RUN(code, target)
    CATCH e
        failed = TRUE
        err_text = e
    END TRY
    DIM out AS STRING = SYSTEM.CAPTURE("OFF")
    console_text = console_text + out
    IF failed THEN
        console_text = console_text + "ERROR: " + err_text + "\n"
    ELSE
        console_text = console_text + "---- done ----\n"
    END IF
    status = "ran " + status
END SUB

SUB DO_CLEAR()
    console_text = ""
    status = "console cleared"
END SUB

' ---- Function navigator ------------------------------------------------

SUB EXTRACT_NAME(u AS STRING, keyword AS STRING) AS STRING
    DIM rest AS STRING = MID(u, LEN(keyword) + 2)
    DIM p AS INT = INSTR(rest, "(")
    IF p > 0 THEN
        rest = LEFT(rest, p - 1)
    END IF
    RETURN TRIM(rest)
END SUB

SUB UPDATE_FUNCS()
    func_items = []
    func_lines = {}
    DIM lines AS LIST = SPLIT(code, "\n")
    DIM n AS INT = 1
    DIM filter AS STRING = UPPER(func_search)
    FOR EACH ln IN lines
        DIM u AS STRING = UPPER(TRIM(ln))
        DIM nm AS STRING = ""
        IF STARTSWITH(u, "FUNCTION ") THEN
            nm = EXTRACT_NAME(u, "FUNCTION")
        ELSEIF STARTSWITH(u, "SUB ") THEN
            nm = EXTRACT_NAME(u, "SUB")
        END IF
        IF nm != "" THEN
            IF filter = "" OR CONTAINS(UPPER(nm), filter) THEN
                DIM entry AS STRING = nm + "  (line " + n + ")"
                func_items.ADD(entry)
                func_lines[entry] = n
            END IF
        END IF
        n = n + 1
    NEXT
END SUB

SUB NAV_TO()
    IF func_list = "" THEN
        RETURN
    END IF
    IF func_lines.CONTAINS(func_list) THEN
        code_line = func_lines[func_list]
        status = "Jumped to " + func_list
    END IF
END SUB

SUB DO_EXIT()
    GUI.QUIT()
END SUB

UPDATE_FUNCS()

SUB DO_ABOUT()
    GUI.ALERT("QBX IDE — written in QBX itself.\nEdit, highlight, run — CODEEDITOR + SYSTEM.RUN.")
END SUB
