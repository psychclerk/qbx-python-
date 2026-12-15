"""QBX standard library: MATH STRING DATE FILE JSON HTTP SYSTEM CHART, bare
builtins and the DB (SQLite) namespace."""
import datetime as _dt
import json as _json
import math as _math
import os as _os
import random as _random
import shutil as _shutil
import sqlite3 as _sqlite3
import sys as _sys
import urllib.request as _urllib
import urllib.error as _urlerr
import platform as _platform

from .runtime import (QBXError, QList, QDict, Builtin, Namespace, to_display,
                      truthy)


def _arg(args, i, node):
    if i >= len(args):
        raise QBXError('ArgError', 'Missing argument %d.' % (i + 1),
                       node.line if node else None, node.col if node else None)
    return args[i]


def _num(args, i, node, fn_name):
    v = _arg(args, i, node)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise QBXError('TypeError', '%s expects a number.' % fn_name,
                       node.line if node else None, node.col if node else None)
    return v


def _int(args, i, node, fn_name):
    return int(_num(args, i, node, fn_name))


def _str(args, i, node, fn_name):
    v = _arg(args, i, node)
    if not isinstance(v, str):
        raise QBXError('TypeError', '%s expects a STRING.' % fn_name,
                       node.line if node else None, node.col if node else None)
    return v


def _err(category, msg, node):
    raise QBXError(category, msg, node.line if node else None,
                   node.col if node else None)


# ---- MATH ------------------------------------------------------------------
def math_abs(ip, node, a):
    return abs(_num(a, 0, node, 'MATH.ABS'))


def math_round(ip, node, a):
    v = _num(a, 0, node, 'MATH.ROUND')
    digits = _int(a, 1, node, 'MATH.ROUND') if len(a) > 1 else 0
    r = round(v, digits)
    return int(r) if digits <= 0 else r


def math_floor(ip, node, a):
    return int(_math.floor(_num(a, 0, node, 'MATH.FLOOR')))


def math_ceil(ip, node, a):
    return int(_math.ceil(_num(a, 0, node, 'MATH.CEIL')))


def math_sqrt(ip, node, a):
    v = _num(a, 0, node, 'MATH.SQRT')
    if v < 0:
        _err('RuntimeError', 'SQRT of a negative number.', node)
    return _math.sqrt(v)


def math_power(ip, node, a):
    return _num(a, 0, node, 'MATH.POWER') ** _num(a, 1, node, 'MATH.POWER')


def math_min(ip, node, a):
    return min(a) if a else _err('ArgError', 'MATH.MIN needs arguments.', node)


def math_max(ip, node, a):
    return max(a) if a else _err('ArgError', 'MATH.MAX needs arguments.', node)


def math_mod(ip, node, a):
    b = _num(a, 1, node, 'MATH.MOD')
    if b == 0:
        _err('RuntimeError', 'Modulo by zero.', node)
    return _num(a, 0, node, 'MATH.MOD') % b


def math_rand(ip, node, a):
    return _random.random()


def math_randint(ip, node, a):
    return _random.randint(_int(a, 0, node, 'MATH.RANDINT'),
                           _int(a, 1, node, 'MATH.RANDINT'))


# ---- STRING ----------------------------------------------------------------
def str_len(ip, node, a):
    v = a[0] if a else ''
    return len(v.items) if isinstance(v, QList) else len(v.data) if isinstance(v, QDict) else len(to_display(v))


def str_left(ip, node, a):
    return _str(a, 0, node, 'LEFT')[:_int(a, 1, node, 'LEFT')]


def str_right(ip, node, a):
    n = _int(a, 1, node, 'RIGHT')
    s = _str(a, 0, node, 'RIGHT')
    return s[-n:] if n > 0 else ''


def str_mid(ip, node, a):
    s = _str(a, 0, node, 'MID')
    start = _int(a, 1, node, 'MID')
    if start < 1:
        _err('RuntimeError', 'MID start must be >= 1.', node)
    if len(a) > 2:
        return s[start - 1:start - 1 + _int(a, 2, node, 'MID')]
    return s[start - 1:]


