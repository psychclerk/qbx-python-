' =============================================================
' benchmark.bas — QBX performance suite
' Measures time spent on each core task and the whole program.
' Run:  python -m qbx benchmark.bas
' =============================================================

DIM total AS FLOAT = TIMER()

' ---- helper: report one task's time ------------------------------------

SUB REPORT(taskname AS STRING, t0 AS FLOAT)
    DIM el AS FLOAT = TIMER() - t0
    PRINT "  " + taskname + ": " + TOSTRING(ROUND(el * 1000, 2)) + " ms"
END SUB

' ---- task 1: integer arithmetic ----------------------------------------

t0 = TIMER()
DIM s AS FLOAT = 0
FOR i = 1 TO 200000
    s = s + i % 7
NEXT
REPORT("int arithmetic   (200k adds)", t0)

' ---- task 2: floating-point math ---------------------------------------

t0 = TIMER()
DIM f AS FLOAT = 1.0
FOR i = 1 TO 100000
    f = f * 1.0000001 + 0.5
NEXT
REPORT("float math      (100k muls)", t0)

' ---- task 3: string building -------------------------------------------

t0 = TIMER()
DIM acc AS STRING = ""
FOR i = 1 TO 5000
    acc = acc + "x"
NEXT
REPORT("string building (5k concats)", t0)

' ---- task 4: list operations -------------------------------------------

DIM lst AS LIST = []
t0 = TIMER()
FOR i = 1 TO 50000
    lst.ADD(i)
NEXT
REPORT("list adds       (50k)", t0)

t0 = TIMER()
DIM sum AS FLOAT = 0
FOR EACH v IN lst
    sum = sum + v
NEXT
REPORT("list iteration  (50k)", t0)

' ---- task 5: dict operations -------------------------------------------

DIM d AS DICT = {}
t0 = TIMER()
FOR i = 1 TO 20000
    d["k" + TOSTRING(i)] = i
NEXT
REPORT("dict inserts    (20k)", t0)

t0 = TIMER()
DIM hits AS INT = 0
FOR i = 1 TO 20000
    IF d["k" + TOSTRING(i)] != NULL THEN hits = hits + 1
NEXT
REPORT("dict lookups    (20k)", t0)

' ---- task 6: function calls --------------------------------------------

FUNCTION FIB(n AS INT) AS INT
    IF n < 2 THEN RETURN n
    RETURN FIB(n - 1) + FIB(n - 2)
END FUNCTION

t0 = TIMER()
DIM r AS INT = FIB(18)
REPORT("recursion       (FIB 18)", t0)

' ---- whole program ------------------------------------------------------

DIM grand AS FLOAT = TIMER() - total
PRINT ""
PRINT "TOTAL: " + TOSTRING(ROUND(grand * 1000, 2)) + " ms"
