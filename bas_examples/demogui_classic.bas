' demogui_classic.bas - exercises every GUI element implemented in the QBX runtime.
'
' Run:   python -m qbx bas_examples/demogui_classic.bas
'
' Covered here:
'   Layout:   WINDOW (main + floating second window), LAYOUT VERTICAL/HORIZONTAL,
'             ROW, COLUMN, PANEL, GROUP, STACK, GRID, TABCONTROL + TAB,
'             SPLITTER, TREEVIEW, DIALOG
'   Text:     HEADING, LABEL, TEXTBOX, PASSWORD, TEXTAREA
'   Numeric:  NUMBERBOX (MIN/MAX), SPINBOX, SLIDER, PROGRESSBAR
'   Choice:   CHECKBOX, DROPDOWN, LISTBOX, LISTVIEW
'   Date:     DATEBOX, TIMEBOX
'   Action:   BUTTON (ONCLICK), MENUITEM, MENUBAR, MENU, TOOLBAR
'   Data:     TABLEVIEW, CHART, IMAGE
'   Static:   BADGE, ICON, TOOLTIP, ALERT, NOTIFICATION
'   Pickers:  FILEPICKER, FOLDERPICKER, COLORPICKER
'   Events:   ONCLICK, ONCHANGE, ONCLOSE
'   GUI API:  GUI.ALERT, GUI.NOTIFY, GUI.QUIT

' --- Module-level state, bound to widgets by name ---
DIM demo_text AS STRING = "edit me"
DIM demo_password AS STRING = ""
DIM demo_multiline AS STRING = "Diagnosis notes..."
DIM demo_number AS INT = 42
DIM demo_spin AS INT = 3
DIM demo_toggle AS BOOL = TRUE
DIM demo_choice AS STRING = "Male"
DIM demo_list_choice AS STRING = ""
DIM demo_slider AS INT = 30
DIM demo_progress AS INT = 40
DIM demo_date AS STRING = DATE.TODAY()
DIM demo_time AS STRING = DATE.TIME()
DIM demo_file AS STRING = ""
DIM demo_folder AS STRING = ""
DIM demo_color AS STRING = ""
DIM demo_image AS STRING = SYSTEM.APPDIR() + "/demo_image.png"
DIM status_message AS STRING = "Ready - interact with the controls"

DIM demo_list AS LIST = []
DIM demo_table AS LIST = []
DIM demo_chart AS DICT = {"type": "bar", "title": "Patients per ward", "labels": ["ICU", "ER", "General"], "values": [5, 8, 12]}

DIM row1 AS DICT = {"name": "Asha Patel", "age": 30, "ward": "ICU"}
DIM row2 AS DICT = {"name": "Bilal Khan", "age": 45, "ward": "ER"}
DIM row3 AS DICT = {"name": "Cara Diaz", "age": 27, "ward": "General"}
demo_list.ADD("alpha")
demo_list.ADD("beta")
demo_list.ADD("gamma")
demo_table.ADD(row1)
demo_table.ADD(row2)
demo_table.ADD(row3)

' --- Event handlers ---
SUB TEXT_CHANGED()
    status_message = "Textbox: " + demo_text
END SUB

SUB NUMBER_CHANGED()
    status_message = "Numberbox: " + demo_number
END SUB

SUB SHOW_ALERT()
    GUI.ALERT("This alert was raised from BASIC via GUI.ALERT")
    status_message = "GUI.ALERT was called"
END SUB

SUB SHOW_NOTIFY()
    GUI.NOTIFY("This notification was raised from BASIC via GUI.NOTIFY")
    status_message = "GUI.NOTIFY was called"
END SUB

SUB READ_INPUTS()
    status_message = "choice=" + demo_choice + " list=" + demo_list_choice + " slider=" + demo_slider + " spin=" + demo_spin + " date=" + demo_date + " time=" + demo_time
END SUB

SUB READ_FILES()
    status_message = "file=" + demo_file + " folder=" + demo_folder
END SUB

SUB READ_TOGGLE()
    IF demo_toggle THEN
        status_message = "Checkbox is checked"
    ELSE
        status_message = "Checkbox is unchecked"
    END IF
