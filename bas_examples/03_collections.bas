' 03_collections.bas — lists and dictionaries
DIM marks AS LIST = [75, 80, 90]
marks.ADD(95)
marks.INSERT(0, 60)
marks.REMOVE(80)
PRINT marks.COUNT
PRINT marks.CONTAINS(75)
marks.SORT()
marks.REVERSE()
PRINT marks[0]
DIM last AS INT = marks.POP()
PRINT "Popped " + last

DIM person AS DICT = {"name": "Jagdish", "age": 45}
PRINT person.name
PRINT person["age"]
person.city = "Anand"
PRINT person.COUNT
PRINT person.CONTAINS("city")
DIM keys AS LIST = person.KEYS()
FOR EACH k IN keys
    PRINT k + " = " + person[k]
NEXT
person.REMOVE("age")
PRINT person.COUNT
person.CLEAR()
PRINT person.COUNT
