from .runtime import QBXError

ESCAPES = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\', '0': '\0'}
TWO_CHAR_OPS = ('<=', '>=', '<>', '==', '!=')
SINGLE_OPS = set('+-*/%()[]{},.<>=')


class Token:
    __slots__ = ('kind', 'value', 'line', 'col')

    def __init__(self, kind, value, line, col):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col

    def __repr__(self):
        return 'Token(%s, %r)' % (self.kind, self.value)


def _is_name_char(c):
    return c.isalnum() or c == '_'


def tokenize(source, filename=''):
    toks = []
    i, n, line, col = 0, len(source), 1, 1

    def err(msg, l, c):
        raise QBXError('SyntaxError', msg, l, c, filename)

    while i < n:
        ch = source[i]
        if ch == '\n':
            toks.append(Token('NEWLINE', '\n', line, col))
            i += 1
            line += 1
            col = 1
            continue
        if ch in ' \t\r':
            i += 1
            col += 1
            continue
        if ch == "'":
            while i < n and source[i] != '\n':
                i += 1
                col += 1
            continue
        if (source[i:i + 3].upper() == 'REM'
                and (i == 0 or not _is_name_char(source[i - 1]))
                and (i + 3 >= n or not _is_name_char(source[i + 3]))):
            while i < n and source[i] != '\n':
                i += 1
                col += 1
            continue
        if ch == ':':
            toks.append(Token('COLON', ':', line, col))
            i += 1
            col += 1
            continue
        if ch == '"':
            start_line, start_col = line, col
            buf = []
            if source.startswith('"""', i):
                i += 3
                col += 3
                while True:
                    if i >= n:
                        err('Unterminated string', start_line, start_col)
                    if source.startswith('"""', i):
                        i += 3
                        col += 3
                        break
                    c = source[i]
                    if c == '\\' and i + 1 < n and source[i + 1] in ESCAPES:
                        buf.append(ESCAPES[source[i + 1]])
                        i += 2
                        col += 2
                    elif c == '\n':
                        buf.append('\n')
                        i += 1
                        line += 1
                        col = 1
                    else:
                        buf.append(c)
                        i += 1
                        col += 1
            else:
                i += 1
                col += 1
                while True:
                    if i >= n:
                        err('Unterminated string', start_line, start_col)
                    c = source[i]
                    if c == '\n':
                        err('Unterminated string', start_line, start_col)
                    if c == '"':
                        if i + 1 < n and source[i + 1] == '"':
                            buf.append('"')
                            i += 2
                            col += 2
                            continue
                        i += 1
                        col += 1
                        break
                    if c == '\\' and i + 1 < n and source[i + 1] in ESCAPES:
                        buf.append(ESCAPES[source[i + 1]])
                        i += 2
                        col += 2
                        continue
                    buf.append(c)
                    i += 1
                    col += 1
            toks.append(Token('STRING', ''.join(buf), start_line, start_col))
            continue
        if ch.isdigit() or (ch == '.' and i + 1 < n and source[i + 1].isdigit()):
            import re
            m = re.match(r'\d+\.\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?|\d+(?:[eE][+-]?\d+)?',
                         source[i:])
            text = m.group(0)
            if '.' in text or 'e' in text or 'E' in text:
                value = float(text)
            else:
                value = int(text)
            toks.append(Token('NUMBER', value, line, col))
            col += len(text)
            i += len(text)
            continue
        if ch.isalpha() or ch == '_':
            j = i
            while j < n and _is_name_char(source[j]):
                j += 1
            toks.append(Token('NAME', source[i:j], line, col))
            col += j - i
            i = j
            continue
        two = source[i:i + 2]
        if two in TWO_CHAR_OPS:
            toks.append(Token('OP', two, line, col))
            i += 2
            col += 2
            continue
        if ch in SINGLE_OPS:
            toks.append(Token('OP', ch, line, col))
            i += 1
            col += 1
            continue
        err('Unexpected character %r' % ch, line, col)

    toks.append(Token('NEWLINE', '\n', line, col))
    toks.append(Token('EOF', None, line, col))
    return toks


QBX_KEYWORDS = ' '.join("""
DIM GLOBAL IF THEN ELSEIF ELSE END FUNCTION SUB CLASS CONSTRUCTOR RETURN
FOR TO STEP NEXT EACH IN WHILE WEND DO LOOP UNTIL SELECT CASE EXIT TRY
CATCH FINALLY THROW PRINT CALL WINDOW DIALOG NEW TRUE FALSE NULL MOD AND
OR NOT REM AS IMPORT FROM COLOR
WINDOW DIALOG LAYOUT PANEL SCROLL GROUP TABCONTROL SPLITTER ROW COLUMN
GRID STACK
HEADING LABEL TEXTBOX PASSWORD NUMBERBOX SPINBOX TEXTAREA CHECKBOX DROPDOWN
LISTBOX DATEBOX TIMEBOX SLIDER BUTTON IMAGE PROGRESSBAR BADGE TABLEVIEW
LISTVIEW TREEVIEW CODEEDITOR CHART FILEPICKER FOLDERPICKER COLORPICKER
MENUBAR MENU MENUITEM TAB TOOL TOOLBAR
WEBVIEW HTMLVIEW MARKDOWN
TITLE SIZE LABEL PLACEHOLDER MIN MAX VALUE ONCLICK ONCHANGE ONSUBMIT
ONCLOSE ITEMS CHOICES COLS TEXT TOOLTIP FORMAT CHECKED READONLY ENABLED
SEL SELINDEX EXPAND ICON HIDDEN ORIENTATION VERTICAL HORIZONTAL URL
SCROLLRATE
MATH STRING DATE FILE JSON HTTP SYSTEM CHART DB GUI LIB
LEN ABS ROUND FLOOR CEIL SQRT POWER MIN MAX RAND RANDINT LEFT RIGHT MID
TRIM UPPER LOWER REPLACE SPLIT JOIN INSTR TOINT TOFLOAT TOSTRING INT_PARSE
CONTAINS STARTSWITH ENDSWITH NOW TODAY TIME YEAR MONTH DAY FORMAT ADDDAYS
READ WRITE APPEND EXISTS DELETE LISTDIR COPY MOVE MKDIR PARSE STRINGIFY
GET POST PUT POSTJSON GETJSON APPDIR CWD ENV OS ARGS EXIT LOG
BAR LINE PIE ALERT NOTIFY CLOSE QUIT YESNO CONFIRM INPUT FILEOPEN FILESAVE
FOLDERSEL SHOWDIALOG SHOWWINDOW CUT COPY PASTE SELECTALL FIND REPLACE
FONTDIALOG SETFONT SETTHEME THEME SHOW HIDE VISIBLE FINDREPLACE BEGIN END
""".split())