def str_trim(ip, node, a):
    return _str(a, 0, node, 'TRIM').strip()


def str_upper(ip, node, a):
    return _str(a, 0, node, 'UPPER').upper()


def str_lower(ip, node, a):
    return _str(a, 0, node, 'LOWER').lower()


def str_replace(ip, node, a):
    return _str(a, 0, node, 'REPLACE').replace(_str(a, 1, node, 'REPLACE'),
                                               _str(a, 2, node, 'REPLACE'))


def str_split(ip, node, a):
    return QList(_str(a, 0, node, 'SPLIT').split(_str(a, 1, node, 'SPLIT')))


def str_join(ip, node, a):
    lst = _arg(a, 0, node)
    delim = _str(a, 1, node, 'JOIN') if len(a) > 1 else ''
    items = lst.items if isinstance(lst, QList) else list(lst)
    return delim.join(to_display(x) for x in items)


def str_instr(ip, node, a):
    return _str(a, 0, node, 'INSTR').find(_str(a, 1, node, 'INSTR')) + 1


def str_toint(ip, node, a):
    if isinstance(a[0], bool):
        return 1 if a[0] else 0
    if isinstance(a[0], (int, float)):
        return int(a[0])
    v = _str(a, 0, node, 'TOINT').strip()
    try:
        return int(float(v)) if ('.' in v or 'e' in v.lower()) else int(v)
    except ValueError:
        _err('TypeError', "Cannot convert %r to INT." % v, node)


def str_tofloat(ip, node, a):
    if isinstance(a[0], bool):
        return 1.0 if a[0] else 0.0
    if isinstance(a[0], (int, float)):
        return float(a[0])
    v = _str(a, 0, node, 'TOFLOAT').strip()
    try:
        return float(v)
    except ValueError:
        _err('TypeError', "Cannot convert %r to FLOAT." % v, node)


def str_tostring(ip, node, a):
    return to_display(_arg(a, 0, node))


def str_contains(ip, node, a):
    return _str(a, 1, node, 'CONTAINS') in _str(a, 0, node, 'CONTAINS')


def str_startswith(ip, node, a):
    return _str(a, 0, node, 'STARTSWITH').startswith(_str(a, 1, node, 'STARTSWITH'))


def str_endswith(ip, node, a):
    return _str(a, 0, node, 'ENDSWITH').endswith(_str(a, 1, node, 'ENDSWITH'))


def str_chr(ip, node, a):
    """CHR(n) — the character with Unicode code point n (QBasic CHR$)."""
    n = _int(a, 0, node, 'CHR')
    if n < 0 or n > 0x10FFFF:
        _err('TypeError', 'CHR code must be 0-1114111.', node)
    try:
        return chr(n)
    except ValueError:
        _err('TypeError', 'Invalid character code %d.' % n, node)


def str_asc(ip, node, a):
    """ASC(s) — the code point of a one-character string (QBasic ASC)."""
    s = _str(a, 0, node, 'ASC')
    if len(s) != 1:
        _err('TypeError', 'ASC expects a one-character string.', node)
    return ord(s)


def sys_timer(ip, node, a):
    """TIMER — high-resolution elapsed-seconds counter for benchmarking."""
    import time
    return time.perf_counter()


# ---- DATE ------------------------------------------------------------------
def date_now(ip, node, a):
    return _dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def date_today(ip, node, a):
    return _dt.date.today().strftime('%Y-%m-%d')


def date_time(ip, node, a):
    return _dt.datetime.now().strftime('%H:%M:%S')


def date_year(ip, node, a):
    return _dt.datetime.now().year


def date_month(ip, node, a):
    return _dt.datetime.now().month


def date_day(ip, node, a):
    return _dt.datetime.now().day


def date_format(ip, node, a):
    fmt = _str(a, 0, node, 'DATE.FORMAT') if a else '%Y-%m-%d %H:%M:%S'
    return _dt.datetime.now().strftime(fmt)


