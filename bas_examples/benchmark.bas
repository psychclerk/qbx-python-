' =============================================================
' benchmark.bas — QBX performance suite
' Timing via Python's time module (IMPORT), per-task report
' plus a grand total.
' Run:  python -m qbx benchmark.bas
' =============================================================

IMPORT time

DIM total AS FLOAT = time.perf_counter()

' ---- task 1: integer arithmetic (200k adds) -----------------------------

t0 = time.perf_counter()
DIM s AS FLOAT = 0
FOR i = 1 TO 200000
    s = s + i % 7
NEXT
PRINT "  int arithmetic   (200k adds): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 2: floating-point math (100k muls) ----------------------------

t0 = time.perf_counter()
DIM f AS FLOAT = 1.0
FOR i = 1 TO 100000
    f = f * 1.0000001 + 0.5
NEXT
PRINT "  float math      (100k muls): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 3: string building (5k concats) -------------------------------

t0 = time.perf_counter()
DIM acc AS STRING = ""
FOR i = 1 TO 5000
    acc = acc + "x"
NEXT
PRINT "  string building (5k concats): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 4: list adds (50k) --------------------------------------------

DIM lst AS LIST = []
t0 = time.perf_counter()
FOR i = 1 TO 50000
    lst.ADD(i)
NEXT
PRINT "  list adds       (50k): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 5: list iteration (50k) ---------------------------------------

t0 = time.perf_counter()
DIM sum AS FLOAT = 0
FOR EACH v IN lst
    sum = sum + v
NEXT
PRINT "  list iteration  (50k): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 6: dict inserts + lookups (20k each) --------------------------

DIM d AS DICT = {}
t0 = time.perf_counter()
FOR i = 1 TO 20000
    d["k" + TOSTRING(i)] = i
NEXT
PRINT "  dict inserts    (20k): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

t0 = time.perf_counter()
DIM hits AS INT = 0
FOR i = 1 TO 20000
    IF d["k" + TOSTRING(i)] != NULL THEN hits = hits + 1
NEXT
PRINT "  dict lookups    (20k): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- task 7: function-call overhead (recursive FIB 18) ------------------

FUNCTION FIB(n AS INT) AS INT
    IF n < 2 THEN RETURN n
    RETURN FIB(n - 1) + FIB(n - 2)
END FUNCTION

t0 = time.perf_counter()
DIM r AS INT = FIB(18)
PRINT "  recursion       (FIB 18): " + TOSTRING(ROUND((time.perf_counter() - t0) * 1000, 2)) + " ms"

' ---- whole program ------------------------------------------------------

PRINT ""
PRINT "TOTAL: " + TOSTRING(ROUND((time.perf_counter() - total) * 1000, 2)) + " ms"
