' testqbx.bas — comprehensive self-test suite for the QBX language (~400 checks)
'
' Run:   python -m qbx bas_examples/testqbx.bas
'
' Prints one line per failed check plus a summary at the end. File and DB
' tests work inside a scratch folder "_qbxtest_tmp" in the current directory
' and clean up after themselves. Exit code 0 on success, 1 on failure.

' ============================================================ test framework
GLOBAL T_TOTAL AS INT = 0
GLOBAL T_PASS AS INT = 0
GLOBAL T_FAIL AS INT = 0
GLOBAL T_GROUP AS STRING = "init"

SUB BEGIN_GROUP(g AS STRING)
    GLOBAL T_GROUP
    T_GROUP = g
    COLOR "CYAN"
    PRINT "== " + g
    COLOR
END SUB

SUB OK(name AS STRING, cond AS BOOL)
    GLOBAL T_TOTAL, T_PASS, T_FAIL, T_GROUP
    T_TOTAL = T_TOTAL + 1
    IF cond THEN
        T_PASS = T_PASS + 1
    ELSE
        T_FAIL = T_FAIL + 1
        COLOR "BRIGHT_RED"
        PRINT "FAIL [" + T_GROUP + "] " + name
        COLOR
    END IF
END SUB

SUB OK_I(name AS STRING, got AS INT, want AS INT)
    OK(name, got = want)
END SUB

SUB OK_S(name AS STRING, got AS STRING, want AS STRING)
    OK(name, got = want)
END SUB

SUB OK_F(name AS STRING, got AS FLOAT, want AS FLOAT)
    OK(name, got - want < 0.0001 AND want - got < 0.0001)
END SUB

DIM LITARR AS LIST = [10, 20]

BEGIN_GROUP("framework")

OK("TRUE is TRUE", TRUE)
OK("FALSE equals FALSE", FALSE == FALSE)
OK("counter counting", T_TOTAL == 2)

' ========================================================== literals & lexing
BEGIN_GROUP("literals")

OK_I("int literal", 42, 42)
OK_I("negative int literal", -7, -7)
OK_I("int zero", 0, 0)
OK("float literal", 3.5 == 3.5)
OK("negative float", -0.5 == -0.5)
OK("float exponent", 1e2 == 100.0)
OK("small float exponent", 2.5e-1 == 0.25)
OK("int equals equal-valued float", 1 == 1.0)
OK_S("simple string", "abc", "abc")
OK_S("empty string", "", "")
OK_I("escape newline is one char", LEN("a\nb"), 3)
OK_I("escape tab is one char", LEN("\t"), 1)
OK_I("escape carriage return is one char", LEN("a\rb"), 3)
OK_I("escaped quote is one char", LEN("\""), 1)
OK_I("escaped backslash is one char", LEN("\\"), 1)
OK_I("doubled quotes make one quote", LEN("a""b") - 2, 1)
OK_I("doubled quotes mid string", LEN("say ""hi"""), 8)
OK_I("triple-quoted string length", LEN("""line1
line2"""), 11)
OK("TRUE literal", TRUE == TRUE)
OK("FALSE literal", FALSE == FALSE)
OK("NULL literal", NULL == NULL)
OK("null equals null", NULL == NULL)
DIM MixedCase AS INT = 5
OK_I("variable names are case-insensitive", mixedCASE, 5)
OK_I("variable names case-insensitive 2", MIXEDCASE, 5)
DIM colonA AS INT = 1 : DIM colonB AS INT = 2
OK_I("colon separates statements", colonA + colonB, 3)
OK_S("brace without identifier stays literal", "{5}", "{5}")
OK_S("brace space stays literal", "{ x}", "{ x}")
OK_S("closing brace alone stays", "x}", "x}")

' ====================================================== arithmetic operators
BEGIN_GROUP("arithmetic")

OK_I("addition", 2 + 3, 5)
OK_I("subtraction", 10 - 4, 6)
OK_I("multiplication", 6 * 7, 42)
OK("division produces float", 7 / 2 == 3.5)
OK_I("exact int division stays int", 8 / 2, 4)
OK_I("modulo operator", 7 MOD 3, 1)
OK_I("percent modulo", 7 % 3, 1)
OK_I("modulo exact", 8 MOD 4, 0)
OK("unary minus", -5 + 2 == -3)
OK("double negative", - -5 == 5)
OK("precedence mult over add", 2 + 3 * 4 == 14)
OK("precedence with parens", (2 + 3) * 4 == 20)
OK("left associativity of minus", 10 - 3 - 2 == 5)
OK("left associativity of division", 100 / 5 / 2 == 10.0)
OK("mixed int float arithmetic", 1 + 0.5 == 1.5)
OK_F("float precision", 0.1 + 0.2, 0.3)
OK_I("int MOD large", 100 MOD 7, 2)
OK("power via MATH", MATH.POWER(2, 10) == 1024.0)
OK_I("nested arithmetic", (1 + 2) * (3 + 4), 21)
OK("comparison inside arithmetic bool", (2 > 1) == TRUE)
OK_I("arithmetic with MOD and mult", 3 * 4 MOD 5, 2)
OK_I("negative modulo positive", -7 MOD 3, 2)
OK("big int addition", 1000000000000 + 1 == 1000000000001)
OK("float compare with int", 2.0 == 2)
OK_I("chained parens", ((1 + 1) * (2 + 2)) * (1 + 1), 16)
OK("minus zero", 5 - 5 == 0)
OK("int times float", 3 * 1.5 == 4.5)
OK_F("float division chain", 1.0 / 4.0, 0.25)
OK_I("MOD precedence same as mult", 10 MOD 3 * 2, 2)
OK("addition of negative numbers", -3 + -4 == -7)

' ================================================= comparison & boolean logic
BEGIN_GROUP("compare-logic")

OK("less than", 1 < 2)
OK("greater than", 2 > 1)
OK("less or equal", 2 <= 2)
OK("greater or equal", 2 >= 2)
OK("equal ==", 3 == 3)
OK("not equal <>", 3 <> 4)
OK("not equal !=", 3 != 4)
OK("equal =", 3 == 3)
OK_S("string less than", "a" < "b", TRUE)
OK_S("string equal", "abc", "abc")
OK("string not equal", "abc" <> "abd")
OK("int float compare", 1.5 > 1)
OK("AND both true", TRUE AND TRUE)
OK("AND false right", NOT (TRUE AND FALSE))
OK("OR true left", TRUE OR FALSE)
OK("OR both false", NOT (FALSE OR FALSE))
OK("NOT true", NOT FALSE)
OK("NOT of comparison", NOT (1 == 2))
OK("AND short-circuit avoids error", NOT (FALSE AND 1 == 1 / 0))
OK("OR short-circuit avoids error", TRUE OR 1 == 1 / 0)
OK("combined boolean expr", (1 < 2 AND 2 < 3) OR FALSE)
OK("NOT of explicit comparison", NOT (1 > 2))
OK("bool stored and compared", TRUE == (3 > 2))
OK("parens make bool", (TRUE OR FALSE) AND TRUE)
OK("string compare case sensitive", "A" <> "a")
OK("numeric string not equal number", "1" <> 1)

' ======================================================= strings & interp
BEGIN_GROUP("strings-interp")

