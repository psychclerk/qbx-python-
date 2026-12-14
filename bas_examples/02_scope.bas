' 02_scope.bas — module/local/global scope
DIM app_name AS STRING = "Patient Manager"
GLOBAL login_count AS INT = 0
GLOBAL current_user AS STRING = "Admin"

FUNCTION LOGIN() AS BOOL
    GLOBAL login_count
    login_count = login_count + 1
    RETURN TRUE
END FUNCTION

SUB SHOW_STATUS
    PRINT "App: " + app_name
    PRINT "User: " + current_user
    PRINT "Logins: " + login_count
END SUB

LOGIN()
LOGIN()
IF LOGIN() THEN
    SHOW_STATUS()
END IF
