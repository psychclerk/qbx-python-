' demogui.bas — comprehensive demo of every QBX GUI element
' Run:  python -m qbx bas_examples/demogui.bas

DIM full_name AS STRING = "Jagdish"
DIM password AS STRING = ""
DIM age AS INT = 30
DIM quantity AS INT = 5
DIM notes AS STRING = "Notes are multiline TEXTAREA widgets."
DIM smoker AS BOOL = FALSE
DIM department AS STRING = "Sales"
DIM skill AS STRING = "SQL"
DIM hire_date AS STRING = "2024-01-15"
DIM start_time AS STRING = "09:00"
DIM level AS INT = 40
DIM progress AS INT = 60
DIM status AS STRING = "Ready."
DIM badge AS STRING = "DEMO"
DIM document AS STRING = ""
DIM folder AS STRING = ""
DIM theme_color AS STRING = "#4472C4"
DIM image_path AS STRING = SYSTEM.APPDIR() + "/demo_image.png"
DIM team AS LIST = []
DIM team_table AS LIST = []
DIM sales_chart AS DICT = {"type": "bar", "title": "Sales by quarter", "labels": ["Q1", "Q2", "Q3", "Q4"], "values": [12, 19, 8, 23]}
DIM selected_row AS DICT = NULL
DIM org_tree AS DICT = {"Company": {"Engineering": {"IDE": "QBX IDE", "Runtime": "Interpreter"}, "Sales": {"West": 12, "East": 8}}}
DIM code AS STRING = "DIM name AS STRING = \"World\"\nPRINT \"Hello \" + name\n"
DIM selected_node AS STRING = ""
DIM web_url AS STRING = "https://example.com"
DIM doc_html AS STRING = "<h2>HTML view</h2><p>Raw <b>HTML</b> rendered by HTMLVIEW.</p><p>Set the URL box on the left and the WEBVIEW follows.</p>"
DIM md_text AS STRING = "# QBX Markdown\n\nThis editor renders **bold**, *italic* and `code` live.\n\n- Lists work\n- So do [links](https://example.com)\n\n## Headings\n\nWrite on the left, read on the right.\n"

' demo data so the Data and Chart tabs show content on startup
team.ADD("Asha Patel (UI)")
team.ADD("Bilal Khan (DB)")
team.ADD("Cara Diaz (GUI)")
team_table.ADD({"name": "Asha Patel", "age": 30, "dept": "Runtime", "level": 70})
team_table.ADD({"name": "Bilal Khan", "age": 45, "dept": "CLI", "level": 85})
team_table.ADD({"name": "Cara Diaz", "age": 27, "dept": "GUI", "level": 60})