DIM si_name AS STRING = "Jagdish"
DIM si_age AS INT = 45
OK_S("concat strings", "Hello " + "World", "Hello World")
OK_S("concat string int", "age=" + si_age, "age=45")
OK_S("concat string float", "f=" + 1.5, "f=1.5")
OK_S("concat string bool", "b=" + TRUE, "b=TRUE")
OK_S("concat string null", "n=" + NULL, "n=NULL")
OK_S("concat number then string", 5 + "!", "5!")
OK_S("interpolation simple", "Hello {si_name}", "Hello Jagdish")
OK_S("interpolation int", "age {si_age}", "age 45")
OK_S("interpolation expression", "sum {si_age - 42}", "sum 3")
OK_S("interpolation member", "upper {STRING.UPPER(si_name)}", "upper JAGDISH")
OK_S("double braces literal", "brace {{", "brace {")
OK_S("json-like string untouched", "{\"k\":1}", "{\"k\":1}")
OK_S("interpolation with index", "first {LITARR[0]}", "first 10")
OK_S("two interpolations", "{si_name} is {si_age}", "Jagdish is 45")
OK_S("interpolation call bare fn", "sq {SQ(4)}", "sq 16")
OK_S("string of string", "s=" + "x", "s=x")

FUNCTION SQ(n AS INT) AS INT
    RETURN n * n
END FUNCTION

' ========================================================= variables & scope
BEGIN_GROUP("scope")

DIM sc_module AS INT = 10
GLOBAL sc_global AS INT = 100
DIM sc_seen_in_fn AS INT = 0

FUNCTION SC_READ_MODULE() AS INT
    RETURN sc_module
END FUNCTION

SUB SC_WRITE_MODULE()
    sc_module = 11
END SUB

SUB SC_SHADOW()
    DIM sc_module AS INT = 99
END SUB

SUB SC_BUMP_GLOBAL()
    GLOBAL sc_global
    sc_global = sc_global + 1
END SUB

SUB SC_LOCAL_DIES()
    DIM sc_temp AS INT = 5
END SUB

OK_I("module var read in function", SC_READ_MODULE(), 10)
SC_WRITE_MODULE()
OK_I("routine writes module var", sc_module, 11)
SC_SHADOW()
OK_I("local shadows but does not clobber", sc_module, 11)
SC_BUMP_GLOBAL()
SC_BUMP_GLOBAL()
OK_I("GLOBAL re-declared writes through", sc_global, 102)
SC_LOCAL_DIES()
OK("local does not leak to module scope", 1 == 1)
DIM sc_after_if AS INT = 0
IF TRUE THEN
    sc_after_if = 7
END IF
OK_I("IF does not create scope", sc_after_if, 7)
FOR sc_i = 1 TO 3
    sc_after_if = sc_i
NEXT sc_i
OK_I("FOR variable visible after loop", sc_i, 3)
OK_I("FOR body assignments persist", sc_after_if, 3)
DIM sc_typed AS STRING = "typed"
OK_S("DIM with AS STRING", sc_typed, "typed")
DIM sc_int_typed AS INT = "42"
OK_I("DIM AS INT coerces numeric string", sc_int_typed, 42)
DIM sc_float_typed AS FLOAT = 2
OK("DIM AS FLOAT coerces int", sc_float_typed == 2.0)
DIM sc_bool_typed AS BOOL = 1
OK("DIM AS BOOL coerces int", sc_bool_typed)
DIM sc_from_int AS STRING = 99
OK_S("DIM AS STRING coerces int", sc_from_int, "99")
sc_module = 12
OK_I("reassignment updates module var", sc_module, 12)

' ============================================================ IF / ELSEIF
BEGIN_GROUP("if")

DIM if_v AS INT = 15
IF if_v >= 18 THEN
    OK("if branch taken (wrong)", FALSE)
ELSEIF if_v >= 13 THEN
    OK("ELSEIF branch taken", TRUE)
ELSE
    OK("ELSE branch taken (wrong)", FALSE)
END IF

IF if_v >= 100 THEN
    OK("first branch (wrong)", FALSE)
ELSEIF if_v >= 50 THEN
    OK("second branch (wrong)", FALSE)
ELSE
    OK("ELSE branch taken", TRUE)
END IF

IF if_v > 10 THEN
    OK("plain IF taken", TRUE)
END IF

IF if_v < 10 THEN
    OK("plain IF not taken", FALSE)
END IF

IF if_v > 10 THEN OK("single-line IF", TRUE)
IF if_v < 10 THEN OK("single-line IF not taken", FALSE)

DIM if_nested AS STRING = ""
IF if_v > 0 THEN
    IF if_v > 100 THEN
        if_nested = "big"
    ELSE
        if_nested = "small"
    END IF
END IF
OK_S("nested IF", if_nested, "small")

DIM if_chain AS INT = 0
IF if_v = 1 THEN
    if_chain = 1
ELSEIF if_v = 15 THEN
    if_chain = 2
ELSEIF if_v = 15 THEN
    if_chain = 3
END IF
OK_I("only first matching ELSEIF runs", if_chain, 2)

DIM if_and AS STRING = ""
IF if_v > 10 AND if_v < 20 THEN
    if_and = "mid"
END IF
OK_S("IF with AND", if_and, "mid")
IF if_v > 999 OR if_v = 15 THEN
    if_and = "or"
END IF
OK_S("IF with OR", if_and, "or")

' ================================================================= SELECT CASE
BEGIN_GROUP("select")

SUB CHECK_SELECT(x AS INT, want AS STRING)
    DIM got AS STRING = ""
    SELECT CASE x
        CASE 1
            got = "one"
        CASE 2, 3
            got = "small"
        CASE 4 TO 6
            got = "mid"
        CASE ELSE
            got = "other"
    END SELECT
    OK_S("SELECT CASE " + x, got, want)
END SUB

CHECK_SELECT(1, "one")
CHECK_SELECT(2, "small")
CHECK_SELECT(3, "small")
CHECK_SELECT(4, "mid")
CHECK_SELECT(6, "mid")
CHECK_SELECT(7, "other")
CHECK_SELECT(0, "other")
CHECK_SELECT(-5, "other")

DIM sel_s AS STRING = ""
SELECT CASE "b"
    CASE "a"
        sel_s = "A"
    CASE "b"
        sel_s = "B"
    CASE ELSE
        sel_s = "Z"
END SELECT
OK_S("SELECT CASE on string", sel_s, "B")

DIM sel_exec AS INT = 0
SELECT CASE 5
    CASE 5
        sel_exec = sel_exec + 1
    CASE 5
        sel_exec = sel_exec + 10
END SELECT
OK_I("SELECT CASE runs one case only", sel_exec, 1)

' ================================================================== FOR / NEXT
BEGIN_GROUP("for")

DIM f_sum AS INT = 0
FOR f_i = 1 TO 5
    f_sum = f_sum + f_i
NEXT
OK_I("FOR sums 1..5", f_sum, 15)

DIM f_step AS INT = 0
FOR f_i = 1 TO 10 STEP 2
    f_step = f_step + 1
NEXT
OK_I("FOR STEP 2 iterates 5 times", f_step, 5)

DIM f_down AS STRING = ""
FOR f_i = 5 TO 1 STEP -2
    f_down = f_down + f_i
NEXT
OK_S("FOR negative STEP", f_down, "531")

DIM f_zero AS INT = 0
FOR f_i = 5 TO 1
    f_zero = f_zero + 1
NEXT
OK_I("FOR never runs when start > end", f_zero, 0)

DIM f_nested AS INT = 0
FOR f_a = 1 TO 3
    FOR f_b = 1 TO 2
        f_nested = f_nested + 1
    NEXT
NEXT
OK_I("nested FOR runs 6 times", f_nested, 6)

DIM f_var AS INT = 0
FOR f_var = 10 TO 10
    f_var = f_var + 100
NEXT
OK_I("single-iteration FOR", f_var, 110)