def date_adddays(ip, node, a):
    d = _str(a, 0, node, 'DATE.ADDDAYS')
    n = _int(a, 1, node, 'DATE.ADDDAYS')
    base = _dt.datetime.strptime(d, '%Y-%m-%d')
    return (base + _dt.timedelta(days=n)).strftime('%Y-%m-%d')


# ---- FILE ------------------------------------------------------------------
def file_read(ip, node, a):
    path = _str(a, 0, node, 'FILE.READ')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except OSError as e:
        _err('RuntimeError', 'Cannot read %r: %s' % (path, e.strerror), node)


def file_write(ip, node, a):
    path = _str(a, 0, node, 'FILE.WRITE')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(to_display(_arg(a, 1, node)))
    return None


def file_append(ip, node, a):
    path = _str(a, 0, node, 'FILE.APPEND')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(to_display(_arg(a, 1, node)))
    return None


def file_exists(ip, node, a):
    return _os.path.exists(_str(a, 0, node, 'FILE.EXISTS'))


def file_delete(ip, node, a):
    path = _str(a, 0, node, 'FILE.DELETE')
    try:
        _os.remove(path)
    except FileNotFoundError:
        pass
    except OSError as e:
        _err('RuntimeError', 'Cannot delete %r: %s' % (path, e.strerror), node)
    return None


def file_listdir(ip, node, a):
    path = _str(a, 0, node, 'FILE.LISTDIR') if a else '.'
    try:
        return QList(sorted(_os.listdir(path)))
    except OSError as e:
        _err('RuntimeError', 'Cannot list %r: %s' % (path, e.strerror), node)


def file_copy(ip, node, a):
    _shutil.copyfile(_str(a, 0, node, 'FILE.COPY'), _str(a, 1, node, 'FILE.COPY'))
    return None


def file_move(ip, node, a):
    _shutil.move(_str(a, 0, node, 'FILE.MOVE'), _str(a, 1, node, 'FILE.MOVE'))
    return None


def file_mkdir(ip, node, a):
    _os.makedirs(_str(a, 0, node, 'FILE.MKDIR'), exist_ok=True)
    return None


# ---- JSON ------------------------------------------------------------------
def _to_plain(v):
    if isinstance(v, QList):
        return [_to_plain(x) for x in v.items]
    if isinstance(v, QDict):
        return {k: _to_plain(x) for k, x in v.data.items()}
    return v


def _from_plain(v):
    if isinstance(v, list):
        return QList([_from_plain(x) for x in v])
    if isinstance(v, dict):
        return QDict({k: _from_plain(x) for k, x in v.items()})
    return v


def json_parse(ip, node, a):
    try:
        return _from_plain(_json.loads(_str(a, 0, node, 'JSON.PARSE')))
    except _json.JSONDecodeError as e:
        _err('JSONError', 'Invalid JSON: %s' % e, node)


def json_stringify(ip, node, a):
    return _json.dumps(_to_plain(_arg(a, 0, node)))


# ---- HTTP ------------------------------------------------------------------
def _http(url, method='GET', data=None, headers=None):
    req = _urllib.Request(url, data=data, method=method,
                          headers=headers or {})
    try:
        with _urllib.urlopen(req, timeout=30) as resp:
            return resp.read().decode('utf-8', 'replace')
    except _urlerr.HTTPError as e:
        _err('RuntimeError', 'HTTP %s %s failed: %s' % (method, url, e.code), None)
    except _urlerr.URLError as e:
        _err('RuntimeError', 'HTTP %s %s failed: %s' % (method, url, e.reason), None)


def http_get(ip, node, a):
    return _http(_str(a, 0, node, 'HTTP.GET'))


def http_post(ip, node, a):
    body = to_display(_arg(a, 1, node)).encode('utf-8') if len(a) > 1 else None
    return _http(_str(a, 0, node, 'HTTP.POST'), 'POST', body,
                 {'Content-Type': 'application/x-www-form-urlencoded'})


def http_postjson(ip, node, a):
    body = _json.dumps(_to_plain(_arg(a, 1, node))).encode('utf-8')
    return _http(_str(a, 0, node, 'HTTP.POSTJSON'), 'POST', body,
                 {'Content-Type': 'application/json'})