WINDOW Main
    TITLE "QBX GUI Elements Demo"
    SIZE 1000, 700

    MENUBAR
        MENU "File"
            MENUITEM "New Record"
                ONCLICK RESET_FORM()
            END MENUITEM
            MENUITEM "-"
            MENUITEM "Quit"
                ONCLICK EXIT_APP()
            END MENUITEM
        END MENU
        MENU "Dialogs"
            MENUITEM "Yes / No..."
                ONCLICK ASK_YESNO()
            END MENUITEM
            MENUITEM "Confirm..."
                ONCLICK ASK_CONFIRM()
            END MENUITEM
            MENUITEM "Input..."
                ONCLICK ASK_INPUT()
            END MENUITEM
            MENUITEM "File Open..."
                ONCLICK PICK_FILE()
            END MENUITEM
            MENUITEM "File Save..."
                ONCLICK SAVE_FILE()
            END MENUITEM
            MENUITEM "Folder Select..."
                ONCLICK PICK_FOLDER()
            END MENUITEM
        END MENU
        MENU "Windows"
            MENUITEM "Show About (child window)"
                ONCLICK SHOW_ABOUT_WINDOW()
            END MENUITEM
            MENUITEM "Show Edit Record (dialog)"
                ONCLICK SHOW_EDIT_DIALOG()
            END MENUITEM
        END MENU
        MENU "Help"
            MENUITEM "About"
                ONCLICK ABOUT()
            END MENUITEM
        END MENU
    END MENUBAR

    TOOLBAR
        TOOL "New" ICON ART_NEW
            ONCLICK RESET_FORM()
        END TOOL
        TOOL "Open" ICON ART_FILE_OPEN
            ONCLICK PICK_FILE()
        END TOOL
        TOOL "Save" ICON ART_FILE_SAVE
            ONCLICK SAVE_FILE()
        END TOOL
        TOOL "Run" ICON ART_GO_FORWARD
            ONCLICK APPLY_RECORD()
        END TOOL
    END TOOLBAR

    LAYOUT HORIZONTAL
        SCROLL
            SCROLLRATE 10
            LAYOUT VERTICAL
            GROUP "Personal"
                TEXTBOX full_name
                    EXPAND TRUE
                    LABEL "Full Name"
                    PLACEHOLDER "Type a name"
                    TOOLTIP "Your full name"
                END TEXTBOX
                PASSWORD password
                    EXPAND TRUE
                    LABEL "Password"
                END PASSWORD
                NUMBERBOX age
                    EXPAND TRUE
                    LABEL "Age"
                    MIN 0
                    MAX 120
                END NUMBERBOX
                SPINBOX quantity
                    EXPAND TRUE
                    LABEL "Quantity"
                    MIN 1
                    MAX 99
                END SPINBOX
                CHECKBOX smoker
                    LABEL "Smoker"
                END CHECKBOX
            END GROUP
            GROUP "Preferences"
                DROPDOWN department
                    EXPAND TRUE
                    LABEL "Department"
                    ITEMS ["Sales", "HR", "IT", "Finance"]
                END DROPDOWN
                LISTBOX skill
                    EXPAND TRUE
                    LABEL "Primary Skill"
                    ITEMS ["BASIC", "Python", "SQL", "GUI"]
                END LISTBOX
                SLIDER level
                    LABEL "Level"
                    MIN 0
                    MAX 100
                END SLIDER
            END GROUP
            GROUP "Media"
                IMAGE image_path
                    LABEL "Photo"
                END IMAGE
                COLORPICKER theme_color
                    LABEL "Theme Color"
                END COLORPICKER
            END GROUP
            END LAYOUT
        END SCROLL

        TABCONTROL
            TAB "Dates & Notes"
                LAYOUT VERTICAL
                    DATEBOX hire_date
                        EXPAND TRUE
                        LABEL "Hire Date"
                    END DATEBOX
                    TIMEBOX start_time
                        EXPAND TRUE
                        LABEL "Start Time"
                    END TIMEBOX
                    TEXTAREA notes
                        LABEL "Notes"
                        EXPAND TRUE
                    END TEXTAREA
                END LAYOUT
            END TAB
            TAB "Data"
                LAYOUT VERTICAL
                    BADGE badge
                    END BADGE
                    PROGRESSBAR progress
                        LABEL "Progress"
                        MAX 100
                    END PROGRESSBAR
                    TABLEVIEW team_table
                        SEL selected_row
                        EXPAND TRUE
                    END TABLEVIEW
                    LISTVIEW team
                        EXPAND TRUE
                    END LISTVIEW
                END LAYOUT
            END TAB
            TAB "Tree & Code"
                SPLITTER HORIZONTAL
                    TREEVIEW org_tree
                        SEL selected_node
                    END TREEVIEW
                    CODEEDITOR code
                        LABEL "QBX source"
                    END CODEEDITOR
                END SPLITTER
            END TAB
            TAB "Web & Markdown"
                SPLITTER HORIZONTAL
                    LAYOUT VERTICAL
                        TEXTBOX web_url
                            EXPAND TRUE
                            LABEL "URL (type and press Enter)"
                        END TEXTBOX
                        WEBVIEW web_url
                            EXPAND TRUE
                        END WEBVIEW
                    END LAYOUT
                    LAYOUT VERTICAL
                        HTMLVIEW doc_html
                            EXPAND TRUE
                        END HTMLVIEW
                        MARKDOWN md_text
                            EXPAND TRUE
                        END MARKDOWN
                    END LAYOUT
                END SPLITTER
            END TAB
            TAB "Chart"
                CHART sales_chart
                END CHART
            END TAB
        END TABCONTROL
    END LAYOUT

    LAYOUT VERTICAL
        ROW
            BUTTON "Apply"
                ONCLICK APPLY_RECORD()
            END BUTTON
            BUTTON "Add Row"
                ONCLICK ADD_ROW()
            END BUTTON
            BUTTON "Show Chart"
                ONCLICK SHOW_CHART()
            END BUTTON
            BUTTON "Reset"
                ONCLICK RESET_FORM()
                TOOLTIP "Reset every field"
            END BUTTON
        END ROW
        LABEL status
        END LABEL
    END LAYOUT
END WINDOW

