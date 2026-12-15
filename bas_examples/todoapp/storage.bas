' =============================================================
' todoapp/storage.bas — JSON persistence for the task store
' =============================================================

SUB STORAGE_LOAD()
    TRY
        DIM raw AS STRING = FILE.READ(DATA_FILE)
        IF TRIM(raw) != "" THEN
            tasks = JSON.PARSE(raw)
        END IF
    CATCH e
        tasks = []
    END TRY
END SUB

SUB STORAGE_SAVE()
    FILE.WRITE(DATA_FILE, JSON.STRINGIFY(tasks))
END SUB
