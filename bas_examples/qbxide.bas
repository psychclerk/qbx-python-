' qbxide.bas — the QBX IDE, written in QBX itself.
' A tabbed code editor: six buffers, each in its own tab, with a function
' navigator that repopulates automatically when you switch tabs.
' Run it from a terminal:
'     python -m qbx bas_examples/qbxide.bas

DIM status AS STRING = "untitled.bas"
DIM current_file AS STRING = ""
DIM docs AS INT = 0
DIM nav_on AS BOOL = TRUE
DIM code_line AS INT = 0
DIM func_list AS DICT = NULL
DIM func_items AS LIST = []
DIM func_search AS STRING = ""
DIM editor_font AS STRING = ""

DIM buf1 AS STRING = "' Tab 1 demo\nFOR i = 1 TO 3\n    PRINT \"Hello \" + i\nNEXT\nPRINT \"Done\"\n"
DIM buf2 AS STRING = ""
DIM buf3 AS STRING = ""
DIM buf4 AS STRING = ""
DIM buf5 AS STRING = ""
DIM buf6 AS STRING = ""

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
            MENUITEM "Reload from disk"
                ONCLICK DO_RELOAD()
            END MENUITEM
            MENUITEM "-"
            MENUITEM "Exit"
                ONCLICK DO_EXIT()
            END MENUITEM
        END MENU
        MENU "Edit"
            MENUITEM "Cut"
                ONCLICK DO_CUT()
            END MENUITEM
            MENUITEM "Copy"
                ONCLICK DO_COPY()
            END MENUITEM
            MENUITEM "Paste"
                ONCLICK DO_PASTE()
            END MENUITEM
            MENUITEM "Select All"
                ONCLICK DO_SELECTALL()
            END MENUITEM
            MENUITEM "-"
            MENUITEM "Find / Replace..."
                ONCLICK DO_FIND()
            END MENUITEM
        END MENU
        MENU "Run"
            MENUITEM "Run program"
                ONCLICK DO_RUN()
            END MENUITEM
        END MENU
        MENU "Options"
            MENUITEM "Font..."
                ONCLICK DO_FONT()
            END MENUITEM
            MENUITEM "Theme: Light"
                ONCLICK THEME_LIGHT()
            END MENUITEM
            MENUITEM "Theme: Dark (Monokai)"
                ONCLICK THEME_MONOKAI()
            END MENUITEM
            MENUITEM "Theme: Classic (QBasic)"
                ONCLICK THEME_QBASIC()
            END MENUITEM
            MENUITEM "-"
            MENUITEM "Toggle Function Nav"
                ONCLICK TOGGLE_NAV()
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
        TOOL "Cut" ICON ART_CUT
            ONCLICK DO_CUT()
        END TOOL
        TOOL "Copy" ICON ART_COPY
            ONCLICK DO_COPY()
        END TOOL
        TOOL "Paste" ICON ART_PASTE
            ONCLICK DO_PASTE()
        END TOOL
        TOOL "Find" ICON ART_FIND
            ONCLICK DO_FIND()
        END TOOL
    END TOOLBAR

    LAYOUT VERTICAL
        SPLITTER VERTICAL
            SASHPOS 784
            FLEX 3
            TABCONTROL docs
                ID "docs"
                STARTOPEN 1
                ONCHANGE UPDATE_FUNCS()
                TAB "1: untitled.bas"
                    CODEEDITOR buf1
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
                TAB "2: untitled.bas"
                    CODEEDITOR buf2
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
                TAB "3: untitled.bas"
                    CODEEDITOR buf3
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
                TAB "4: untitled.bas"
                    CODEEDITOR buf4
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
                TAB "5: untitled.bas"
                    CODEEDITOR buf5
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
                TAB "6: untitled.bas"
                    CODEEDITOR buf6
                        LABEL "Source"
                        LINEVAR code_line
                        EXPAND TRUE
                        ONCHANGE TAB_SYNC()
                    END CODEEDITOR
                END TAB
            END TABCONTROL
            PANEL
                ID "nav"
                LAYOUT VERTICAL
                    TEXTBOX func_search
                        EXPAND TRUE
                        LABEL "Search Functions"
                        ONCHANGE UPDATE_FUNCS()
                        PLACEHOLDER "type to filter"
                        THEME TRUE
                    END TEXTBOX
                    LISTVIEW func_items
                        LABEL "Functions"
                        SEL func_list
                        EXPAND TRUE
                        ONCHANGE NAV_TO()
                        THEME TRUE
                    END LISTVIEW
                END LAYOUT
            END PANEL
        END SPLITTER
    END LAYOUT
END WINDOW

' ---- Buffer helpers ----------------------------------------------------

FUNCTION ACTIVE_TEXT() AS STRING
    IF docs = 0 THEN
        RETURN buf1
    ELSEIF docs = 1 THEN
        RETURN buf2
    ELSEIF docs = 2 THEN
        RETURN buf3
    ELSEIF docs = 3 THEN
        RETURN buf4
    ELSEIF docs = 4 THEN
        RETURN buf5
    ELSEIF docs = 5 THEN
        RETURN buf6
    END IF
    RETURN ""
END FUNCTION

SUB SET_ACTIVE(t AS STRING)
    IF docs = 0 THEN
        buf1 = t
    ELSEIF docs = 1 THEN
        buf2 = t
    ELSEIF docs = 2 THEN
        buf3 = t
    ELSEIF docs = 3 THEN
        buf4 = t
    ELSEIF docs = 4 THEN
        buf5 = t
    ELSEIF docs = 5 THEN
        buf6 = t
    END IF