DIALOG EditRecord
    TITLE "Edit Record"
    SIZE 420, 240

    LAYOUT VERTICAL
        TEXTBOX edit_text
            EXPAND TRUE
            LABEL "Value"
            PLACEHOLDER "Change me"
        END TEXTBOX
        CHECKBOX edit_flag
            LABEL "Enabled"
        END CHECKBOX
        ROW
            BUTTON "OK"
                ONCLICK DIALOG_OK()
            END BUTTON
            BUTTON "Cancel"
                ONCLICK DIALOG_CANCEL()
            END BUTTON
        END ROW
    END LAYOUT
END DIALOG

WINDOW About
    TITLE "About QBX Demo"
    SIZE 360, 200
    HIDDEN TRUE

    LAYOUT VERTICAL
        HEADING "QBX GUI Elements Demo"
        LABEL "Every widget, container, menu, dialog"
        LABEL "and event in one program."
        BUTTON "Close"
            ONCLICK CLOSE_ABOUT()
        END BUTTON
    END LAYOUT
END WINDOW

SUB APPLY_RECORD()
    status = "Applied: " + full_name + ", age " + age + ", " + department + ", skill " + skill + ", level " + level
    IF smoker THEN
        status = status + " (smoker)"
    END IF
    GUI.NOTIFY(status)
END SUB

SUB ADD_ROW()
    IF full_name = "" THEN
        GUI.ALERT("Enter a name first")
        RETURN
    END IF
    team.ADD(full_name + " (" + department + ")")
    team_table.ADD({"name": full_name, "age": age, "dept": department, "level": level})
    progress = progress + 10
    IF progress > 100 THEN
        progress = 100
    END IF
    badge = "ROWS: " + team_table.COUNT
    status = "Added row for " + full_name
END SUB

SUB SHOW_CHART()
    sales_chart = CHART.BAR(["Q1", "Q2", "Q3", "Q4"], [12, 19, 8, 23], "Sales by quarter")
    status = "Chart updated"
END SUB

SUB RESET_FORM()
    full_name = ""
    password = ""
    age = 30
    quantity = 5
    notes = ""
    smoker = FALSE
    department = "Sales"
    skill = ""
    level = 40
    hire_date = "2024-01-15"
    start_time = "09:00"
    progress = 0
    status = "Form reset."
    badge = "DEMO"
END SUB

SUB ASK_YESNO()
    IF GUI.YESNO("Do you want to reset the form?") THEN
        RESET_FORM()
    ELSE
        status = "Reset cancelled"
    END IF
END SUB

SUB ASK_CONFIRM()
    IF GUI.CONFIRM("Add a demo row now?") THEN
        ADD_ROW()
    ELSE
        status = "Confirmed no"
    END IF
END SUB

SUB ASK_INPUT()
    DIM answer AS STRING = GUI.INPUT("What is your name?", full_name)
    IF answer != "" AND answer != NULL THEN
        full_name = answer
        status = "Input dialog returned: " + answer
    END IF
END SUB

SUB PICK_FILE()
    DIM f AS STRING = GUI.FILEOPEN("Choose a file", "All files (*.*)|*.*", document)
    IF f != "" AND f != NULL THEN
        document = f
        status = "Selected file: " + f
    ELSE
        status = "File open cancelled"
    END IF
END SUB

SUB SAVE_FILE()
    DIM f AS STRING = GUI.FILESAVE("Save report as", "QBX files (*.bas)|*.bas|All files (*.*)|*.*", "report.bas")
    IF f != "" AND f != NULL THEN
        FILE.WRITE(f, "QBX report " + DATE.NOW() + "\n")
        status = "Saved " + f
    ELSE
        status = "File save cancelled"
    END IF
END SUB

SUB PICK_FOLDER()
    DIM d AS STRING = GUI.FOLDERSEL("Choose working folder", folder)
    IF d != "" AND d != NULL THEN
        folder = d
        status = "Folder: " + d
    ELSE
        status = "Folder select cancelled"
    END IF
END SUB

SUB SHOW_ABOUT_WINDOW()
    GUI.SHOWWINDOW("About")
END SUB

SUB CLOSE_ABOUT()
    GUI.CLOSE("About")
END SUB

SUB SHOW_EDIT_DIALOG()
    edit_text = full_name
    edit_flag = NOT smoker
    GUI.SHOWDIALOG("EditRecord")
END SUB

SUB DIALOG_OK()
    full_name = edit_text
    smoker = NOT edit_flag
    status = "Dialog applied: " + full_name
    GUI.CLOSE("EditRecord")
END SUB

SUB DIALOG_CANCEL()
    GUI.CLOSE("EditRecord")
END SUB

SUB EXIT_APP()
    GUI.QUIT()
END SUB

SUB ABOUT()
    GUI.ALERT("QBX GUI Elements Demo\nEvery widget, container, menu, dialog\nand event in one program.")
END SUB
