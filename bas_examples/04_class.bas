' 04_class.bas — classes, methods and constructors
CLASS Patient
    DIM name AS STRING
    DIM age AS INT
    DIM diagnosis AS STRING

    FUNCTION IS_ADULT() AS BOOL
        RETURN age >= 18
    END FUNCTION

    SUB DESCRIBE
        PRINT name + " (" + age + ") — " + diagnosis
    END SUB
END CLASS

CLASS Visit
    DIM patient AS STRING
    DIM fee AS FLOAT

    CONSTRUCTOR(pname AS STRING, amount AS FLOAT)
        patient = pname
        fee = amount
    END CONSTRUCTOR

    FUNCTION TOTAL() AS FLOAT
        RETURN fee * 1.18
    END FUNCTION
END CLASS

DIM p AS CLASS Patient       ' auto-instantiates a new Patient
p.name = "Amit"
p.age = 25
PRINT p.IS_ADULT()
p.DESCRIBE()

DIM q AS CLASS Patient = NEW Patient
q.name = "Meera"
q.age = 17
q.diagnosis = "Flu"
q.DESCRIBE()
PRINT q.IS_ADULT()

DIM v AS CLASS Visit = NEW Visit("Amit", 500.0)
PRINT "Visit total: " + v.TOTAL()