END SUB

SUB ADD_PROGRESS()
    demo_progress = demo_progress + 10
    IF demo_progress > 100 THEN
        demo_progress = 0
    END IF
    status_message = "Progress: " + demo_progress + "%"
END SUB

SUB RESET_FORM()
    demo_text = ""
    demo_password = ""
    demo_multiline = ""
    demo_number = 42
    demo_spin = 3
    demo_toggle = TRUE
    demo_choice = "Male"
    demo_slider = 30
    demo_progress = 40
    demo_date = DATE.TODAY()
    demo_time = DATE.TIME()
    status_message = "Form reset to defaults"
END SUB

SUB LIST_ADD()
    demo_list.ADD("item " + (demo_list.COUNT + 1))
    status_message = "Added item, count=" + demo_list.COUNT
END SUB

SUB LIST_REMOVE()
    IF demo_list.COUNT > 0 THEN
        demo_list.POP()
        status_message = "Removed last item, count=" + demo_list.COUNT
    ELSE
        status_message = "List is already empty"
    END IF
END SUB

SUB LIST_CLEAR()
    demo_list.CLEAR()
    status_message = "List cleared"
END SUB

SUB SHOW_BAR_CHART()
    demo_chart = CHART.BAR(["ICU", "ER", "General"], [5, 8, 12], "Patients per ward")
    status_message = "Bar chart: patients per ward"
END SUB

SUB SHOW_LINE_CHART()
    demo_chart = CHART.LINE(["Mon", "Tue", "Wed", "Thu", "Fri"], [3, 7, 4, 9, 6], "Admissions this week")
    status_message = "Line chart: admissions this week"
END SUB

SUB SHOW_PIE_CHART()
    demo_chart = CHART.PIE(["ICU", "ER", "General"], [5, 8, 12], "Share of patients")
    status_message = "Pie chart: share of patients"
END SUB

SUB LOAD_DEMO_IMAGE()
    demo_image = SYSTEM.APPDIR() + "/demo_image.png"
    status_message = "Loaded demo image"
END SUB

SUB LOAD_PICKED_IMAGE()
    IF demo_file = "" THEN
        GUI.ALERT("Pick an image with the file picker first")
    ELSE
        demo_image = demo_file
        status_message = "Loaded " + demo_file
    END IF
END SUB

SUB QUIT_DEMO()
    GUI.QUIT()
END SUB

SUB GOODBYE()
    PRINT "Main window closed"
END SUB