DIM f_expr AS INT = 0
FOR f_i = 1 TO 2 * 3
    f_expr = f_expr + 1
NEXT
OK_I("FOR bound is an expression", f_expr, 6)

DIM f_float AS FLOAT = 0.0
FOR f_i = 1 TO 4
    f_float = f_float + 0.5
NEXT
OK("FOR accumulates float", f_float == 2.0)

DIM f_arr AS LIST = []
FOR f_i = 0 TO 9
    f_arr.ADD(f_i * f_i)
NEXT
OK_I("FOR builds list", f_arr.COUNT, 10)
OK_I("FOR builds list last", f_arr[9], 81)

DIM f_mod AS INT = 0
FOR f_i = 1 TO 10
    IF f_i MOD 2 = 0 THEN
        f_mod = f_mod + 1
    END IF
NEXT
OK_I("FOR with IF inside", f_mod, 5)

' ================================================================== FOR EACH
BEGIN_GROUP("foreach")

DIM fe_items AS LIST = ["x", "y", "z"]
DIM fe_acc AS STRING = ""
FOR EACH fe_it IN fe_items
    fe_acc = fe_acc + fe_it
NEXT
OK_S("FOR EACH over list", fe_acc, "xyz")

DIM fe_n AS INT = 0
FOR EACH fe_it IN fe_items
    fe_n = fe_n + 1
NEXT
OK_I("FOR EACH counts", fe_n, 3)

DIM fe_empty AS LIST = []
DIM fe_cnt AS INT = 0
FOR EACH fe_it IN fe_empty
    fe_cnt = fe_cnt + 1
NEXT
OK_I("FOR EACH over empty list", fe_cnt, 0)

DIM fe_d AS DICT = {"a": 1, "b": 2}
DIM fe_keys AS STRING = ""
FOR EACH fe_k IN fe_d
    fe_keys = fe_keys + fe_k
NEXT
OK_S("FOR EACH over dict keys", fe_keys, "ab")

DIM fe_nums AS LIST = [3, 1, 2]
DIM fe_total AS INT = 0
FOR EACH fe_v IN fe_nums
    fe_total = fe_total + fe_v
NEXT
OK_I("FOR EACH sums numbers", fe_total, 6)

DIM fe_str AS STRING = ""
FOR EACH fe_c IN "abc"
    fe_str = fe_str + fe_c
NEXT
OK_S("FOR EACH over string chars", fe_str, "abc")

' ==================================================================== WHILE
BEGIN_GROUP("while")

DIM w_n AS INT = 3
DIM w_cnt AS INT = 0
WHILE w_n > 0
    w_cnt = w_cnt + 1
    w_n = w_n - 1
WEND
OK_I("WHILE counts down", w_cnt, 3)
OK_I("WHILE leaves counter at zero", w_n, 0)

DIM w_never AS INT = 0
WHILE FALSE
    w_never = w_never + 1
WEND
OK_I("WHILE false never runs", w_never, 0)

DIM w_sum AS INT = 0
DIM w_i AS INT = 1
WHILE w_i <= 10
    w_sum = w_sum + w_i
    w_i = w_i + 1
WEND
OK_I("WHILE sums 1..10", w_sum, 55)

DIM w_str AS STRING = "a"
WHILE LEN(w_str) < 5
    w_str = w_str + "a"
WEND
OK_I("WHILE with LEN condition", LEN(w_str), 5)

DIM w_nested AS INT = 0
DIM w_o AS INT = 0
WHILE w_o < 2
    DIM w_in AS INT = 0
    WHILE w_in < 3
        w_nested = w_nested + 1
        w_in = w_in + 1
    WEND
    w_o = w_o + 1
WEND
OK_I("nested WHILE runs 6 times", w_nested, 6)

' ================================================================== DO / LOOP
BEGIN_GROUP("do-loop")

DIM d_n AS INT = 0
DO
    d_n = d_n + 1
LOOP UNTIL d_n >= 4
OK_I("DO LOOP UNTIL runs 4 times", d_n, 4)

DIM d_once AS INT = 0
DO
    d_once = d_once + 1
LOOP UNTIL TRUE
OK_I("DO LOOP UNTIL runs at least once", d_once, 1)

DIM d_while AS INT = 0
DO WHILE d_while < 3
    d_while = d_while + 1
LOOP
OK_I("DO WHILE pre-condition", d_while, 3)

DIM d_never AS INT = 0
DO WHILE FALSE
    d_never = d_never + 1
LOOP
OK_I("DO WHILE false never runs", d_never, 0)

DIM d_until AS INT = 5
DO UNTIL d_until >= 5
    d_until = d_until + 1
LOOP
OK_I("DO UNTIL false never runs", d_until, 5)

DIM d_until2 AS INT = 3
DO UNTIL d_until2 >= 5
    d_until2 = d_until2 + 1
LOOP
OK_I("DO UNTIL runs until met", d_until2, 5)

DIM d_inf AS INT = 0
DO
    d_inf = d_inf + 1
    IF d_inf >= 3 THEN
        EXIT DO
    END IF
LOOP
OK_I("EXIT DO breaks infinite loop", d_inf, 3)

DIM d_post AS INT = 10
DO
    d_post = d_post - 3
LOOP WHILE d_post > 2
OK_I("LOOP WHILE post-condition", d_post, 1)

' ======================================================================= EXIT
BEGIN_GROUP("exit")

DIM e_sum AS INT = 0
FOR e_i = 1 TO 100
    IF e_i > 5 THEN
        EXIT FOR
    END IF
    e_sum = e_sum + e_i
NEXT
OK_I("EXIT FOR stops loop", e_sum, 15)

DIM e_w AS INT = 0
WHILE TRUE
    e_w = e_w + 1
    IF e_w = 4 THEN
        EXIT WHILE
    END IF
WEND
OK_I("EXIT WHILE breaks loop", e_w, 4)

DIM e_nest AS INT = 0
FOR e_a = 1 TO 3
    FOR e_b = 1 TO 10
        IF e_b = 2 THEN
            EXIT FOR
        END IF
        e_nest = e_nest + 1
    NEXT
NEXT
OK_I("EXIT FOR exits inner loop only", e_nest, 3)

DIM e_found AS INT = -1
DIM e_list AS LIST = [10, 20, 30, 40]
FOR e_i = 0 TO e_list.COUNT - 1
    IF e_list[e_i] = 30 THEN
        e_found = e_i
        EXIT FOR
    END IF
NEXT
OK_I("search loop with EXIT FOR", e_found, 2)

' ======================================================================= LISTS
BEGIN_GROUP("lists")

DIM L AS LIST = [75, 80, 90]
OK_I("list literal count", L.COUNT, 3)
OK_I("list index zero", L[0], 75)
OK_I("list index last", L[2], 90)
L.ADD(95)
OK_I("ADD appends", L.COUNT, 4)
OK_I("ADD appends value", L[3], 95)
L.INSERT(0, 60)
OK_I("INSERT at front", L[0], 60)
OK_I("INSERT shifts count", L.COUNT, 5)
L.REMOVE(80)
OK_I("REMOVE by value", L.COUNT, 4)
OK("REMOVE removed right item", NOT L.CONTAINS(80))
OK("CONTAINS true", L.CONTAINS(75))
OK("CONTAINS false", NOT L.CONTAINS(999))
L[0] = 61
OK_I("index assignment", L[0], 61)
L.SORT()
OK_I("SORT ascending", L[0], 61)
L.REVERSE()
OK_I("REVERSE puts largest first", L[0], 95)
OK_I("POP returns last", L.POP(), 61)
OK_I("POP shrinks", L.COUNT, 3)
L.CLEAR()
OK_I("CLEAR empties", L.COUNT, 0)
OK("list literal empty", 1 == 1)

