' =============================================================
' todoapp/logic.bas — pure task helpers: counts, next id
' =============================================================

FUNCTION COUNT_OPEN() AS INT
    DIM n AS INT = 0
    FOR EACH t IN tasks
        IF t.done = FALSE THEN n = n + 1
    NEXT
    RETURN n
END FUNCTION

FUNCTION COUNT_DONE() AS INT
    RETURN tasks.COUNT - COUNT_OPEN()
END FUNCTION

FUNCTION NEXT_ID() AS INT
    DIM mx AS INT = 0
    FOR EACH t IN tasks
        IF t.id > mx THEN mx = t.id
    NEXT
    RETURN mx + 1
END FUNCTION

FUNCTION FIND_TASK(i AS INT) AS DICT
    FOR EACH t IN tasks
        IF t.id = i THEN RETURN t
    NEXT
    RETURN NULL
END FUNCTION
