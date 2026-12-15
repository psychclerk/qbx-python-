"""QBX runtime values, environments and errors."""

import os


class QBXError(Exception):
    def __init__(self, category, message, line=None, col=None, filename=''):
        super().__init__(message)
        self.category = category
        self.message = message
        self.line = line
        self.col = col
        self.filename = filename
        self.note = getattr(self, 'note', '')

    def _source_line(self):
        """Return (lineno, text) of the offending source line, or (None, '')."""
        if not self.filename or self.line is None:
            return None, ''
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                lines = f.read().split('\n')
            i = self.line - 1
            if 0 <= i < len(lines):
                return self.line, lines[i]
        except Exception:
            pass
        return None, ''

    def format(self, color=None):
        """Render a compiler-style diagnostic with source line and caret."""
        if color is None:
            try:
                import sys
                color = sys.stderr.isatty()
            except Exception:
                color = False
        R = '\x1b[91m' if color else ''
        C = '\x1b[96m' if color else ''
        B = '\x1b[1m' if color else ''
        D = '\x1b[2m' if color else ''
        N = '\x1b[0m' if color else ''

        out = [B + R + 'ERROR' + N + ' [' + self.category + ']: '
               + self.message]
        if self.filename:
            out.append('%s  --> %s:%s:%s%s'
                       % (C, self.filename,
                          self.line if self.line is not None else '?',
                          self.col or 0, N))
        lineno, text = self._source_line()
        if text is not None:
            num = str(self.line)
            pad = ' ' * (len(num) + 1)
            err_col = self.col or 1
            out.append('%s%s%s |%s' % (D, pad, N, N))
            out.append('%s%s%s | %s' % (D, num, N, text))
            out.append('%s%s%s | %s%s^%s'
                       % (D, pad, N, ' ' * max(0, err_col - 1), R, N))
        if getattr(self, 'note', ''):
            out.append('%snote: %s%s' % (D, self.note, N))
        return '\n'.join(out)


class QList:
    __slots__ = ('items',)

    def __init__(self, items=None):
        self.items = list(items) if items is not None else []


class QDict:
    __slots__ = ('data',)

    def __init__(self, data=None):
        self.data = dict(data) if data is not None else {}


class QFunction:
    __slots__ = ('name', 'params', 'body', 'ret_type', 'is_sub')

    def __init__(self, name, params, body, ret_type, is_sub):
        self.name = name
        self.params = params
        self.body = body
        self.ret_type = ret_type
        self.is_sub = is_sub


class QClass:
    __slots__ = ('name', 'fields', 'field_types', 'methods', 'ctor')

    def __init__(self, name, fields, field_types, methods, ctor):
        self.name = name
        self.fields = fields
        self.field_types = field_types
        self.methods = methods
        self.ctor = ctor


class QInstance:
    __slots__ = ('klass', 'fields')

    def __init__(self, klass, fields):
        self.klass = klass
        self.fields = fields


class Namespace:
    __slots__ = ('name', 'funcs')

    def __init__(self, name, funcs):
        self.name = name
        self.funcs = funcs


class Builtin:
    __slots__ = ('name', 'fn')

    def __init__(self, name, fn):
        self.name = name
        self.fn = fn


class PyVal:
    """A Python object (module, class, callable or instance) usable from QBX."""
    __slots__ = ('obj', 'label')

    def __init__(self, obj, label=None):
        self.obj = obj
        self.label = label


def wrap_py(v):
    """Convert a plain Python value into its QBX representation."""
    if v is None or isinstance(v, (bool, int, float, str, QList, QDict,
                                   QInstance, QFunction, Builtin, Namespace,
                                   PyVal)):
        return v
    if isinstance(v, (list, tuple, set, frozenset)):
        return QList([wrap_py(x) for x in v])
    if isinstance(v, dict):
        return QDict({str(k): wrap_py(x) for k, x in v.items()})
    return PyVal(v)


def unwrap_qbx(v):
    """Convert a QBX value into a plain Python value for calling out."""
    if isinstance(v, QList):
        return [unwrap_qbx(x) for x in v.items]
    if isinstance(v, QDict):
        return {k: unwrap_qbx(x) for k, x in v.data.items()}
    if isinstance(v, PyVal):
        return v.obj
    return v


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class ExitSignal(Exception):
    def __init__(self, kind):
        self.kind = kind


class Env:
    """vars: NAME -> [value, declared_type, tag].

    tag is 'normal' or, for a GLOBAL re-declaration inside a routine, the
    module-level Env the name really lives in.
    """

    __slots__ = ('vars', 'parent', 'kind', 'instance')

    def __init__(self, parent, kind):
        self.vars = {}
        self.parent = parent
        self.kind = kind
        self.instance = None

    def declare(self, name, value, typ=None):
        self.vars[name.upper()] = [value, typ, 'normal']

    def declare_global_ref(self, name, target):
        self.vars[name.upper()] = [None, None, target]


def type_name(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'BOOL'
    if isinstance(v, int):
        return 'INT'
    if isinstance(v, float):
        return 'FLOAT'
    if isinstance(v, str):
        return 'STRING'
    if isinstance(v, QList):
        return 'LIST'
    if isinstance(v, QDict):
        return 'DICT'
    if isinstance(v, QInstance):
        return 'CLASS'
    if isinstance(v, PyVal):
        import types
        if isinstance(v.obj, types.ModuleType):
            return 'MODULE'
        if isinstance(v.obj, type):
            return 'PYCLASS'
        if callable(v.obj):
            return 'PYFUNC'
        return 'PYOBJECT'
    return type(v).__name__


def to_display(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'TRUE' if v else 'FALSE'
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e15:
            return str(int(v))
        return repr(v)
    if isinstance(v, str):
        return v
    if isinstance(v, QList):
        return '[' + ', '.join(to_display(x) for x in v.items) + ']'
    if isinstance(v, QDict):
        return '{' + ', '.join('%s: %s' % (k, to_display(x)) for k, x in v.data.items()) + '}'
    if isinstance(v, QInstance):
        return '<%s object>' % v.klass.name
    if isinstance(v, PyVal):
        import types
        if isinstance(v.obj, types.ModuleType):
            return '<module %s>' % v.obj.__name__
        if isinstance(v.obj, type):
            return '<python class %s>' % v.obj.__name__
        if callable(v.obj):
            return '<python function %s>' % (
                getattr(v.obj, '__name__', 'callable'))
        return '<python %s>' % type(v.obj).__name__
    if isinstance(v, (QFunction, Builtin)):
        return '<function %s>' % v.name
    return str(v)


def truthy(v):
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return len(v) > 0
    if isinstance(v, (QList, QDict)):
        return len(v.items if isinstance(v, QList) else v.data) > 0
    return True


def values_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return truthy(a) == truthy(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if isinstance(a, QInstance) or isinstance(b, QInstance):
        return a is b
    if isinstance(a, str) != isinstance(b, str):
        if isinstance(a, (int, float)) or isinstance(b, (int, float)):
            return False
        return False
    return a == b