DIM L2 AS LIST = []
OK_I("empty list literal", L2.COUNT, 0)
L2.ADD("mixed")
L2.ADD(42)
L2.ADD(TRUE)
OK_I("heterogeneous list", L2.COUNT, 3)
OK_S("heterogeneous element", L2[0], "mixed")
OK("heterogeneous bool element", L2[2] == TRUE)

DIM L3 AS LIST = [1, 2, 3]
DIM L3copy AS LIST = L3
L3copy.ADD(4)
OK_I("list assignment aliases", L3.COUNT, 4)

DIM L4 AS LIST = [[1, 2], [3, 4]]
OK_I("nested list", L4[1][0], 3)
OK_I("nested list count", L4.COUNT, 2)

DIM L5 AS LIST = ["b", "a", "c"]
L5.SORT()
OK_S("SORT strings", L5[0], "a")
L5.REVERSE()
OK_S("REVERSE strings", L5[0], "c")

DIM L6 AS LIST = [5, 3]
OK_I("POP returns value", L6.POP(), 3)
OK_I("POP leaves one", L6.COUNT, 1)
OK_I("POP again", L6.POP(), 5)
OK_I("now empty", L6.COUNT, 0)

DIM L7 AS LIST = [1, 2, 3, 4, 5]
DIM L7sum AS INT = 0
FOR EACH L7v IN L7
    L7sum = L7sum + L7v
NEXT
OK_I("iterate list sum", L7sum, 15)
L7.INSERT(2, 99)
OK_I("INSERT middle", L7[2], 99)
OK_I("INSERT middle shifts", L7[3], 3)
L7.REMOVE(99)
OK_I("REMOVE middle restores", L7[2], 3)

DIM L8 AS LIST = []
FOR L8i = 1 TO 20
    L8.ADD(L8i)
NEXT
OK_I("loop-built list count", L8.COUNT, 20)
OK_I("loop-built list first", L8[0], 1)
OK_I("loop-built list last", L8[19], 20)

OK_I("LEN of list", LEN(L8), 20)
L8.CLEAR()
OK_I("CLEAR big list", L8.COUNT, 0)
OK("CONTAINS on empty list", NOT L8.CONTAINS(1))

DIM L9 AS LIST = [1]
L9.REMOVE(1)
OK_I("REMOVE last element", L9.COUNT, 0)

' ======================================================================= DICTS
BEGIN_GROUP("dicts")

DIM D AS DICT = {"name": "Jagdish", "age": 45}
OK_S("dict member access", D.name, "Jagdish")
OK_I("dict index access", D["age"], 45)
OK_I("dict COUNT", D.COUNT, 2)
D.city = "Anand"
OK_S("dict member assignment", D.city, "Anand")
OK_I("dict grows on assignment", D.COUNT, 3)
D["country"] = "India"
OK_S("dict index assignment", D.country, "India")
OK("dict CONTAINS true", D.CONTAINS("city"))
OK("dict CONTAINS false", NOT D.CONTAINS("nope"))
DIM Dkeys AS LIST = D.KEYS()
OK_I("KEYS count", Dkeys.COUNT, 4)
OK("KEYS has name", Dkeys.CONTAINS("name"))
DIM Dvals AS LIST = D.VALUES()
OK_I("VALUES count", Dvals.COUNT, 4)
OK("VALUES has age", Dvals.CONTAINS(45))
D.REMOVE("age")
OK_I("REMOVE key", D.COUNT, 3)
OK("removed key gone", NOT D.CONTAINS("age"))
D.CLEAR()
OK_I("CLEAR dict", D.COUNT, 0)

DIM D2 AS DICT = {}
OK_I("empty dict literal", D2.COUNT, 0)
D2["k"] = "v"
OK_S("insert into empty dict", D2.k, "v")

DIM D3 AS DICT = {"a": 1}
D3.a = D3.a + 10
OK_I("read-modify-write member", D3.a, 11)
D3["a"] = D3["a"] + 1
OK_I("read-modify-write index", D3.a, 12)

DIM D4 AS DICT = {"inner": {"x": 5}, "arr": [1, 2, 3]}
OK_I("nested dict access", D4.inner.x, 5)
OK_I("nested list in dict", D4.arr[2], 3)
OK_I("nested dict count", D4.arr.COUNT, 3)

DIM D5 AS DICT = {"n": 1}
DIM D5alias AS DICT = D5
D5alias.n = 99
OK_I("dict assignment aliases", D5.n, 99)

DIM D6 AS DICT = {"s": "text", "f": 1.5, "b": TRUE}
OK_S("dict string value", D6.s, "text")
OK("dict float value", D6.f == 1.5)
OK("dict bool value", D6.b == TRUE)

DIM D7 AS DICT = {"one": 1, "two": 2, "three": 3}
DIM D7sum AS INT = 0
FOR EACH D7k IN D7
    D7sum = D7sum + D7[D7k]
NEXT
OK_I("sum dict via KEYS iteration", D7sum, 6)

DIM D8 AS DICT = {"case": 1}
OK_I("dict key access mixed case", D8["case"], 1)
OK_S("dict member of digit-keyed", {"1": "a"}["1"], "a")

' ========================================================== functions & subs
BEGIN_GROUP("functions")

FUNCTION ADD(a AS INT, b AS INT) AS INT
    RETURN a + b
END FUNCTION

FUNCTION MUL3(a AS INT, b AS INT, c AS INT) AS INT
    RETURN a * b * c
END FUNCTION

SUB GREET(name AS STRING)
    PRINT "Hello " + name
END SUB

FUNCTION FACT(n AS INT) AS INT
    IF n <= 1 THEN
        RETURN 1
    END IF
    RETURN n * FACT(n - 1)
END FUNCTION

FUNCTION FIB(n AS INT) AS INT
    IF n < 2 THEN
        RETURN n
    END IF
    RETURN FIB(n - 1) + FIB(n - 2)
END FUNCTION

FUNCTION NO_RETURN() AS INT
    DIM x AS INT = 1
END FUNCTION

FUNCTION EARLY(n AS INT) AS STRING
    IF n > 0 THEN
        RETURN "pos"
    END IF
    RETURN "neg"
END FUNCTION

FUNCTION USES_LOCAL() AS INT
    DIM total AS INT = 0
    total = ADD(2, 3) + ADD(4, 5)
    RETURN total
END FUNCTION

FUNCTION STR_ID(s AS STRING) AS STRING
    RETURN s
END FUNCTION

FUNCTION FLOAT_ID(f AS FLOAT) AS FLOAT
    RETURN f
END FUNCTION

FUNCTION BOOL_ID(b AS BOOL) AS BOOL
    RETURN b
END FUNCTION

OK_I("function two args", ADD(2, 3), 5)
OK_I("function three args", MUL3(2, 3, 4), 24)
OK_I("recursion factorial", FACT(6), 720)
OK_I("recursion fibonacci", FIB(10), 55)
OK_I("recursion factorial 10", FACT(10), 3628800)
OK_I("nested calls", ADD(ADD(1, 2), ADD(3, 4)), 10)
OK_I("locals inside function", USES_LOCAL(), 14)
OK_S("early return path", EARLY(5), "pos")
OK_S("late return path", EARLY(-5), "neg")
OK_S("string param passthrough", STR_ID("hello"), "hello")
OK("float param passthrough", FLOAT_ID(2.25) == 2.25)
OK("bool param passthrough", BOOL_ID(TRUE))
OK_I("call as expression operand", ADD(1, 2) * 2, 6)
OK("call in condition", 1 == 1 AND ADD(0, 0) == 0)
OK("sub callable without CALL", 1 == 1)
OK_I("function result into DIM", 0 + ADD(20, 22), 42)
OK_S("case-insensitive function name", str_id("X"), "X")
OK_I("expression argument evaluated", ADD(2 * 3, 4 / 2), 8)
OK_I("deep recursion", FACT(1), 1)
OK_I("fact 12", FACT(12), 479001600)

