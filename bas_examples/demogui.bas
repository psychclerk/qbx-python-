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
DIM image_path AS STRING = ""
DIM team AS LIST = []
DIM team_table AS LIST = []
DIM sales_chart AS DICT

WINDOW Main
    TITLE "QBX GUI Elements Demo"
    SIZE 940, 680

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
        MENU "Help"
            MENUITEM "About"
                ONCLICK ABOUT()
            END MENUITEM
        END MENU
    END MENUBAR

    LAYOUT HORIZONTAL
        LAYOUT VERTICAL
            GROUP "Personal"
                TEXTBOX full_name
                    LABEL "Full Name"
                    PLACEHOLDER "Type a name"
                    TOOLTIP "Your full name"
                END TEXTBOX
                PASSWORD password
                    LABEL "Password"
                END PASSWORD
                NUMBERBOX age
                    LABEL "Age"
                    MIN 0
                    MAX 120
                END NUMBERBOX
                SPINBOX quantity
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
                    LABEL "Department"
                    ITEMS ["Sales", "HR", "IT", "Finance"]
                END DROPDOWN
                LISTBOX skill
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

        TABCONTROL
            TAB "Dates & Notes"
                LAYOUT VERTICAL
                    DATEBOX hire_date
                        LABEL "Hire Date"
                    END DATEBOX
                    TIMEBOX start_time
                        LABEL "Start Time"
                    END TIMEBOX
                    TEXTAREA notes
                        LABEL "Notes"
                    END TEXTAREA
                END LAYOUT
            END TAB
            TAB "Files"
                LAYOUT VERTICAL
                    FILEPICKER document
                        LABEL "Document"
                    END FILEPICKER
                    FOLDERPICKER folder
                        LABEL "Working Folder"
                    END FOLDERPICKER
                END LAYOUT
            END TAB
            TAB "Data & Charts"
                LAYOUT VERTICAL
                    BADGE badge
                    END BADGE
                    PROGRESSBAR progress
                        LABEL "Progress"
                        MAX 100
                    END PROGRESSBAR
                    CHART sales_chart
                    END CHART
                    TABLEVIEW team_table
                    END TABLEVIEW
                END LAYOUT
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
        LISTVIEW team
        END LISTVIEW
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
    team_table.ADD({"name": full_name, "age": age, "dept": department,
                    "level": level})
    progress = progress + 10
    IF progress > 100 THEN
        progress = 100
    END IF
    badge = "ROWS: " + team_table.COUNT
    status = "Added row for " + full_name
END SUB

SUB SHOW_CHART()
    sales_chart = CHART.BAR(["Q1", "Q2", "Q3", "Q4"], [12, 19, 8, 23],
                            "Sales by quarter")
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

SUB EXIT_APP()
    GUI.QUIT()
END SUB

SUB ABOUT()
    GUI.ALERT("QBX GUI Elements Demo\nEvery widget, container and event in one window.")
END SUB