END SUB

' ---- Function navigator ------------------------------------------------

SUB TAB_SYNC()
    UPDATE_FUNCS()
END SUB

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
    DIM lines AS LIST = SPLIT(ACTIVE_TEXT(), "\n")
    DIM n AS INT = 1
    DIM filter AS STRING = UPPER(func_search)
    FOR EACH ln IN lines
        DIM u AS STRING = UPPER(TRIM(ln))
        DIM nm AS STRING = ""
        DIM nkind AS STRING = ""
        IF STARTSWITH(u, "FUNCTION ") THEN
            nm = EXTRACT_NAME(u, "FUNCTION")
            nkind = "FUNCTION"
        ELSEIF STARTSWITH(u, "SUB ") THEN
            nm = EXTRACT_NAME(u, "SUB")
            nkind = "SUB"
        ELSEIF STARTSWITH(u, "CLASS ") THEN
            nm = EXTRACT_NAME(u, "CLASS")
            nkind = "CLASS"
        END IF
        IF nm != "" THEN
            IF filter = "" OR CONTAINS(UPPER(nm), filter) THEN
                DIM row AS DICT = {"name": nm, "kind": nkind, "line": n}
                func_items.ADD(row)
            END IF
        END IF
        n = n + 1
    NEXT
END SUB

SUB NAV_TO()
    IF func_list = NULL THEN
        RETURN
    END IF
    code_line = func_list.line
    status = "Jumped to " + func_list.name
END SUB

' ---- File operations ---------------------------------------------------

SUB DO_NEW()
    GUI.ADDTAB("docs", "untitled")
    SET_ACTIVE("")
    current_file = ""
    status = "untitled.bas"
    UPDATE_FUNCS()
END SUB

SUB DO_OPEN()
    DIM f AS STRING = GUI.FILEOPEN("Open QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", current_file)
    IF f = "" OR f = NULL THEN
        status = "Open cancelled"
        RETURN
    END IF
    GUI.ADDTAB("docs", f)
    TRY
        SET_ACTIVE(FILE.READ(f))
        current_file = f
        status = f
        UPDATE_FUNCS()
    CATCH e
        PRINT "ERROR: cannot open " + f + ": " + e
    END TRY
END SUB

SUB DO_SAVE()
    DIM f AS STRING = GUI.FILESAVE("Save QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", current_file)
    IF f = "" OR f = NULL THEN
        status = "Save cancelled"
        RETURN
    END IF
    TRY
        FILE.WRITE(f, ACTIVE_TEXT())
        current_file = f
        status = f
    CATCH e
        PRINT "ERROR: cannot save " + f + ": " + e
    END TRY
END SUB

SUB DO_RELOAD()
    IF current_file = "" OR current_file = NULL THEN
        status = "nothing to reload"
        RETURN
    END IF
    TRY
        SET_ACTIVE(FILE.READ(current_file))
        UPDATE_FUNCS()
        status = "reloaded " + current_file
    CATCH e
        PRINT "ERROR: cannot reload " + current_file + ": " + e
        status = "reload failed"
    END TRY
END SUB

' ---- Run ---------------------------------------------------------------

SUB DO_RUN()
    DIM target AS STRING = current_file
    IF target = "" OR target = NULL THEN
        target = "<buffer>"
    END IF
    status = "running " + target + "..."
    PRINT "---- run " + target + " ----"
    TRY
        SYSTEM.RUN(ACTIVE_TEXT(), target)
    CATCH e
        PRINT "ERROR: " + e
        status = "error running " + target
        RETURN
    END TRY
    PRINT "---- done ----"
    status = "ran " + target
END SUB

' ---- Edit operations ---------------------------------------------------

SUB DO_CUT()
    GUI.CUT()
    status = "cut"
END SUB

SUB DO_COPY()
    GUI.COPY()
    status = "copied"
END SUB

SUB DO_PASTE()
    GUI.PASTE()
    status = "pasted"
END SUB

SUB DO_SELECTALL()
    GUI.SELECTALL()
    status = "selected all"
END SUB

SUB DO_FIND()
    FINDREPLACE
    status = "find / replace closed"
END SUB

' ---- Options ------------------------------------------------------------

SUB DO_FONT()
    DIM picked AS STRING = GUI.FONTDIALOG(editor_font)
    IF picked = "" OR picked = NULL THEN
        status = "font unchanged"
        RETURN
    END IF
    editor_font = picked
    DIM parts AS LIST = SPLIT(picked, "|")
    GUI.SETFONT(parts[0], TOINT(parts[1]))
    status = "font: " + parts[0] + " " + parts[1]
END SUB

SUB THEME_LIGHT()
    GUI.SETTHEME("LIGHT")
    status = "theme: light"
END SUB

SUB THEME_MONOKAI()
    GUI.SETTHEME("MONOKAI")
    status = "theme: dark (monokai)"
END SUB

SUB THEME_QBASIC()
    GUI.SETTHEME("QBASIC")
    status = "theme: classic (qbasic)"
END SUB

SUB TOGGLE_NAV()
    nav_on = NOT nav_on
    IF nav_on THEN
        GUI.SHOW("nav")
        UPDATE_FUNCS()
        status = "function nav shown"
    ELSE
        GUI.HIDE("nav")
        status = "function nav hidden"
    END IF
END SUB

SUB DO_EXIT()
    GUI.QUIT()
END SUB

SUB DO_ABOUT()
    GUI.ALERT("QBX IDE — written in QBX itself.\nEdit, highlight, run — CODEEDITOR + SYSTEM.RUN.")
END SUB

UPDATE_FUNCS()