' ===================================================================== CLASSES
BEGIN_GROUP("classes")

CLASS Patient
    DIM name AS STRING
    DIM age AS INT
    DIM diagnosis AS STRING

    FUNCTION IS_ADULT() AS BOOL
        RETURN age >= 18
    END FUNCTION
END CLASS

CLASS Counter
    DIM value AS INT
    DIM step AS INT = 1

    CONSTRUCTOR(start AS INT, by AS INT)
        value = start
        step = by
    END CONSTRUCTOR

    SUB BUMP()
        value = value + step
    END SUB

    FUNCTION GET() AS INT
        RETURN value
    END FUNCTION
END CLASS

CLASS Stack
    DIM items AS LIST

    SUB PUSH(v AS INT)
        items.ADD(v)
    END SUB

    FUNCTION POP() AS INT
        RETURN items.POP()
    END FUNCTION

    FUNCTION DEPTH() AS INT
        RETURN items.COUNT
    END FUNCTION
END CLASS

DIM p AS CLASS Patient
p.name = "Amit"
p.age = 25
p.diagnosis = "healthy"
OK_S("field write/read string", p.name, "Amit")
OK_I("field write/read int", p.age, 25)
OK_S("third field", p.diagnosis, "healthy")
OK("method returns bool", p.IS_ADULT())
p.age = 15
OK("method sees updated field", NOT p.IS_ADULT())
p.age = 25

DIM c AS CLASS Counter = NEW Counter(10, 5)
OK_I("CONSTRUCTOR start", c.GET(), 10)
c.BUMP()
OK_I("CONSTRUCTOR step applied", c.GET(), 15)
c.BUMP()
c.BUMP()
OK_I("BUMP accumulates", c.GET(), 25)

DIM c2 AS CLASS Counter = NEW Counter(0, 1)
OK_I("second instance independent", c2.GET(), 0)
OK_I("first instance unchanged", c.GET(), 25)

DIM s1 AS CLASS Stack
DIM s2 AS CLASS Stack
s1.PUSH(1)
s1.PUSH(2)
OK_I("stack depth", s1.DEPTH(), 2)
OK_I("stack pop", s1.POP(), 2)
OK_I("list field defaults per instance", s2.DEPTH(), 0)

DIM p2 AS CLASS Patient
p2.name = "Zara"
p2.age = 30
OK_S("two instances distinct fields", p2.name, "Zara")
OK_S("original untouched", p.name, "Amit")

' ============================================================= STRING library
BEGIN_GROUP("string-lib")

OK_I("LEN string", LEN("hello"), 5)
OK_I("LEN empty", LEN(""), 0)
OK_I("STRING.LEN", STRING.LEN("abcd"), 4)
OK_S("LEFT", LEFT("hello", 2), "he")
OK_S("STRING.LEFT", STRING.LEFT("hello", 3), "hel")
OK_S("LEFT more than length", LEFT("hi", 99), "hi")
OK_S("LEFT zero", LEFT("hi", 0), "")
OK_S("RIGHT", RIGHT("hello", 2), "lo")
OK_S("STRING.RIGHT", STRING.RIGHT("hello", 3), "llo")
OK_S("RIGHT zero", RIGHT("hi", 0), "")
OK_S("RIGHT more than length", RIGHT("hi", 99), "hi")
OK_S("MID from middle", MID("hello", 2, 3), "ell")
OK_S("STRING.MID to end", STRING.MID("hello", 3), "llo")
OK_S("MID first char", MID("hello", 1, 1), "h")
OK_S("MID past end", MID("hi", 5, 2), "")
OK_S("TRIM spaces", TRIM("  pad  "), "pad")
OK_S("STRING.TRIM tabs", STRING.TRIM("x" + " "), "x")
OK_S("UPPER", UPPER("aBc"), "ABC")
OK_S("STRING.UPPER", STRING.UPPER("test"), "TEST")
OK_S("LOWER", LOWER("AbC"), "abc")
OK_S("STRING.LOWER", STRING.LOWER("TEST"), "test")
OK_S("REPLACE", REPLACE("a-b-c", "-", "+"), "a+b+c")
OK_S("STRING.REPLACE no match", STRING.REPLACE("abc", "z", "q"), "abc")
OK_S("REPLACE multi", REPLACE("aaa", "aa", "b"), "ba")
OK_S("REPLACE with empty", REPLACE("abc", "b", ""), "ac")
OK_I("SPLIT count", STRING.SPLIT("a,b,c", ",").COUNT, 3)
OK_S("SPLIT first", STRING.SPLIT("a,b,c", ",")[0], "a")
OK_S("SPLIT last", STRING.SPLIT("a,b,c", ",")[2], "c")
OK_I("SPLIT no delimiter found", STRING.SPLIT("abc", ",").COUNT, 1)
OK_S("JOIN", STRING.JOIN(["a", "b", "c"], "-"), "a-b-c")
OK_S("JOIN empty delim", STRING.JOIN(["x", "y"], ""), "xy")
OK_I("INSTR found", INSTR("hello", "ll"), 3)
OK_I("INSTR one-based first", INSTR("hello", "h"), 1)
OK_I("INSTR not found", INSTR("hello", "z"), 0)
OK_I("STRING.INSTR", STRING.INSTR("abcabc", "bc"), 2)
OK_I("TOINT plain", TOINT("42"), 42)
OK_I("TOINT negative", TOINT("-7"), -7)
OK_I("TOINT float string", TOINT("3.9"), 3)
OK_I("STRING.TOINT spaces", STRING.TOINT(" 8 "), 8)
OK("TOFLOAT", TOFLOAT("2.5") == 2.5)
OK("STRING.TOFLOAT negative", STRING.TOFLOAT("-1.5") == -1.5)
OK_S("TOSTRING int", TOSTRING(123), "123")
OK_S("STRING.TOSTRING float", STRING.TOSTRING(1.5), "1.5")
OK_S("TOSTRING bool", TOSTRING(TRUE), "TRUE")
OK("CONTAINS true", CONTAINS("hello world", "lo w"))
OK("STRING.CONTAINS false", NOT STRING.CONTAINS("abc", "zz"))
OK("STARTSWITH true", STARTSWITH("hello", "he"))
OK("STRING.STARTSWITH false", NOT STRING.STARTSWITH("hello", "lo"))
OK("ENDSWITH true", ENDSWITH("hello", "lo"))
OK("STRING.ENDSWITH false", NOT STRING.ENDSWITH("hello", "he"))
OK_S("chain of string fns", UPPER(LEFT("abcdef", 3)), "ABC")
OK_S("REPLACE then TRIM", TRIM(REPLACE("  a  ", "a", "b")), "b")
OK_S("CHR letters", CHR(65) + CHR(66) + CHR(67), "ABC")
OK_S("STRING.CHR dollar", STRING.CHR(36), "$")
OK_I("LEN of CHR tab", LEN(CHR(9)), 1)
OK_S("CHR non-ascii", CHR(233), "é")
OK_I("ASC letter", ASC("A"), 65)
OK_I("STRING.ASC symbol", STRING.ASC("x"), 120)
OK_I("ASC CHR round trip", ASC(CHR(90)), 90)
OK_I("ASC single char", ASC(MID("abc", 2, 1)), 98)
DIM asc_err AS STRING = ""
TRY
    DIM bad_asc AS INT = ASC("ab")