' --- Main window (fills the native viewport) ---
WINDOW Main
    TITLE "QBX GUI Demo"
    SIZE 1000, 760
    ONCLOSE GOODBYE()

    MENUBAR
        MENU "File"
            MENUITEM "New"
            MENUITEM "Open"
        END MENU
        MENU "Help"
            MENUITEM "About"
        END MENU
    END MENUBAR

    LAYOUT VERTICAL
        HEADING "QBX GUI Demo - every implemented widget"
        LABEL status_message

        PANEL
            TITLE "Text input widgets"
            TEXTBOX demo_text
                LABEL "Textbox (ONCHANGE updates the status line)"
                PLACEHOLDER "Type here"
                ONCHANGE TEXT_CHANGED()
            END TEXTBOX
            PASSWORD demo_password
                LABEL "Password"
            END PASSWORD
            TEXTAREA demo_multiline
                LABEL "Textarea"
            END TEXTAREA
        END PANEL

        PANEL
            TITLE "Numeric widgets"
            NUMBERBOX demo_number
                LABEL "Numberbox (MIN 0, MAX 120 - try typing 45)"
                MIN 0
                MAX 120
                ONCHANGE NUMBER_CHANGED()
            END NUMBERBOX
            SPINBOX demo_spin
            SLIDER demo_slider
            PROGRESSBAR demo_progress
            ROW
                BUTTON "Progress +10"
                    ONCLICK ADD_PROGRESS()
                END BUTTON
                BUTTON "Reset Form"
                    ONCLICK RESET_FORM()
                END BUTTON
            END ROW
        END PANEL

        PANEL
            TITLE "Choice and date widgets"
            CHECKBOX demo_toggle
            DROPDOWN demo_choice
            LISTBOX demo_list_choice
            DATEBOX demo_date
            TIMEBOX demo_time
            ROW
                BUTTON "Read Inputs"
                    ONCLICK READ_INPUTS()
                END BUTTON
                BUTTON "Read Checkbox"
                    ONCLICK READ_TOGGLE()
                END BUTTON
            END ROW
        END PANEL

        GROUP
            TITLE "Data views (TabControl demo)"
            TABCONTROL
                TAB
                    TITLE "Lists and tables"
                    LISTVIEW demo_list
                    TABLEVIEW demo_table
                END TAB
                TAB
                    TITLE "Listview"
                    LISTVIEW demo_list
                    ROW
                        BUTTON "Add"
                            ONCLICK LIST_ADD()
                        END BUTTON
                        BUTTON "Remove Last"
                            ONCLICK LIST_REMOVE()
                        END BUTTON
                        BUTTON "Clear"
                            ONCLICK LIST_CLEAR()
                        END BUTTON
                    END ROW
                END TAB
                TAB
                    TITLE "Chart"
                    CHART demo_chart
                    ROW
                        BUTTON "Bar"
                            ONCLICK SHOW_BAR_CHART()
                        END BUTTON
                        BUTTON "Line"
                            ONCLICK SHOW_LINE_CHART()
                        END BUTTON
                        BUTTON "Pie"
                            ONCLICK SHOW_PIE_CHART()
                        END BUTTON
                    END ROW
                END TAB
            END TABCONTROL
        END GROUP

        LAYOUT HORIZONTAL
            LABEL "Layout H:"
            BADGE "Beta"
            ICON "star"
            TOOLTIP "Tooltip text"
            ALERT "Static alert"
            NOTIFICATION "Static notification"
        END LAYOUT

        GRID
            COLS 2
            LABEL "Grid 1,1"
            LABEL "Grid 1,2"
            LABEL "Grid 2,1"
            LABEL "Grid 2,2"
        END GRID

        STACK
            LABEL "Stack item A"
            LABEL "Stack item B"
        END STACK

        ROW
            LABEL "Row: left"
            LABEL "Row: right"
        END ROW

        COLUMN
            LABEL "Column: top"
            LABEL "Column: bottom"
        END COLUMN

        SPLITTER
            LABEL "Splitter: left pane"
            LABEL "Splitter: right pane"
        END SPLITTER

        TREEVIEW
            LABEL "Tree root"
            LABEL "Tree child A"
            LABEL "Tree child B"
        END TREEVIEW

        DIALOG
            TITLE "Inline dialog"
            LABEL "Dialog content renders inline in this runtime"
        END DIALOG

        TOOLBAR
            MENUITEM "Toolbar: New"
            MENUITEM "Toolbar: Save"
        END TOOLBAR

        PANEL
            TITLE "Image"
            IMAGE demo_image
            ROW
                BUTTON "Load Demo Image"
                    ONCLICK LOAD_DEMO_IMAGE()
                END BUTTON
                BUTTON "Load Picked File"
                    ONCLICK LOAD_PICKED_IMAGE()
                END BUTTON
            END ROW
        END PANEL

        PANEL
            TITLE "Pickers (Browse... opens a native dialog)"
            FILEPICKER demo_file
            FOLDERPICKER demo_folder
            COLORPICKER demo_color
            BUTTON "Read Picked Paths"
                ONCLICK READ_FILES()
            END BUTTON
        END PANEL

        ROW
            BUTTON "Show Alert"
                ONCLICK SHOW_ALERT()
            END BUTTON
            BUTTON "Show Notification"
                ONCLICK SHOW_NOTIFY()
            END BUTTON
            BUTTON "Quit Application"
                ONCLICK QUIT_DEMO()
            END BUTTON
        END ROW
    END LAYOUT
END WINDOW

' --- Second window (renders as a floating dialog) ---
WINDOW Palette
    TITLE "Floating dialog demo"
    SIZE 340, 180
    LABEL "This second WINDOW renders as a floating dialog."
    BUTTON "Close (ONCLOSE fires, then the app quits)"
        ONCLICK QUIT_DEMO()
    END BUTTON
END WINDOW