def http_getjson(ip, node, a):
    text = _http(_str(a, 0, node, 'HTTP.GETJSON'))
    try:
        return _from_plain(_json.loads(text))
    except _json.JSONDecodeError:
        _err('JSONError', 'Response is not valid JSON.', node)


def http_put(ip, node, a):
    body = to_display(_arg(a, 1, node)).encode('utf-8') if len(a) > 1 else None
    return _http(_str(a, 0, node, 'HTTP.PUT'), 'PUT', body)


def http_delete(ip, node, a):
    return _http(_str(a, 0, node, 'HTTP.DELETE'), 'DELETE')


# ---- SYSTEM ----------------------------------------------------------------
def sys_appdir(ip, node, a):
    return _os.path.dirname(_os.path.abspath(ip.filename)) if ip.filename else _os.getcwd()


def sys_cwd(ip, node, a):
    return _os.getcwd()


def sys_env(ip, node, a):
    return _os.environ.get(_str(a, 0, node, 'SYSTEM.ENV'), '')


def sys_os(ip, node, a):
    return _platform.system()


def sys_args(ip, node, a):
    return QList(list(getattr(ip, 'script_args', [])))


def sys_exit(ip, node, a):
    raise SystemExit(_int(a, 0, node, 'SYSTEM.EXIT') if a else 0)


def sys_log(ip, node, a):
    _sys.stderr.write(' '.join(to_display(x) for x in a) + '\n')
    return None


def sys_run(ip, node, a):
    """SYSTEM.RUN(source [, name]) — compile and run QBX code in a child
    interpreter sharing this one's console; GUI child windows are added
    to the running application. Errors report the given name."""
    text = to_display(_arg(a, 0, node))
    name = to_display(a[1]) if len(a) > 1 and a[1] is not None and \
        to_display(a[1]) != '' else '<run>'
    import io as _io
    from .interp import Interpreter
    from .lexer import tokenize
    from .parser import Parser
    program = Parser(tokenize(text, name), name).parse_program()
    child = Interpreter(name, headless=ip.headless, out=ip.out)
    child.script_args = list(ip.script_args)
    try:
        child.run(program)
    except SystemExit:
        pass
    if child.windows and ip.gui_api is not None:
        from .gui import _Builder
        _Builder(child)
    return None


def sys_capture(ip, node, a):
    """SYSTEM.CAPTURE("ON"|"OFF") — route PRINT (and child RUN) output
    into a buffer; "OFF" returns the captured text."""
    mode = to_display(_arg(a, 0, node)).upper()
    import io as _io
    if mode == 'ON':
        if getattr(ip, '_capturing', False):
            return None
        ip._capturing = True
        ip._out_prev = ip.out
        ip.out = _io.StringIO()
        return None
    if not getattr(ip, '_capturing', False):
        return ''
    captured = ip.out.getvalue()
    ip.out = ip._out_prev
    ip._capturing = False
    ip._out_prev = None
    return captured


# ---- CHART -----------------------------------------------------------------
def _chart(ctype, ip, node, a):
    labels = _arg(a, 0, node)
    values = _arg(a, 1, node)
    title = to_display(a[2]) if len(a) > 2 else ''
    labs = [to_display(x) for x in labels.items] if isinstance(labels, QList) else []
    vals = list(values.items) if isinstance(values, QList) else []
    d = QDict()
    d.data['type'] = ctype
    d.data['labels'] = QList(labs)
    d.data['values'] = QList(vals)
    d.data['title'] = title
    return d


# ---- DB (SQLite) -------------------------------------------------------------
class DBState:
    def __init__(self):
        self.conns = {}
        self.current = None
        self.txn = False

    def conn(self, path, node):
        p = path or self.current
        if not p:
            _err('DBError', 'No database open. Call DB.OPEN(path) first.', node)
        if p not in self.conns:
            try:
                c = _sqlite3.connect(p, isolation_level=None)
                c.row_factory = _sqlite3.Row
            except _sqlite3.Error as e:
                _err('DBError', 'Cannot open %r: %s' % (p, e), node)
            self.conns[p] = c
        return self.conns[p]

    def close(self, path, node):
        p = path or self.current
        if p and p in self.conns:
            self.conns[p].close()
            del self.conns[p]
            if self.current == p:
                self.current = None
            if not self.conns:
                self.txn = False


