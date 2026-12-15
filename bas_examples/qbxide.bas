' qbxide.bas — the QBX IDE, written in QBX itself.
' A tabbed code editor: every New/Open gets its own tab, tracked in a
' tab table (path / name / modified), with a function navigator.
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
DIM tabs AS LIST = []
DIM untitled_n AS INT = 0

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
            MENUITEM "Save"
                ONCLICK DO_SAVE()
            END MENUITEM
            MENUITEM "Save As..."
                ONCLICK DO_SAVE_AS()
            END MENUITEM
            MENUITEM "Close Tab"
                ONCLICK DO_CLOSE_TAB()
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
                TAB "1: untitled.bas"
                    CODEEDITOR buf1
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

' ---- Tab model ---------------------------------------------------------
' tabs holds one DICT per open file: path, name, saved (content snapshot
' at last save/open). The notebook page index matches the tabs index.

FUNCTION ACTIVE_REC() AS DICT
    IF docs < 0 OR docs >= tabs.COUNT THEN
        RETURN NULL
    END IF
    RETURN tabs[docs]
END FUNCTION

SUB UPDATE_STATUS()
    DIM rec AS DICT = ACTIVE_REC()
    IF rec = NULL THEN
        status = "no file"
        RETURN
    END IF
    IF rec.modified THEN
        status = rec.name + " *"
    ELSE
        status = rec.name
    END IF
END SUB

' ---- Content helpers ---------------------------------------------------

FUNCTION ACTIVE_TEXT() AS STRING
    RETURN GUI.TABTEXT("docs", docs)
END FUNCTION

SUB SET_ACTIVE(t AS STRING)
    GUI.SETTABTEXT("docs", docs, t)
END SUB

SUB REFRESH_TITLES()
    DIM i AS INT = 0
    FOR EACH rec IN tabs
        GUI.SETTABTITLE("docs", i, TAB_LABEL(rec))
        i = i + 1
    NEXT
END SUB

FUNCTION TAB_LABEL(rec AS DICT) AS STRING
    DIM mark AS STRING = ""
    IF rec.modified THEN mark = "* "
    RETURN mark + rec.name
END FUNCTION

' ---- Path helper -------------------------------------------------------

FUNCTION BASENAME(p AS STRING) AS STRING
    DIM parts AS LIST = SPLIT(p, "/")
    IF parts.COUNT > 0 THEN
        DIM last AS STRING = parts[parts.COUNT - 1]
        DIM back AS LIST = SPLIT(last, "\\")
        IF back.COUNT > 0 THEN
            RETURN back[back.COUNT - 1]
        END IF
        RETURN last
    END IF
    RETURN p
END FUNCTION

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
    DIM n AS INT = GUI.ADDTAB("docs", "untitled" + TOSTRING(untitled_n) + ".bas")
    untitled_n = untitled_n + 1
    DIM rec AS DICT = {"path": "", "name": "untitled" + TOSTRING(untitled_n) + ".bas", "modified": FALSE, "saved": ""}
    tabs.ADD(rec)
    docs = n
    SET_ACTIVE("")
    UPDATE_STATUS()
END SUB

SUB DO_OPEN()
    DIM f AS STRING = GUI.FILEOPEN("Open QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", current_file)
    IF f = "" OR f = NULL THEN
        status = "Open cancelled"
        RETURN
    END IF
    ' already open? select that tab
    DIM i AS INT = 0
    FOR EACH rec IN tabs
        IF rec.path = f THEN
            GUI.SELECTTAB("docs", i)
            UPDATE_STATUS()
            RETURN
        END IF
        i = i + 1
    NEXT
    ' new tab with the file loaded
    GUI.ADDTAB("docs", BASENAME(f))
    SET_ACTIVE(FILE.READ(f))
    DIM rec2 AS DICT = {"path": f, "name": BASENAME(f), "modified": FALSE, "saved": ACTIVE_TEXT()}
    tabs.ADD(rec2)
    REFRESH_TITLES()
    UPDATE_STATUS()
END SUB

SUB DO_SAVE()
    DIM rec AS DICT = ACTIVE_REC()
    IF rec = NULL THEN RETURN
    DIM p AS STRING = rec.path
    IF p = "" OR p = NULL THEN
        p = GUI.FILESAVE("Save QBX file", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", "")
        IF p = "" OR p = NULL THEN
            status = "Save cancelled"
            RETURN
        END IF
        rec.path = p
        rec.name = BASENAME(p)
    END IF
    FILE.WRITE(p, ACTIVE_TEXT())
    rec.saved = ACTIVE_TEXT()
    rec.modified = FALSE
    REFRESH_TITLES()
    status = "saved " + rec.name
END SUB

SUB DO_SAVE_AS()
    DIM rec AS DICT = ACTIVE_REC()
    IF rec = NULL THEN RETURN
    DIM p AS STRING = GUI.FILESAVE("Save As", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", rec.path)
    IF p = "" OR p = NULL THEN
        status = "Save cancelled"
        RETURN
    END IF
    rec.path = p
    rec.name = BASENAME(p)
    FILE.WRITE(p, ACTIVE_TEXT())
    rec.saved = ACTIVE_TEXT()
    rec.modified = FALSE
    REFRESH_TITLES()
    status = "saved " + rec.name
END SUB

SUB DO_CLOSE_TAB()
    DIM rec AS DICT = ACTIVE_REC()
    IF rec = NULL THEN RETURN
    IF rec.modified THEN
        DIM ans AS STRING = GUI.ASKYESNO("Unsaved changes", "Save " + rec.name + " before closing?")
        IF ans = "yes" THEN
            DO_SAVE()
        END IF
    END IF
    GUI.REMOVETAB("docs", docs)
    tabs.REMOVE(docs)
    IF docs >= tabs.COUNT THEN
        docs = tabs.COUNT - 1
    END IF
    IF docs < 0 THEN docs = 0
    UPDATE_STATUS()
END SUB

' ---- Run ---------------------------------------------------------------

SUB DO_RUN()
    DIM target AS STRING = ACTIVE_REC().name
    IF target = "" OR target = NULL THEN
        target = "<buffer>"
    END IF
    status = "running " + target + "..."
    PRINT "---- run " + target + " ----"
    TRY
        SYSTEM.RUN(GUI.TABTEXT("docs", docs), target)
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