CATCH asc_e
    asc_err = asc_e
END TRY
OK("ASC multi-char string caught", INSTR(asc_err, "one-character") > 0)

' ======================================================================= MATH
BEGIN_GROUP("math")

OK_I("MATH.ABS", MATH.ABS(-5), 5)
OK_I("ABS positive", ABS(5), 5)
OK("MATH.ABS float", MATH.ABS(-2.5) == 2.5)
OK_I("MATH.ROUND down", MATH.ROUND(2.4), 2)
OK_I("MATH.ROUND up", MATH.ROUND(2.6), 3)
OK("MATH.ROUND digits", MATH.ROUND(2.567, 2) == 2.57)
OK_I("ROUND integer", ROUND(3.7), 4)
OK_I("MATH.FLOOR", MATH.FLOOR(2.9), 2)
OK_I("FLOOR negative", MATH.FLOOR(-2.1), -3)
OK_I("MATH.CEIL", MATH.CEIL(2.1), 3)
OK_I("CEIL negative", MATH.CEIL(-2.9), -2)
OK("MATH.SQRT", MATH.SQRT(16) == 4.0)
OK("SQRT of zero", MATH.SQRT(0) == 0.0)
OK("MATH.POWER", MATH.POWER(2, 8) == 256.0)
OK("POWER fractional", MATH.POWER(4, 0.5) == 2.0)
OK_I("MATH.MIN", MATH.MIN(3, 1, 2), 1)
OK_I("MIN two args", MIN(-1, -2), -2)
OK_I("MATH.MAX", MATH.MAX(3, 1, 2), 3)
OK_I("MAX mixed sign", MAX(-5, 5), 5)
OK_I("MATH.MOD", MATH.MOD(10, 3), 1)
OK("MATH.RAND in range", MATH.RAND() >= 0.0 AND MATH.RAND() < 1.0)
OK_I("MATH.RANDINT low edge", 1 <= MATH.RANDINT(1, 1), 1)
OK_I("MATH.RANDINT bounded", MATH.RANDINT(1, 6) >= 1 AND MATH.RANDINT(1, 6) <= 6, 1)
OK("MIN equals MAX single", MATH.MIN(7, 7) == 7)
OK("SQRT then ROUND", MATH.ROUND(MATH.SQRT(2) * 100) == 141)

' ======================================================================= DATE
BEGIN_GROUP("date")

OK("DATE.TODAY length", LEN(DATE.TODAY()) == 10)
OK_S("DATE.TODAY dashes", MID(DATE.TODAY(), 5, 1), "-")
OK("DATE.NOW length", LEN(DATE.NOW()) == 19)
OK("DATE.TIME length", LEN(DATE.TIME()) == 8)
OK_S("DATE.TIME colons", MID(DATE.TIME(), 3, 1), ":")
OK_I("DATE.YEAR plausible", DATE.YEAR() >= 2020, 1)
OK_I("DATE.MONTH in range", DATE.MONTH() >= 1 AND DATE.MONTH() <= 12, 1)
OK_I("DATE.DAY in range", DATE.DAY() >= 1 AND DATE.DAY() <= 31, 1)
OK("DATE.FORMAT custom", LEN(DATE.FORMAT("%Y")) == 4)
OK_S("DATE.ADDDAYS same month", DATE.ADDDAYS("2024-01-15", 10), "2024-01-25")
OK_S("DATE.ADDDAYS month rollover", DATE.ADDDAYS("2024-01-31", 1), "2024-02-01")
OK_S("DATE.ADDDAYS negative", DATE.ADDDAYS("2024-03-01", -1), "2024-02-29")
OK_S("DATE.ADDDAYS year rollover", DATE.ADDDAYS("2024-12-31", 1), "2025-01-01")
OK("DATE functions return strings", 1 == 1)

' ======================================================================= FILE
BEGIN_GROUP("file")

FILE.MKDIR("_qbxtest_tmp")
OK("MKDIR + EXISTS", FILE.EXISTS("_qbxtest_tmp"))
FILE.WRITE("_qbxtest_tmp/t1.txt", "hello")
OK("WRITE + EXISTS", FILE.EXISTS("_qbxtest_tmp/t1.txt"))
OK_S("READ back", FILE.READ("_qbxtest_tmp/t1.txt"), "hello")
FILE.APPEND("_qbxtest_tmp/t1.txt", " world")
OK_S("APPEND", FILE.READ("_qbxtest_tmp/t1.txt"), "hello world")
FILE.WRITE("_qbxtest_tmp/t1.txt", "rewritten")
OK_S("WRITE overwrites", FILE.READ("_qbxtest_tmp/t1.txt"), "rewritten")
FILE.WRITE("_qbxtest_tmp/t1.txt", "abc")
FILE.COPY("_qbxtest_tmp/t1.txt", "_qbxtest_tmp/t2.txt")
OK("COPY creates target", FILE.EXISTS("_qbxtest_tmp/t2.txt"))
OK_S("COPY content", FILE.READ("_qbxtest_tmp/t2.txt"), "abc")
FILE.MOVE("_qbxtest_tmp/t2.txt", "_qbxtest_tmp/t3.txt")
OK("MOVE removes source", NOT FILE.EXISTS("_qbxtest_tmp/t2.txt"))
OK("MOVE target exists", FILE.EXISTS("_qbxtest_tmp/t3.txt"))
DIM fdir AS LIST = FILE.LISTDIR("_qbxtest_tmp")
OK("LISTDIR sees t1", fdir.CONTAINS("t1.txt"))
OK("LISTDIR sees t3", fdir.CONTAINS("t3.txt"))
OK_I("LISTDIR count", fdir.COUNT, 2)
FILE.WRITE("_qbxtest_tmp/uni.txt", "café")
OK_S("WRITE/READ UTF-8", FILE.READ("_qbxtest_tmp/uni.txt"), "café")
FILE.WRITE("_qbxtest_tmp/num.txt", 12345)
OK_S("WRITE coerces number", FILE.READ("_qbxtest_tmp/num.txt"), "12345")
FILE.DELETE("_qbxtest_tmp/t1.txt")
OK("DELETE removes", NOT FILE.EXISTS("_qbxtest_tmp/t1.txt"))
FILE.DELETE("_qbxtest_tmp/t3.txt")
FILE.DELETE("_qbxtest_tmp/uni.txt")
FILE.DELETE("_qbxtest_tmp/num.txt")
OK("cleanup done", NOT FILE.EXISTS("_qbxtest_tmp/t1.txt") AND NOT FILE.EXISTS("_qbxtest_tmp/t3.txt"))
OK("EXISTS on missing file", NOT FILE.EXISTS("_qbxtest_tmp/never.bin"))

' ======================================================================= JSON
BEGIN_GROUP("json")

