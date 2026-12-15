' 08_python_import.bas — using Python modules natively from QBX
' Run:  python -m qbx bas_examples/08_python_import.bas

IMPORT json
IMPORT random AS rnd
FROM math IMPORT sqrt, pi AS PIE, floor
FROM builtins IMPORT list, sorted

' --- module member calls ----------------------------------------------
PRINT PIE
PRINT sqrt(144)
PRINT floor(3.99)

' --- Python values convert automatically ------------------------------
DIM nums AS LIST = [3, 1, 4, 1, 5]
DIM j AS STRING = json.DUMPS(nums)
PRINT j

DIM back = json.LOADS(j)
PRINT back[0] + back[4]

DIM cfg AS STRING = "{""app"": ""QBX"", ""version"": 2}"
DIM conf = json.LOADS(cfg)
PRINT conf.app
PRINT conf.version

' --- passing QBX values into Python -----------------------------------
rnd.SEED(7)
PRINT rnd.RANDINT(1, 100)

' --- iterating Python objects -----------------------------------------
DIM letters = list("abc")
FOR EACH ch IN letters
    PRINT ch
NEXT

' --- errors from Python surface as QBX errors -------------------------
TRY
    DIM bad = json.LOADS("not json")
CATCH e
    PRINT "Caught: " + e
END TRY

' --- quick sort with Python's sorted() ---------------------------------
DIM words AS LIST = ["pear", "apple", "fig"]
DIM ordered = sorted(words)
FOR EACH w IN ordered
    PRINT w
NEXT

PRINT "Python import demo done"