def db_open(ip, node, a):
    path = _str(a, 0, node, 'DB.OPEN')
    if path not in ip.db.conns:
        try:
            c = _sqlite3.connect(path, isolation_level=None)
            c.row_factory = _sqlite3.Row
        except _sqlite3.Error as e:
            _err('DBError', 'Cannot open %r: %s' % (path, e), node)
        ip.db.conns[path] = c
    ip.db.current = path
    return None


def db_close(ip, node, a):
    ip.db.close(_str(a, 0, node, 'DB.CLOSE') if a else None, node)
    return None


def db_execute(ip, node, a):
    sql = _str(a, 0, node, 'DB.EXECUTE')
    params = _to_plain(a[1]) if len(a) > 1 and isinstance(a[1], QList) else \
        (a[1] if len(a) > 1 else None)
    path = to_display(a[2]) if len(a) > 2 else None
    conn = ip.db.conn(path, node)
    try:
        cur = conn.execute(sql, params or ())
        if not ip.db.txn:
            conn.commit()
        return cur.rowcount
    except _sqlite3.Error as e:
        _err('DBError', str(e), node)


def db_query(ip, node, a):
    sql = _str(a, 0, node, 'DB.QUERY')
    params = _to_plain(a[1]) if len(a) > 1 and isinstance(a[1], QList) else \
        (a[1] if len(a) > 1 else None)
    path = to_display(a[2]) if len(a) > 2 else None
    conn = ip.db.conn(path, node)
    try:
        cur = conn.execute(sql, params or ())
        rows = QList()
        for row in cur.fetchall():
            d = QDict()
            for k in row.keys():
                d.data[k] = row[k]
            rows.items.append(d)
        return rows
    except _sqlite3.Error as e:
        _err('DBError', str(e), node)


def db_begin(ip, node, a):
    ip.db.conn(None, node).execute('BEGIN')
    ip.db.txn = True
    return None


def db_commit(ip, node, a):
    c = ip.db.conn(None, node)
    c.commit()
    ip.db.txn = False
    return None


def db_rollback(ip, node, a):
    c = ip.db.conn(None, node)
    c.rollback()
    ip.db.txn = False
    return None


def db_backup(ip, node, a):
    src = _str(a, 0, node, 'DB.BACKUP')
    dst = _str(a, 1, node, 'DB.BACKUP')
    try:
        s = _sqlite3.connect(src)
        d = _sqlite3.connect(dst)
        with d:
            s.backup(d)
        d.close()
        s.close()
    except _sqlite3.Error as e:
        _err('DBError', 'Backup failed: %s' % e, node)
    return None


def db_restore(ip, node, a):
    db_backup(ip, node, [a[0], a[1]])


