"""Extra language-feature tests for QBX (run headless)."""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from qbx import run_file  # noqa: E402
from qbx.runtime import QBXError  # noqa: E402

SRC = r'''
DIM total AS INT = 0
FOR i = 1 TO 10 STEP 2
    total = total + i
NEXT
PRINT "total=" + total

DIM fruits AS LIST = ["apple", "banana", "cherry"]
DIM found AS STRING = ""
FOR EACH f IN fruits
    IF f = "banana" THEN found = f
NEXT
PRINT "found=" + found

DIM n AS INT = 0
DO
    n = n + 1
LOOP UNTIL n >= 10
PRINT "n=" + n

DIM m AS INT = 1024
WHILE m > 1
    m = m / 2
WEND
PRINT "m=" + m

SELECT CASE 3
    CASE 1
        PRINT "one"
    CASE 2, 3
        PRINT "small"
    CASE 4 TO 9
        PRINT "range"
    CASE ELSE
        PRINT "other"
END SELECT

PRINT "tab:\there"
PRINT "He said ""hi"" to me"
PRINT "json {""k"": 1} stays"

FUNCTION FACT(x AS INT) AS INT
    IF x <= 1 THEN
        RETURN 1
    END IF
    RETURN x * FACT(x - 1)
END FUNCTION
PRINT "5!=" + FACT(5)

IF total > 20 THEN PRINT "big total" ELSE PRINT "small total"

DIM lst AS LIST = [1, 2, 3]
lst[1] = 99
PRINT lst[1]

DIM d AS DICT = {"a": 1}
d["b"] = 2
d.c = 3
PRINT d.a + d.b + d.c

TRY
    THROW "boom"
CATCH e
    PRINT "caught " + e
END TRY

WHILE TRUE
    EXIT WHILE
WEND
PRINT "after while"

PRINT GUI.YESNO("Ok?")
PRINT GUI.CONFIRM("Sure?")
PRINT "Input: " + GUI.INPUT("Name?", "Bob")
PRINT GUI.SHOWDIALOG("Nope")
PRINT GUI.SHOWWINDOW("Nope")

DIM x AS INT = 7
IF x % 2 = 0 THEN
    PRINT "even"
ELSEIF x % 2 = 1 THEN
    PRINT "odd"
END IF
PRINT NOT FALSE
PRINT (1 < 2) AND (2 < 3)
PRINT 10 % 3
PRINT 7 / 2

PRINT GUI.YESNO("Ok?")
PRINT GUI.SHOWDIALOG("Nope")

SYSTEM.CAPTURE("ON")
SYSTEM.RUN("PRINT 40 + 2")
PRINT "got: " + SYSTEM.CAPTURE("OFF")

SYSTEM.CAPTURE("ON")
TRY
    SYSTEM.RUN("PRINT oops_variable")
CATCH e
    PRINT "caught: " + e
END TRY
PRINT SYSTEM.CAPTURE("OFF")

IMPORT json
PRINT json.DUMPS([1, 2, 3])
DIM parsed = json.LOADS("{""n"": 7}")
PRINT parsed.n
FOR EACH k IN parsed.KEYS()
    PRINT "key " + k
NEXT

FROM math IMPORT sqrt
PRINT sqrt(81)

IMPORT qbx as Q
PRINT Q

TRY
    IMPORT no_such_module_xyz
CATCH e
    PRINT "import caught"
END TRY

FINDREPLACE
'''


def main():
    path = os.path.join('/tmp', 'qbx_lang_test.bas')
    with open(path, 'w') as f:
        f.write(SRC)
    buf = io.StringIO()
    code = run_file(path, headless=True, out=buf)
    out = buf.getvalue()
    expected = [
        'total=25', 'found=banana', 'n=10', 'm=1', 'small',
        'tab:\there', 'He said "hi" to me', 'json {"k": 1} stays', '5!=120',
        'big total', '99', '6', 'caught boom', 'after while', 'odd',
        'TRUE', 'TRUE', '1', '3',
        'TRUE', '[SHOWDIALOG] Nope (headless)',
        'got: 42', 'caught: Undefined variable',
        '[1, 2, 3]', '7', 'key n', '3', '<module qbx>',
        'import caught', '[FINDREPLACE] requires a GUI.',
    ]
    missing = [e for e in expected if e not in out]
    print(out)
    if code != 0 or missing:
        print('MISSING:', missing)
        raise SystemExit(1)

    # error formatting
    buf2 = io.StringIO()
    err_path = '/tmp/qbx_err_test.bas'
    with open(err_path, 'w') as f:
        f.write("PRINT undefined_thing\n")
    code2 = run_file(err_path, headless=True, out=buf2)
    print('exit code:', code2)

    print('Language tests passed.')


if __name__ == '__main__':
    main()