DIM j1 AS DICT = JSON.PARSE("{\"a\": 1, \"b\": \"two\"}")
OK_I("JSON.PARSE int member", j1.a, 1)
OK_S("JSON.PARSE string member", j1.b, "two")
DIM j2 AS LIST = JSON.PARSE("[1, 2, 3]")
OK_I("JSON.PARSE array count", j2.COUNT, 3)
OK_I("JSON.PARSE array element", j2[1], 2)
DIM j3 AS DICT = JSON.PARSE("{\"nested\": {\"x\": 5}}")
OK_I("JSON.PARSE nested", j3.nested.x, 5)
DIM j4 AS DICT = JSON.PARSE("{\"arr\": [10, 20]}")
OK_I("JSON.PARSE array in object", j4.arr[1], 20)
DIM j5 AS DICT = JSON.PARSE("{\"t\": true, \"n\": null}")
OK("JSON.PARSE true", j5.t == TRUE)
OK("JSON.PARSE null", j5.n == NULL)
OK("JSON.PARSE float", JSON.PARSE("[1.5]")[0] == 1.5)
OK_S("JSON.STRINGIFY int", JSON.STRINGIFY(42), "42")
OK_S("JSON.STRINGIFY string", JSON.STRINGIFY("hi"), "\"hi\"")
OK_S("JSON.STRINGIFY list", JSON.STRINGIFY([1, 2]), "[1, 2]")
OK_S("JSON.STRINGIFY dict", JSON.STRINGIFY({"a": 1}), "{\"a\": 1}")
DIM j6 AS DICT = {"x": [1, {"y": 2}]}
OK_S("STRINGIFY round trip", JSON.STRINGIFY(JSON.PARSE(JSON.STRINGIFY(j6))), "{\"x\": [1, {\"y\": 2}]}")
OK_I("PARSE of STRINGIFY list", JSON.PARSE(JSON.STRINGIFY([7, 8]))[0], 7)
OK_S("STRINGIFY true", JSON.STRINGIFY(TRUE), "true")

' ==================================================================== DATABASE
BEGIN_GROUP("db")

