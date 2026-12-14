' 06_stdlib.bas — standard library tour
PRINT MATH.ABS(-5)
PRINT MATH.ROUND(3.567, 2)
PRINT MATH.FLOOR(3.9)
PRINT MATH.CEIL(3.1)
PRINT MATH.SQRT(144)
PRINT MATH.POWER(2, 10)
PRINT MATH.MIN(3, 7)
PRINT MATH.MAX(3, 7)

PRINT LEN("QBasic")
PRINT LEFT("QBasic", 2)
PRINT RIGHT("QBasic", 3)
PRINT MID("QBasic", 2, 3)
PRINT UPPER("quiet")
PRINT LOWER("LOUD")
PRINT REPLACE("a-b-c", "-", "+")
DIM parts AS LIST = SPLIT("a,b,c", ",")
PRINT JOIN(parts, "|")
PRINT INSTR("QBasic", "Basic")
PRINT CONTAINS("QBasic", "Bas")
PRINT STARTSWITH("QBasic", "QB")
PRINT ENDSWITH("QBasic", "ic")
PRINT TOINT("42") + 1
PRINT TOFLOAT("3.5") * 2
PRINT TOSTRING(99) + "!"

PRINT DATE.TODAY()
PRINT DATE.YEAR()
PRINT DATE.ADDDAYS(DATE.TODAY(), 7)

FILE.WRITE("qbx_demo.txt", "line1\n")
FILE.APPEND("qbx_demo.txt", "line2\n")
PRINT FILE.READ("qbx_demo.txt")
PRINT FILE.EXISTS("qbx_demo.txt")
FILE.DELETE("qbx_demo.txt")

DIM obj AS DICT = JSON.PARSE("{\"x\": 10, \"y\": [1, 2]}")
PRINT obj.x
PRINT JSON.STRINGIFY(obj)

PRINT SYSTEM.OS()
PRINT SYSTEM.CWD()

DIM spec AS DICT = CHART.BAR(["Mon", "Tue"], [5, 9], "Week")
PRINT spec.type
PRINT spec.values[1]

TRY
    DIM v AS INT = INT_PARSE("not a number")
    PRINT v
CATCH e
    PRINT "Invalid number: " + e
FINALLY
    PRINT "Done"
END TRY