# ---- install ------------------------------------------------------------------
def install_builtins(interp):
    env = interp.env
    env.declare('MATH', Namespace('MATH', {
        'ABS': math_abs, 'ROUND': math_round, 'FLOOR': math_floor,
        'CEIL': math_ceil, 'SQRT': math_sqrt, 'POWER': math_power,
        'MIN': math_min, 'MAX': math_max, 'MOD': math_mod,
        'RAND': math_rand, 'RANDINT': math_randint,
    }))
    env.declare('STRING', Namespace('STRING', {
        'LEN': str_len, 'LEFT': str_left, 'RIGHT': str_right, 'MID': str_mid,
        'TRIM': str_trim, 'UPPER': str_upper, 'LOWER': str_lower,
        'REPLACE': str_replace, 'SPLIT': str_split, 'JOIN': str_join,
        'INSTR': str_instr, 'TOINT': str_toint, 'TOFLOAT': str_tofloat,
        'TOSTRING': str_tostring, 'CONTAINS': str_contains,
        'STARTSWITH': str_startswith, 'ENDSWITH': str_endswith,
        'CHR': str_chr, 'ASC': str_asc,
    }))
    env.declare('DATE', Namespace('DATE', {
        'NOW': date_now, 'TODAY': date_today, 'TIME': date_time,
        'YEAR': date_year, 'MONTH': date_month, 'DAY': date_day,
        'FORMAT': date_format, 'ADDDAYS': date_adddays,
    }))
    env.declare('FILE', Namespace('FILE', {
        'READ': file_read, 'WRITE': file_write, 'APPEND': file_append,
        'EXISTS': file_exists, 'DELETE': file_delete, 'LISTDIR': file_listdir,
        'COPY': file_copy, 'MOVE': file_move, 'MKDIR': file_mkdir,
    }))
    env.declare('JSON', Namespace('JSON', {
        'PARSE': json_parse, 'STRINGIFY': json_stringify,
    }))
    env.declare('HTTP', Namespace('HTTP', {
        'GET': http_get, 'POST': http_post, 'POSTJSON': http_postjson,
        'GETJSON': http_getjson, 'PUT': http_put, 'DELETE': http_delete,
    }))
    env.declare('SYSTEM', Namespace('SYSTEM', {
        'APPDIR': sys_appdir, 'CWD': sys_cwd, 'ENV': sys_env, 'OS': sys_os,
        'ARGS': sys_args, 'EXIT': sys_exit, 'LOG': sys_log,
        'RUN': sys_run, 'CAPTURE': sys_capture,
    }))
    env.declare('CHART', Namespace('CHART', {
        'BAR': lambda ip, node, a: _chart('bar', ip, node, a),
        'LINE': lambda ip, node, a: _chart('line', ip, node, a),
        'PIE': lambda ip, node, a: _chart('pie', ip, node, a),
    }))
    interp.db = DBState()
    env.declare('DB', Namespace('DB', {
        'OPEN': db_open, 'CLOSE': db_close, 'EXECUTE': db_execute,
        'QUERY': db_query, 'BEGIN': db_begin, 'COMMIT': db_commit,
        'ROLLBACK': db_rollback, 'BACKUP': db_backup, 'RESTORE': db_restore,
    }))

    def gui_alert(ip, node, a):
        msg = ' '.join(to_display(x) for x in a)
        if ip.gui_api:
            ip.gui_api.alert(msg)
        else:
            ip.out.write('[ALERT] %s\n' % msg)
        return None

    def gui_notify(ip, node, a):
        msg = ' '.join(to_display(x) for x in a)
        if ip.gui_api:
            ip.gui_api.notify(msg)
        else:
            ip.out.write('[NOTIFY] %s\n' % msg)
        return None

    def gui_close(ip, node, a):
        if ip.gui_api:
            ip.gui_api.close()
        return None

    def gui_quit(ip, node, a):
        if ip.gui_api:
            ip.gui_api.quit()
        raise SystemExit(0)

    def gui_yesno(ip, node, a):
        msg = ' '.join(to_display(x) for x in a)
        if ip.gui_api:
            return ip.gui_api.yesno(msg)
        ip.out.write('[YESNO] %s (no UI; returning TRUE)\n' % msg)
        return True

    def gui_confirm(ip, node, a):
        msg = ' '.join(to_display(x) for x in a)
        if ip.gui_api:
            return ip.gui_api.confirm(msg)
        ip.out.write('[CONFIRM] %s (no UI; returning TRUE)\n' % msg)
        return True

    def gui_input(ip, node, a):
        prompt = to_display(a[0]) if a else 'Input:'
        default = to_display(a[1]) if len(a) > 1 else ''
        if ip.gui_api:
            return ip.gui_api.input(prompt, default)
        try:
            return input(prompt + ' ')
        except EOFError:
            return None

    def gui_fileopen(ip, node, a):
        if ip.gui_api:
            return ip.gui_api.fileopen(
                to_display(a[0]) if a else 'Open File',
                to_display(a[1]) if len(a) > 1 else '',
                to_display(a[2]) if len(a) > 2 else '')
        ip.out.write('[FILEOPEN] requires a GUI.\n')
        return None

    def gui_filesave(ip, node, a):
        if ip.gui_api:
            return ip.gui_api.filesave(
                to_display(a[0]) if a else 'Save File',
                to_display(a[1]) if len(a) > 1 else '',
                to_display(a[2]) if len(a) > 2 else '')
        ip.out.write('[FILESAVE] requires a GUI.\n')
        return None

    def gui_foldersel(ip, node, a):
        if ip.gui_api:
            return ip.gui_api.foldersel(
                to_display(a[0]) if a else 'Select Folder',
                to_display(a[1]) if len(a) > 1 else '')
        ip.out.write('[FOLDERSEL] requires a GUI.\n')
        return None

    def gui_showdialog(ip, node, a):
        name = to_display(a[0]) if a else _err('ArgError',
                                               'GUI.SHOWDIALOG needs a dialog name.', node)
        if ip.gui_api:
            return ip.gui_api.showdialog(name)
        ip.out.write('[SHOWDIALOG] %s (headless)\n' % name)
        return None

    def gui_showwindow(ip, node, a):
        name = to_display(a[0]) if a else _err('ArgError',
                                               'GUI.SHOWWINDOW needs a window name.', node)
        if ip.gui_api:
            return ip.gui_api.showwindow(name)
        ip.out.write('[SHOWWINDOW] %s (headless)\n' % name)
        return None

    def gui_editop(op):
        def run(ip, node, a):
            if ip.gui_api:
                return getattr(ip.gui_api, op.lower())()
            ip.out.write('[EDIT] %s requires a GUI.\n' % op)
            return None
        return run

    def gui_find(ip, node, a):
        text = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.find(text)
        ip.out.write('[FIND] %s (headless)\n' % text)
        return False

    def gui_replace(ip, node, a):
        find = to_display(a[0]) if a else ''
        repl = to_display(a[1]) if len(a) > 1 else ''
        if ip.gui_api:
            return ip.gui_api.replace(find, repl)
        ip.out.write('[REPLACE] %s -> %s (headless)\n' % (find, repl))
        return 0

    def gui_findreplace(ip, node, a):
        initial = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.findreplace(initial)
        ip.out.write('[FINDREPLACE] requires a GUI.\n')
        return None

    def gui_fontdialog(ip, node, a):
        current = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.fontdialog(current)
        ip.out.write('[FONTDIALOG] requires a GUI.\n')
        return None

    def gui_setfont(ip, node, a):
        face = to_display(a[0]) if a else ''
        size = a[1] if len(a) > 1 else 10
        if ip.gui_api:
            return ip.gui_api.setfont(face, size)
        ip.out.write('[SETFONT] %s %s (headless)\n' % (face, size))
        return None

    def gui_settheme(ip, node, a):
        name = to_display(a[0]) if a else 'LIGHT'
        if ip.gui_api:
            return ip.gui_api.settheme(name)
        ip.out.write('[SETTHEME] %s (headless)\n' % name)
        return None

    def gui_show_id(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.show(wid)
        ip.out.write('[SHOW] %s (headless)\n' % wid)
        return None

    def gui_hide_id(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.hide(wid)
        ip.out.write('[HIDE] %s (headless)\n' % wid)
        return None

    def gui_visible(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.visible(wid)
        return True

    def gui_addtab(ip, node, a):
        wid = to_display(a[0]) if a else ''
        title = to_display(a[1]) if len(a) > 1 else ''
        if ip.gui_api:
            return ip.gui_api.addtab(wid, title)
        ip.out.write('[ADDTAB] %s %s (headless)\n' % (wid, title))
        return -1

    def gui_enable(ip, node, a):
        wid = to_display(a[0]) if a else ''
        on = bool(a[1]) if len(a) > 1 else True
        if ip.gui_api:
            ip.gui_api.enable(wid, on)
        return None

    def gui_disable(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            ip.gui_api.disable(wid)
        return None

    def gui_value(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.value(wid)
        return None

    def gui_setvalue(ip, node, a):
        wid = to_display(a[0]) if a else ''
        val = a[1] if len(a) > 1 else None
        if ip.gui_api:
            ip.gui_api.setvalue(wid, val)
        return None

    def gui_tabtext(ip, node, a):
        wid = to_display(a[0]) if a else ''
        idx = int(a[1]) if len(a) > 1 else -1
        if ip.gui_api:
            return ip.gui_api.tabtext(wid, idx)
        return ''

    def gui_settabtext(ip, node, a):
        wid = to_display(a[0]) if a else ''
        idx = int(a[1]) if len(a) > 1 else -1
        text = to_display(a[2]) if len(a) > 2 else ''
        if ip.gui_api:
            ip.gui_api.settabtext(wid, idx, text)
        return None

    def gui_settabtitle(ip, node, a):
        wid = to_display(a[0]) if a else ''
        idx = int(a[1]) if len(a) > 1 else -1
        title = to_display(a[2]) if len(a) > 2 else ''
        if ip.gui_api:
            ip.gui_api.settabtitle(wid, idx, title)
        return None

    def gui_selecttab(ip, node, a):
        wid = to_display(a[0]) if a else ''
        idx = int(a[1]) if len(a) > 1 else -1
        if ip.gui_api:
            ip.gui_api.selecttab(wid, idx)
        return None

    def gui_tabcount(ip, node, a):
        wid = to_display(a[0]) if a else ''
        if ip.gui_api:
            return ip.gui_api.tabcount(wid)
        return 0

    env.declare('GUI', Namespace('GUI', {
        'ALERT': gui_alert, 'NOTIFY': gui_notify, 'CLOSE': gui_close,
        'QUIT': gui_quit, 'YESNO': gui_yesno, 'CONFIRM': gui_confirm,
        'INPUT': gui_input, 'FILEOPEN': gui_fileopen,
        'FILESAVE': gui_filesave, 'FOLDERSEL': gui_foldersel,
        'SHOWDIALOG': gui_showdialog, 'SHOWWINDOW': gui_showwindow,
        'CUT': gui_editop('CUT'), 'COPY': gui_editop('COPY'),
        'PASTE': gui_editop('PASTE'), 'SELECTALL': gui_editop('SELECTALL'),
        'FIND': gui_find, 'REPLACE': gui_replace,
        'FONTDIALOG': gui_fontdialog, 'SETFONT': gui_setfont,
        'SETTHEME': gui_settheme,
        'FINDREPLACE': gui_findreplace,
        'SHOW': gui_show_id, 'HIDE': gui_hide_id, 'VISIBLE': gui_visible,
        'TABTEXT': gui_tabtext, 'SETTABTEXT': gui_settabtext,
        'SETTABTITLE': gui_settabtitle, 'SELECTTAB': gui_selecttab,
        'TABCOUNT': gui_tabcount,
        'ENABLE': gui_enable, 'DISABLE': gui_disable,
        'SETVALUE': gui_setvalue, 'VALUE': gui_value,
        'ADDTAB': gui_addtab,
    }))

    bare = {
        'LEN': str_len, 'ABS': math_abs, 'ROUND': math_round,
        'FLOOR': math_floor, 'CEIL': math_ceil, 'SQRT': math_sqrt,
        'MIN': math_min, 'MAX': math_max, 'RAND': math_rand,
        'RANDINT': math_randint, 'UPPER': str_upper, 'LOWER': str_lower,
        'TRIM': str_trim, 'TOINT': str_toint, 'TOFLOAT': str_tofloat,
        'TOSTRING': str_tostring, 'INT_PARSE': str_toint,
        'LEFT': str_left, 'RIGHT': str_right, 'MID': str_mid,
        'REPLACE': str_replace, 'SPLIT': str_split, 'JOIN': str_join,
        'INSTR': str_instr, 'CONTAINS': str_contains,
        'STARTSWITH': str_startswith, 'ENDSWITH': str_endswith,
        'CHR': str_chr, 'ASC': str_asc, 'TIMER': sys_timer,
    }
    for name, fn in bare.items():
        env.declare(name, Builtin(name, fn))