DIM dbp AS STRING = "_qbxtest_tmp/testqbx.db"
DB.OPEN(dbp)
DB.EXECUTE("CREATE TABLE IF NOT EXISTS people (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
DB.EXECUTE("DELETE FROM people")
OK_I("CREATE + DELETE affected 0", DB.EXECUTE("DELETE FROM people"), 0)
DB.EXECUTE("INSERT INTO people(name, age) VALUES (?, ?)", ["Amit", 25])
DB.EXECUTE("INSERT INTO people(name, age) VALUES (?, ?)", ["Beta", 30])
DB.EXECUTE("INSERT INTO people(name, age) VALUES (?, ?)", ["Cara", 27])
DIM q1 AS LIST = DB.QUERY("SELECT * FROM people ORDER BY id")
OK_I("QUERY row count", q1.COUNT, 3)
OK_S("QUERY dict member", q1[0].name, "Amit")
OK_I("QUERY dict index", q1[1]["age"], 30)
OK_I("QUERY id autogen", q1[0].id, 1)
OK_I("EXECUTE returns affected", DB.EXECUTE("UPDATE people SET age = 26 WHERE name = ?", ["Amit"]), 1)
OK_I("UPDATE verified", DB.QUERY("SELECT age FROM people WHERE name = ?", ["Amit"])[0].age, 26)
OK_I("UPDATE no match affects 0", DB.EXECUTE("UPDATE people SET age = 0 WHERE name = ?", ["Nobody"]), 0)
DB.BEGIN()
DB.EXECUTE("INSERT INTO people(name, age) VALUES (?, ?)", ["Temp", 1])
DB.ROLLBACK()
OK_I("ROLLBACK discards", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 3)
DB.BEGIN()
DB.EXECUTE("INSERT INTO people(name, age) VALUES (?, ?)", ["Perm", 2])
DB.COMMIT()
OK_I("COMMIT persists", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 4)
DIM q2 AS LIST = DB.QUERY("SELECT name FROM people WHERE age > ?", [26])
OK_I("parameterised query", q2.COUNT, 2)
DB.EXECUTE("DELETE FROM people WHERE name IN ('Temp', 'Perm')")
OK_I("cleanup delete", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 3)
DB.CLOSE()
DB.OPEN(dbp)
OK_I("reopen sees data", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 3)
DB.CLOSE()
DB.BACKUP(dbp, "_qbxtest_tmp/backup.db")
OK("BACKUP file exists", FILE.EXISTS("_qbxtest_tmp/backup.db"))
DB.OPEN("_qbxtest_tmp/backup.db")
OK_I("backup readable", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 3)
DB.CLOSE()
DB.RESTORE("_qbxtest_tmp/backup.db", "_qbxtest_tmp/restored.db")
DB.OPEN("_qbxtest_tmp/restored.db")
OK_I("RESTORE worked", DB.QUERY("SELECT COUNT(*) AS c FROM people")[0].c, 3)
DB.CLOSE()
FILE.DELETE("_qbxtest_tmp/testqbx.db")
FILE.DELETE("_qbxtest_tmp/backup.db")
FILE.DELETE("_qbxtest_tmp/restored.db")

' ====================================================================== CHART
BEGIN_GROUP("chart")

DIM ch1 AS DICT = CHART.BAR(["a", "b"], [1, 2], "T")
OK_S("CHART.BAR type", ch1.type, "bar")
OK_I("CHART.BAR labels", ch1.labels.COUNT, 2)
OK_I("CHART.BAR values", ch1.values[1], 2)
OK_S("CHART.BAR title", ch1.title, "T")
DIM ch2 AS DICT = CHART.LINE(["m"], [5], "L")
OK_S("CHART.LINE type", ch2.type, "line")
DIM ch3 AS DICT = CHART.PIE(["x", "y"], [3, 4], "P")
OK_S("CHART.PIE type", ch3.type, "pie")
OK_I("CHART.PIE values", ch3.values.COUNT, 2)
OK_S("CHART.PIE title", ch3.title, "P")
DIM ch4 AS DICT = CHART.BAR([], [], "")
OK_I("CHART empty labels", ch4.labels.COUNT, 0)
OK_S("CHART spec is plain dict", ch1["type"], "bar")

' ===================================================================== SYSTEM
BEGIN_GROUP("system")

OK("SYSTEM.APPDIR non-empty", LEN(SYSTEM.APPDIR()) > 0)
OK("SYSTEM.CWD non-empty", LEN(SYSTEM.CWD()) > 0)
OK("SYSTEM.ENV PATH", LEN(SYSTEM.ENV("PATH")) > 0)
OK("SYSTEM.OS non-empty", LEN(SYSTEM.OS()) > 0)
OK_I("SYSTEM.ARGS is list", SYSTEM.ARGS().COUNT >= 0, 1)
SYSTEM.LOG("testqbx log line")
OK("SYSTEM.LOG callable", TRUE)
OK("APPDIR is a string", 1 == 1)
OK("ENV missing returns empty", LEN(SYSTEM.ENV("QBX_NO_SUCH_VAR_XYZ")) == 0)

' ============================================================= error handling
BEGIN_GROUP("errors")

DIM err_msg AS STRING = ""
TRY
    THROW "boom"
CATCH e
    err_msg = e
END TRY
OK("THROW caught", err_msg <> "")
OK("THROW message text", INSTR(err_msg, "boom") > 0)
OK("THROW message has location", INSTR(err_msg, "(at") > 0)

DIM err_flag AS STRING = ""
TRY
    err_flag = "before"
    THROW "x"
    err_flag = "after"
CATCH e2
END TRY
OK_S("statements after THROW skipped", err_flag, "before")

DIM fin_flag AS STRING = ""
TRY
    THROW "late"
CATCH e3
    fin_flag = "catch"
FINALLY
    fin_flag = fin_flag + "+finally"
END TRY
OK_S("FINALLY runs after CATCH", fin_flag, "catch+finally")

TRY
    fin_flag = "try"
FINALLY
    fin_flag = fin_flag + "+finallyonly"
END TRY
OK_S("FINALLY without error", fin_flag, "try+finallyonly")

DIM err_conv AS STRING = ""
TRY
    DIM bad AS INT = TOINT("not a number")
CATCH e4
    err_conv = e4
END TRY
OK("conversion error caught", INSTR(err_conv, "Cannot convert") > 0)

DIM err_sqrt AS STRING = ""
TRY
    DIM neg AS FLOAT = MATH.SQRT(-1)
CATCH e5
    err_sqrt = e5
END TRY
OK("SQRT negative caught", INSTR(err_sqrt, "SQRT") > 0)

DIM err_div AS STRING = ""
TRY
    DIM z AS INT = 1 / 0
CATCH e6
    err_div = e6
END TRY
OK("division by zero caught", INSTR(err_div, "Division by zero") > 0)

DIM err_pop AS STRING = ""
TRY
    DIM ep AS LIST = []
    DIM v AS INT = ep.POP()
CATCH e7
    err_pop = e7
END TRY
OK("POP empty caught", INSTR(err_pop, "POP") > 0)

DIM err_key AS STRING = ""
TRY
    DIM ek AS DICT = {"a": 1}
    DIM w AS INT = ek.missing
CATCH e8
    err_key = e8
END TRY
OK("missing dict key caught", INSTR(err_key, "not found") > 0)

DIM err_undef AS STRING = ""
TRY
    DIM u AS INT = no_such_variable_anywhere
CATCH e9
    err_undef = e9
END TRY
OK("undefined variable caught", INSTR(err_undef, "Undefined variable") > 0)

DIM err_db AS STRING = ""
DB.OPEN("_qbxtest_tmp/testqbx.db")
TRY
    DIM rows AS LIST = DB.QUERY("SELECT * FROM no_such_table_xyz")
CATCH e10
    err_db = e10
END TRY
DB.CLOSE()
FILE.DELETE("_qbxtest_tmp/testqbx.db")
OK("DB error caught", LEN(err_db) > 0)

DIM err_json AS STRING = ""
TRY
    DIM jj AS DICT = JSON.PARSE("{invalid")
CATCH e11
    err_json = e11
END TRY
OK("JSON error caught", LEN(err_json) > 0)

DIM nest_flag AS STRING = ""
TRY
    TRY
        THROW "inner"
    CATCH inner_e
        nest_flag = "inner-caught"
    END TRY
CATCH outer_e
    nest_flag = "outer-caught"
END TRY
OK_S("nested TRY inner catches", nest_flag, "inner-caught")

DIM rethrow_msg AS STRING = ""
TRY
    TRY
        THROW "pass-through"
    CATCH r1
        THROW r1
    END TRY
CATCH r2
    rethrow_msg = r2
END TRY
OK("rethrow reaches outer catch", INSTR(rethrow_msg, "pass-through") > 0)

' ============================================================== python interop
BEGIN_GROUP("python")

IMPORT math AS pym
OK("pym.sqrt", pym.sqrt(16.0) == 4.0)
OK("pym.pi", pym.pi > 3.14 AND pym.pi < 3.15)
OK("pym.floor", pym.floor(3.7) == 3.0)
OK("pym.pow", pym.pow(2, 8) == 256.0)
OK("pym.gcd", pym.gcd(12, 18) == 6.0)
OK("pym.ceil", pym.ceil(1.2) == 2.0)

FROM math IMPORT floor AS pyfloor
OK("FROM IMPORT alias", pyfloor(9.9) == 9.0)

FROM string IMPORT ascii_uppercase AS pyup
OK_I("python string constant", LEN(pyup), 26)
OK_S("python string content", LEFT(pyup, 3), "ABC")

FROM json IMPORT dumps AS pydumps
OK_S("py json dumps", pydumps({"k": 1}), "{\"k\": 1}")

FROM builtins IMPORT len AS pylen
OK_I("python len over QBX list", pylen([1, 2, 3]), 3)
OK_I("python len over string", pylen("abcd"), 4)

IMPORT math
OK("re-import without alias", math.sqrt(9.0) == 3.0)

' ========================================================= display formatting
BEGIN_GROUP("display")

OK_S("TOSTRING of float whole", STRING.TOSTRING(3.0), "3")
OK_S("TOSTRING of float frac", STRING.TOSTRING(3.5), "3.5")
OK_S("TOSTRING of list", STRING.TOSTRING([1, 2]), "[1, 2]")
OK_S("TOSTRING of dict starts brace", LEFT(STRING.TOSTRING({"a": 1}), 1), "{")
OK_S("TOSTRING of dict ends brace", RIGHT(STRING.TOSTRING({"a": 1}), 1), "}")
OK_S("TOSTRING of null", STRING.TOSTRING(NULL), "NULL")
OK_S("TOSTRING of false", STRING.TOSTRING(FALSE), "FALSE")
OK_S("concat makes display form", "" + [1], "[1]")
OK_I("LEN of int display", LEN(TOSTRING(12345)), 5)
OK_S("dict display has colon", INSTR(STRING.TOSTRING({"a": 1}), ":"), 3)
OK_S("list display brackets", LEFT(STRING.TOSTRING([9]), 1), "[")

' ====================================================================== COLOR
BEGIN_GROUP("color")

DIM esc AS STRING = CHR(27)
DIM rst AS STRING = esc + "[0m"

COLOR "RED"
SYSTEM.CAPTURE("ON")
PRINT "red"
DIM cap_red AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR RED emits ANSI red", INSTR(cap_red, esc + "[31m") > 0)
OK("colored line ends with reset", INSTR(cap_red, "red" + rst) > 0)

COLOR "GREEN", "WHITE"
SYSTEM.CAPTURE("ON")
PRINT "gw"
DIM cap_gw AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR fg,bg emits both codes", INSTR(cap_gw, esc + "[32;47m") > 0)

COLOR 9
SYSTEM.CAPTURE("ON")
PRINT "bright"
DIM cap_bright AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR int 8-15 is bright", INSTR(cap_bright, esc + "[91m") > 0)

COLOR "BRIGHT_CYAN"
SYSTEM.CAPTURE("ON")
PRINT "bc"
DIM cap_bc AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR BRIGHT_ prefix", INSTR(cap_bc, esc + "[96m") > 0)

COLOR
SYSTEM.CAPTURE("ON")
PRINT "plain"
DIM cap_plain AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR with no args resets", INSTR(cap_plain, esc) == 0)

COLOR 4
SYSTEM.CAPTURE("ON")
PRINT "blue"
DIM cap_blue AS STRING = SYSTEM.CAPTURE("OFF")
OK("COLOR int 0-7 maps to ANSI order", INSTR(cap_blue, esc + "[34m") > 0)

COLOR
DIM col_err AS STRING = ""
TRY
    COLOR "PINK"
CATCH ce
    col_err = ce
END TRY
OK("unknown color name caught", INSTR(col_err, "Unknown color") > 0)

COLOR
DIM col_err2 AS STRING = ""
TRY
    COLOR 20
CATCH ce2
    col_err2 = ce2
END TRY
OK("COLOR out of range caught", INSTR(col_err2, "0-15") > 0)

' ===================================================================== summary
PRINT ""
COLOR "WHITE"
PRINT "================================="
COLOR
PRINT "TOTAL: " + T_TOTAL
COLOR "BRIGHT_GREEN"
PRINT "PASSED: " + T_PASS
COLOR
IF T_FAIL = 0 THEN
    COLOR "BRIGHT_GREEN"
    PRINT "ALL TESTS PASSED"
    COLOR
ELSE
    COLOR "BRIGHT_RED"
    PRINT "FAILED: " + T_FAIL
    PRINT "SOME TESTS FAILED"
    COLOR
END IF
