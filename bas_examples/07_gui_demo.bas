' 07_gui_demo.bas — GUI form with binding and events
DIM patient_name AS STRING = ""
DIM patient_age AS INT = 0
DIM smoke AS BOOL = FALSE
DIM ward AS STRING = "General"
DIM message AS STRING = ""

WINDOW Main
    TITLE "Patient Registration"
    SIZE 480, 360

    LAYOUT VERTICAL
        HEADING "Patient Details"

        TEXTBOX patient_name
            EXPAND TRUE
            LABEL "Patient Name"
            PLACEHOLDER "Enter name"
        END TEXTBOX

        NUMBERBOX patient_age
            EXPAND TRUE
            LABEL "Age"
            MIN 0
            MAX 120
        END NUMBERBOX

        CHECKBOX smoke
            LABEL "Smoker"
        END CHECKBOX

        DROPDOWN ward
            EXPAND TRUE
            LABEL "Ward"
            ITEMS ["General", "ICU", "Pediatric"]
        END DROPDOWN

        BUTTON "Save"
            ONCLICK SAVE_PATIENT()
        END BUTTON

        BUTTON "Clear"
            ONCLICK CLEAR_FORM()
        END BUTTON

        LABEL ""
    END LAYOUT
END WINDOW

SUB SAVE_PATIENT()
    IF patient_name = "" THEN
        GUI.ALERT("Please enter a name")
        RETURN
    END IF
    message = "Saved " + patient_name + ", age " + patient_age + ", ward " + ward
    IF smoke THEN
        message = message + " (smoker)"
    END IF
    GUI.NOTIFY(message)
END SUB

SUB CLEAR_FORM()
    patient_name = ""
    patient_age = 0
    smoke = FALSE
    ward = "General"
END SUB
