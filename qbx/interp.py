"""QBX tree-walking interpreter."""
import sys
from .runtime import (QBXError, QList, QDict, QFunction, QInstance, QClass,
                      Namespace, Builtin, Env, ReturnSignal, ExitSignal,
                      PyVal, wrap_py, unwrap_qbx,
                      type_name, to_display, truthy, values_equal)
from .builtins import install_builtins

COLOR_NAMES = {'BLACK': 0, 'RED': 1, 'GREEN': 2, 'YELLOW': 3, 'BLUE': 4,
               'MAGENTA': 5, 'CYAN': 6, 'WHITE': 7}


def color_code(v, base, node=None):
    """Map a color name or 0-15 int to an ANSI code offset (fg base 30,
    bg base 40). Bright colors are 8-15 or BRIGHT_<name>."""
    if isinstance(v, bool):
        v = int(v)
    if isinstance(v, (int, float)):
        n = int(v)
        if n < 0 or n > 15:
            raise QBXError('TypeError', 'Color index must be 0-15.', node.line, node.col)
        return base + (n & 7) + (60 if n > 7 else 0)
    s = str(v).upper().replace(' ', '_')
    bright = False
    if s.startswith('BRIGHT_'):
        bright = True
        s = s[7:]
    if s not in COLOR_NAMES:
        raise QBXError('TypeError', "Unknown color '%s'." % v, node.line, node.col)
    return base + COLOR_NAMES[s] + (60 if bright else 0)

TYPE_ALIASES = {
    'INT': 'INT', 'INTEGER': 'INT', 'FLOAT': 'FLOAT', 'DOUBLE': 'FLOAT',
    'STRING': 'STRING', 'STR': 'STRING', 'BOOL': 'BOOL', 'BOOLEAN': 'BOOL',
    'LIST': 'LIST', 'DICT': 'DICT',
}


class BoundMethod:
    __slots__ = ('inst', 'fn')

    def __init__(self, inst, fn):
        self.inst = inst
        self.fn = fn


_NO_FIELD = object()
_PY_MISSING = object()


def coerce(value, typ, node):
    if typ is None or typ in ('CLASS', 'LIST', 'DICT'):
        return value
    if typ == 'INT':
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value.strip())
            except ValueError:
                raise QBXError('TypeError', 'Expected INT but received STRING.',
                               node.line, node.col)
        raise QBXError('TypeError', 'Expected INT but received %s.' % type_name(value),
                       node.line, node.col)
    if typ == 'FLOAT':
        if isinstance(value, bool):
            return float(value)
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value.strip())
            except ValueError:
                raise QBXError('TypeError', 'Expected FLOAT but received STRING.',
                               node.line, node.col)
        raise QBXError('TypeError', 'Expected FLOAT but received %s.' % type_name(value),
                       node.line, node.col)
    if typ == 'STRING':
        return to_display(value)
    if typ == 'BOOL':
        return truthy(value)
    raise QBXError('TypeError', 'Unknown type %r.' % typ, node.line, node.col)


class Interpreter:
    def __init__(self, filename, headless=False, out=None):
        self.filename = filename
        self.headless = headless
        self.out = out if out is not None else sys.stdout
        self.functions = {}
        self.classes = {}
        self.windows = []
        self.env = Env(None, 'module')
        self.gui_api = None
        self.script_args = []
        self.color_fg = None
        self.color_bg = None
        install_builtins(self)

    # -- helpers ----------------------------------------------------------
    def warn(self, msg, node=None):
        line = '%s:%s' % (self.filename, node.line if node else '?')
        sys.stderr.write('Warning: %s (%s)\n' % (msg, line))

    def format_error(self, e):
        if e.filename:
            e.filename = e.filename or self.filename
        return e.format()

    def exec_block(self, stmts, env):
        for st in stmts:
            self.exec_stmt(st, env)

    # -- program ----------------------------------------------------------
    def run(self, program):
        for stmt in program:
            if stmt.kind == 'FuncDef':
                self.exec_stmt(stmt, self.env)
            elif stmt.kind == 'ClassDef':
                self.exec_stmt(stmt, self.env)
        for stmt in program:
            self.exec_stmt(stmt, self.env)

    # -- statements ---------------------------------------------------------
    def exec_stmt(self, node, env):
        k = node.kind
        if k == 'ExprStmt':
            self.eval(node.expr, env)
        elif k == 'Assign':
            self.do_assign(node, env)
        elif k == 'Dim':
            self.do_dim(node, env)
        elif k == 'Print':
            vals = [to_display(self.eval(e, env)) for e in node.exprs]
            line = ' '.join(vals)
            if self.color_fg is not None or self.color_bg is not None:
                codes = []
                if self.color_fg is not None:
                    codes.append(str(self.color_fg))
                if self.color_bg is not None:
                    codes.append(str(self.color_bg))
                line = '\x1b[' + ';'.join(codes) + 'm' + line + '\x1b[0m'
            self.out.write(line + '\n')
        elif k == 'Color':
            self.do_color(node, env)
        elif k == 'If':
            for cond, body in node.branches:
                if truthy(self.eval(cond, env)):
                    self.exec_block(body, env)
                    return
            if node.else_body:
                self.exec_block(node.else_body, env)
        elif k == 'While':
            while truthy(self.eval(node.cond, env)):
                try:
                    self.exec_block(node.body, env)
                except ExitSignal as x:
                    if x.kind == 'WHILE':
                        break
                    raise
        elif k == 'Do':
            self.do_do(node, env)
        elif k == 'For':
            self.do_for(node, env)
        elif k == 'ForEach':
            self.do_foreach(node, env)
        elif k == 'Select':
            self.do_select(node, env)
        elif k == 'Return':
            raise ReturnSignal(self.eval(node.value, env) if node.value else None)
        elif k == 'Exit':
            raise ExitSignal(node.exit_kind)
        elif k == 'Throw':
            msg = self.eval(node.value, env)
            raise QBXError('UserError', to_display(msg), node.line, node.col,
                           self.filename)
        elif k == 'FindReplace':
            initial = self.eval(node.initial, env) \
                if node.initial is not None else ''
            if self.gui_api:
                self.gui_api.findreplace(initial)
            else:
                self.out.write('[FINDREPLACE] requires a GUI.\n')
        elif k == 'Try':
            self.do_try(node, env)
        elif k == 'FuncDef':
            self.functions[node.name.upper()] = QFunction(
                node.name, node.params, node.body, node.ret, node.is_sub)
        elif k == 'ClassDef':
            self.classes[node.name.upper()] = QClass(
                node.name, node.fields, node.field_types, node.methods, node.ctor)
        elif k == 'Import':
            self.do_import(node, env)
        elif k == 'FromImport':
            self.do_from_import(node, env)
        elif k == 'Window':
            self.windows.append(node)
        else:
            raise QBXError('RuntimeError', 'Unknown statement %r' % k,
                           node.line, node.col, self.filename)

    def do_import(self, node, env):
        import importlib
        try:
            mod = importlib.import_module(node.module)
        except Exception as e:
            raise QBXError('ImportError',
                           "Cannot import module '%s': %s"
                           % (node.module, e), node.line, node.col,
                           self.filename)
        name = node.alias or node.module.split('.')[-1]
        env.declare(name, PyVal(mod), None)

    def do_from_import(self, node, env):
        import importlib
        try:
            mod = importlib.import_module(node.module)
        except Exception as e:
            raise QBXError('ImportError',
                           "Cannot import module '%s': %s"
                           % (node.module, e), node.line, node.col,
                           self.filename)
        for item, alias in node.items:
            val = getattr(mod, item, _PY_MISSING)
            if val is _PY_MISSING:
                raise QBXError('ImportError',
                               "Module '%s' has no attribute '%s'."
                               % (node.module, item), node.line, node.col,
                               self.filename)
            env.declare(alias or item, wrap_py(val), None)

    def call_py(self, fn, args, node):
        pyargs = [unwrap_qbx(a) for a in args]
        try:
            result = fn(*pyargs)
        except QBXError:
            raise
        except Exception as e:
            raise QBXError(type(e).__name__, str(e) or type(e).__name__,
                           getattr(node, 'line', None),
                           getattr(node, 'col', None), self.filename)
        return wrap_py(result)

    def py_attr(self, base, name, node):
        for attr in (name, name.lower()):
            v = getattr(base.obj, attr, _PY_MISSING)
            if v is not _PY_MISSING:
                return wrap_py(v)
        raise QBXError('NameError', "%s has no attribute '%s'." %
                       (type_name(base), name), node.line, node.col,
                       self.filename)

    def do_dim(self, node, env):
        if node.global_ and env.kind != 'module':
            for decl in node.decls:
                if decl.name.upper() in self.env.vars:
                    env.declare_global_ref(decl.name, self.env)
                    if decl.init is not None:
                        entry = self.env.vars[decl.name.upper()]
                        entry[0] = coerce(self.eval(decl.init, env), entry[1], decl)
                else:
                    value = self.eval(decl.init, env) if decl.init is not None else None
                    self.env.declare(decl.name, value, decl.typ)
                    env.declare_global_ref(decl.name, self.env)
            return
        for decl in node.decls:
            if env.kind != 'module':
                probe = env.parent
                while probe is not None:
                    if decl.name.upper() in probe.vars:
                        self.warn("local '%s' shadows an outer variable" % decl.name,
                                  decl)
                        break
                    probe = probe.parent
            typ = decl.typ
            cls = decl.cls
            if decl.init is not None:
                value = self.eval(decl.init, env)
            elif typ == 'LIST':
                value = QList()
            elif typ == 'DICT':
                value = QDict()
            elif typ in ('INT', 'FLOAT'):
                value = 0 if typ == 'INT' else 0.0
            elif typ == 'BOOL':
                value = False
            elif typ == 'STRING':
                value = ''
            else:
                value = None
            if typ == 'INT' and value is not None and not isinstance(value, bool):
                value = coerce(value, 'INT', decl)
            elif typ == 'FLOAT' and not isinstance(value, float):
                value = coerce(value, 'FLOAT', decl)
            elif typ == 'STRING':
                value = coerce(value, 'STRING', decl)
            elif typ == 'BOOL':
                value = truthy(value)
            if typ == 'CLASS' and cls and decl.init is None:
                qcls = self.classes.get(cls.upper())
                if not qcls:
                    raise QBXError('NameError', "Undefined class '%s'." % cls,
                                   decl.line, decl.col, self.filename)
                value = self.instantiate(qcls, [], decl)
            env.declare(decl.name, value, typ)

    def do_assign(self, node, env):
        value = self.eval(node.value, env)
        t = node.target
        if t.kind == 'Var':
            self.set_var(t.name, value, env, node)
        elif t.kind == 'Index':
            base = self.eval(t.base, env)
            idx = self.eval(t.index, env)
            if isinstance(base, QList):
                i = int(idx)
                if i < 0 or i >= len(base.items):
                    raise QBXError('IndexError', 'Index %s out of range (list has %d items).'
                                   % (idx, len(base.items)), node.line, node.col)
                base.items[i] = value
            elif isinstance(base, QDict):
                base.data[str(idx)] = value
            else:
                raise QBXError('TypeError', 'Cannot index-assign into %s.'
                               % type_name(base), node.line, node.col)
        elif t.kind == 'Member':
            base = self.eval(t.base, env)
            if isinstance(base, QDict):
                base.data[t.name] = value
            elif isinstance(base, QInstance):
                base.fields[t.name] = value
            elif isinstance(base, PyVal):
                try:
                    setattr(base.obj, t.name, unwrap_qbx(value))
                except AttributeError as e:
                    raise QBXError('AssignmentError',
                                   "Cannot set '%s' on %s: %s"
                                   % (t.name, type_name(base), e),
                                   node.line, node.col, self.filename)
            else:
                raise QBXError('TypeError', 'Cannot set member %r on %s.'
                               % (t.name, type_name(base)), node.line, node.col)
        else:
            raise QBXError('AssignmentError', 'Invalid assignment target.',
                           node.line, node.col)

    def do_for(self, node, env):
        start = int(self.eval(node.start, env))
        end = int(self.eval(node.end, env))
        step = int(self.eval(node.step, env)) if node.step is not None else 1
        if step == 0:
            raise QBXError('RuntimeError', 'FOR STEP cannot be 0.',
                           node.line, node.col, self.filename)
        i = start
        while (step > 0 and i <= end) or (step < 0 and i >= end):
            self.set_var(node.var, i, env, node)
            try:
                for st in node.body:
                    self.exec_stmt(st, env)
            except ExitSignal as x:
                if x.kind == 'FOR':
                    break
                raise
            i += step

    def do_foreach(self, node, env):
        it = self.eval(node.iter, env)
        if isinstance(it, QList):
            seq = list(it.items)
        elif isinstance(it, QDict):
            seq = list(it.data.keys())
        elif isinstance(it, str):
            seq = list(it)
        elif isinstance(it, PyVal):
            try:
                seq = [wrap_py(x) for x in iter(unwrap_qbx(it))]
            except TypeError:
                raise QBXError('TypeError', '%s is not iterable.'
                               % type_name(it), node.line, node.col,
                               self.filename)
        else:
            raise QBXError('TypeError', 'FOR EACH requires LIST, DICT or STRING, got %s.'
                           % type_name(it), node.line, node.col)
        for v in seq:
            self.set_var(node.var, v, env, node)
            try:
                for st in node.body:
                    self.exec_stmt(st, env)
            except ExitSignal as x:
                if x.kind == 'FOR':
                    break
                raise

    def do_select(self, node, env):
        v = self.eval(node.expr, env)
        for values, body in node.cases:
            matched = False
            for cv in values:
                if cv[0] == 'range':
                    lo = self.eval(cv[1], env)
                    hi = self.eval(cv[2], env)
                    if values_equal(v, lo) or values_equal(v, hi) or \
                       (isinstance(v, (int, float)) and isinstance(lo, (int, float))
                        and isinstance(hi, (int, float)) and lo <= v <= hi):
                        matched = True
                else:
                    cval = self.eval(cv[1], env)
                    if values_equal(v, cval):
                        matched = True
                if matched:
                    break
            if matched:
                for st in body:
                    self.exec_stmt(st, env)
                return
        if node.else_body:
            for st in node.else_body:
                self.exec_stmt(st, env)

    def do_do(self, node, env):
        if node.pre_kind is None:
            while True:
                try:
                    for st in node.body:
                        self.exec_stmt(st, env)
                except ExitSignal as x:
                    if x.kind == 'DO':
                        break
                    raise
                if node.post_kind == 'WHILE' and not truthy(self.eval(node.post_cond, env)):
                    break
                if node.post_kind == 'UNTIL' and truthy(self.eval(node.post_cond, env)):
                    break
            return
        cond_ok = truthy(self.eval(node.pre_cond, env))
        if node.pre_kind == 'UNTIL':
            cond_ok = not cond_ok
        while cond_ok:
            try:
                for st in node.body:
                    self.exec_stmt(st, env)
            except ExitSignal as x:
                if x.kind == 'DO':
                    break
                raise
            c = truthy(self.eval(node.pre_cond, env))
            if node.pre_kind == 'UNTIL':
                cond_ok = not c
            else:
                cond_ok = c

    def do_color(self, node, env):
        fg = self.eval(node.fg, env) if node.fg is not None else None
        bg = self.eval(node.bg, env) if node.bg is not None else None
        if node.fg is None:
            self.color_fg = None
            self.color_bg = None
            return
        self.color_fg = color_code(fg, 30, node)
        self.color_bg = color_code(bg, 40, node) if node.bg is not None else None

    def do_try(self, node, env):
        try:
            for st in node.body:
                self.exec_stmt(st, env)
        except QBXError as e:
            if node.catch_body is None:
                raise
            if node.catch_name:
                msg = e.message
                if e.line is not None:
                    msg = '%s (at %s:%s:%s)' % (msg, e.filename or self.filename,
                                                e.line, e.col or 0)
                env.declare(node.catch_name, msg, 'STRING')
            for st in node.catch_body:
                self.exec_stmt(st, env)
        finally:
            if node.finally_body:
                for st in node.finally_body:
                    self.exec_stmt(st, env)

    # -- expressions --------------------------------------------------------
    def eval(self, node, env):
        k = node.kind
        if k == 'Num' or k == 'Bool' or k == 'Null' or k == 'Str':
            if k == 'Str':
                return self.eval_str(node, env)
            return node.value
        if k == 'Var':
            return self.get_var(node.name, env, node)
        if k == 'ListLit':
            return QList([self.eval(e, env) for e in node.items])
        if k == 'DictLit':
            d = QDict()
            for key_e, val_e in node.pairs:
                key = self.eval(key_e, env)
                d.data[key if isinstance(key, str) else to_display(key)] = \
                    self.eval(val_e, env)
            return d
        if k == 'Bin':
            return self.eval_bin(node, env)
        if k == 'Unary':
            v = self.eval(node.operand, env)
            if node.op == 'NOT':
                return not truthy(v)
            return -v
        if k == 'Member':
            return self.eval_member(node, env)
        if k == 'Index':
            base = self.eval(node.base, env)
            idx = self.eval(node.index, env)
            return self.eval_index(base, idx, node)
        if k == 'Call':
            return self.eval_call(node, env)
        if k == 'New':
            qcls = self.classes.get(node.cls.upper())
            if not qcls:
                raise QBXError('NameError', "Undefined class '%s'." % node.cls,
                               node.line, node.col, self.filename)
            args = [self.eval(a, env) for a in node.args]
            return self.instantiate(qcls, args, node)
        raise QBXError('RuntimeError', 'Unknown expression %r' % k,
                       node.line, node.col, self.filename)

    def eval_str(self, node, env):
        out = []
        for p in node.parts:
            if isinstance(p, str):
                out.append(p)
            else:
                out.append(to_display(self.eval(p, env)))
        return ''.join(out)

    def eval_bin(self, node, env):
        op = node.op
        if op == 'AND':
            l = self.eval(node.left, env)
            if not truthy(l):
                return False
            return truthy(self.eval(node.right, env))
        if op == 'OR':
            l = self.eval(node.left, env)
            if truthy(l):
                return True
            return truthy(self.eval(node.right, env))
        l = self.eval(node.left, env)
        r = self.eval(node.right, env)
        if op in ('=', '=='):
            return values_equal(l, r)
        if op in ('<>', '!='):
            return not values_equal(l, r)
        if op == '+':
            if isinstance(l, str) or isinstance(r, str):
                return to_display(l) + to_display(r)
            return l + r
        if op == '-':
            return l - r
        if op == '*':
            return l * r
        if op == '/':
            if r == 0:
                raise QBXError('RuntimeError', 'Division by zero.',
                               node.line, node.col, self.filename)
            res = l / r
            if isinstance(l, int) and isinstance(r, int) and l % r == 0:
                return l // r
            return res
        if op == '%':
            if r == 0:
                raise QBXError('RuntimeError', 'Modulo by zero.',
                               node.line, node.col, self.filename)
            return l % r
        if op == 'MOD':
            if r == 0:
                raise QBXError('RuntimeError', 'Modulo by zero.',
                               node.line, node.col, self.filename)
            return l % r
        if op == '<':
            return l < r
        if op == '>':
            return l > r
        if op == '<=':
            return l <= r
        if op == '>=':
            return l >= r
        raise QBXError('RuntimeError', 'Unknown operator %r' % op,
                       node.line, node.col, self.filename)

    def eval_member(self, node, env):
        base = self.eval(node.base, env)
        name = node.name
        if isinstance(base, QInstance):
            if name in base.fields:
                return base.fields[name]
            m = base.klass.methods.get(name)
            if m:
                return BoundMethod(base, m)
            raise QBXError('NameError', "Undefined member '%s' on %s." %
                           (name, base.klass.name), node.line, node.col,
                           self.filename)
        if isinstance(base, QDict):
            if name == 'COUNT':
                return len(base.data)
            if name in base.data:
                return base.data[name]
            for k in base.data:
                if k.upper() == name:
                    return base.data[k]
            raise QBXError('NameError', "Key '%s' not found." % name,
                           node.line, node.col, self.filename)
        if isinstance(base, QList):
            if name == 'COUNT':
                return len(base.items)
            raise QBXError('NameError', "Undefined list member '%s'." % name,
                           node.line, node.col, self.filename)
        if isinstance(base, Namespace):
            fn = base.funcs.get(name)
            if fn:
                return fn
            raise QBXError('NameError', "Undefined function '%s.%s'." %
                           (base.name, name), node.line, node.col, self.filename)
        if isinstance(base, QClass):
            raise QBXError('NameError', "Class '%s' has no static member '%s'."
                           % (base.name, name), node.line, node.col, self.filename)
        if isinstance(base, PyVal):
            return self.py_attr(base, name, node)
        raise QBXError('TypeError', 'Value of type %s has no members.'
                       % type_name(base), node.line, node.col, self.filename)

    def eval_index(self, base, idx, node):
        if isinstance(base, QList):
            i = int(idx)
            if i < 0 or i >= len(base.items):
                raise QBXError('IndexError', 'Index %s out of range (list has %d items).'
                               % (idx, len(base.items)), node.line, node.col)
            return base.items[i]
        if isinstance(base, QDict):
            key = idx if isinstance(idx, str) else to_display(idx)
            if key in base.data:
                return base.data[key]
            for k in base.data:
                if k.upper() == key:
                    return base.data[k]
            raise QBXError('NameError', "Key '%s' not found." % key,
                           node.line, node.col, self.filename)
        if isinstance(base, PyVal):
            getter = getattr(base.obj, '__getitem__', None)
            if getter is None:
                raise QBXError('TypeError', 'Cannot index into %s.'
                               % type_name(base), node.line, node.col,
                               self.filename)
            try:
                return wrap_py(getter(unwrap_qbx(idx)))
            except Exception as e:
                raise QBXError('IndexError', str(e) or type(e).__name__,
                               node.line, node.col, self.filename)
        if isinstance(base, str):
            i = int(idx)
            if i < 0 or i >= len(base):
                raise QBXError('IndexError', 'String index %s out of range.' % idx,
                               node.line, node.col, self.filename)
            return base[i]
        raise QBXError('TypeError', 'Cannot index into %s.' % type_name(base),
                       node.line, node.col, self.filename)

    def eval_call(self, node, env):
        f = node.func
        args = [self.eval(a, env) for a in node.args]
        if f.kind == 'Var':
            name = f.name.upper()
            if name in self.functions:
                return self.call_function(self.functions[name], args, node)
            try:
                val = self.get_var(f.name, env, node)
            except QBXError:
                raise QBXError('NameError', "Undefined function '%s'." % f.name,
                               node.line, node.col, self.filename)
            if isinstance(val, Builtin):
                return val.fn(self, node, args)
            if isinstance(val, BoundMethod):
                return self.call_method(val.inst, val.fn, args)
            if isinstance(val, PyVal):
                if callable(val.obj):
                    return self.call_py(val.obj, args, node)
                raise QBXError('TypeError', "'%s' is not callable." % f.name,
                               node.line, node.col, self.filename)
            raise QBXError('NameError', "'%s' is not a function." % f.name,
                           node.line, node.col, self.filename)
        if f.kind == 'Member':
            base = self.eval(f.base, env)
            name = f.name
            if isinstance(base, QInstance):
                m = base.klass.methods.get(name)
                if not m:
                    raise QBXError('NameError', "Undefined method '%s' on %s."
                                   % (name, base.klass.name), node.line, node.col,
                                   self.filename)
                return self.call_method(base, m, args)
            if isinstance(base, QList):
                return self.list_method(base, name, args, node)
            if isinstance(base, QDict):
                return self.dict_method(base, name, args, node)
            if isinstance(base, Namespace):
                fn = base.funcs.get(name)
                if fn:
                    return fn(self, node, args)
                raise QBXError('NameError', "Undefined function '%s.%s'." %
                               (base.name, name), node.line, node.col, self.filename)
            if isinstance(base, PyVal):
                obj = base.obj
                fn = _PY_MISSING
                for attr in (name, name.lower()):
                    fn = getattr(obj, attr, _PY_MISSING)
                    if fn is not _PY_MISSING:
                        break
                if fn is _PY_MISSING:
                    raise QBXError('NameError', "%s has no attribute '%s'." %
                                   (type_name(base), name), node.line,
                                   node.col, self.filename)
                if not callable(fn):
                    raise QBXError('TypeError', "'%s' is not callable." % name,
                                   node.line, node.col, self.filename)
                return self.call_py(fn, args, node)
            raise QBXError('TypeError', "Cannot call method '%s' on %s."
                           % (name, type_name(base)), node.line, node.col,
                           self.filename)
        raise QBXError('RuntimeError', 'Cannot call %r.' % f.kind,
                       node.line, node.col, self.filename)

    # -- collections ---------------------------------------------------------
    def list_method(self, lst, name, args, node):
        if name == 'ADD':
            lst.items.append(args[0])
            return None
        if name == 'INSERT':
            lst.items.insert(int(args[0]), args[1])
            return None
        if name == 'REMOVE':
            lst.items.remove(args[0])
            return None
        if name == 'REMOVEAT':
            i = int(args[0])
            if i < 0 or i >= len(lst.items):
                raise QBXError('IndexError',
                               'Index %s out of range (list has %d items).'
                               % (i, len(lst.items)), node.line, node.col,
                               self.filename)
            return lst.items.pop(i)
        if name == 'SORT':
            lst.items.sort(key=lambda x: (isinstance(x, str), x))
            return None
        if name == 'REVERSE':
            lst.items.reverse()
            return None
        if name == 'POP':
            if not lst.items:
                raise QBXError('IndexError', 'POP from empty list.',
                               node.line, node.col, self.filename)
            return lst.items.pop()
        if name == 'CONTAINS':
            return args[0] in lst.items
        if name == 'CLEAR':
            lst.items.clear()
            return None
        raise QBXError('NameError', "Undefined list method '%s'." % name,
                       node.line, node.col, self.filename)

    def dict_method(self, d, name, args, node):
        if name == 'KEYS':
            return QList(list(d.data.keys()))
        if name == 'VALUES':
            return QList(list(d.data.values()))
        if name == 'CONTAINS':
            key = args[0] if isinstance(args[0], str) else to_display(args[0])
            return key in d.data or any(k.upper() == key for k in d.data)
        if name == 'REMOVE':
            key = args[0] if isinstance(args[0], str) else to_display(args[0])
            if key in d.data:
                del d.data[key]
                return
            for k in list(d.data):
                if k.upper() == key:
                    del d.data[k]
                    return
            raise QBXError('NameError', "Key '%s' not found." % key,
                           node.line, node.col, self.filename)
        if name == 'CLEAR':
            d.data.clear()
            return None
        raise QBXError('NameError', "Undefined dict method '%s'." % name,
                       node.line, node.col, self.filename)

    # -- variables -----------------------------------------------------------
    def get_var(self, name, env, node):
        n = name.upper()
        e = env
        while e is not None:
            if n in e.vars:
                entry = e.vars[n]
                if isinstance(entry[2], Env):
                    return entry[2].vars[n][0]
                return entry[0]
            if e.instance is not None:
                v = self._field(e.instance, n)
                if v is not _NO_FIELD:
                    return v
            e = e.parent
        raise QBXError('NameError', "Undefined variable '%s'." % name,
                       node.line, node.col, self.filename)

    def set_var(self, name, value, env, node):
        n = name.upper()
        e = env
        while e is not None:
            if n in e.vars:
                entry = e.vars[n]
                if isinstance(entry[2], Env):
                    tgt = entry[2].vars[n]
                    tgt[0] = coerce(value, tgt[1], node)
                else:
                    entry[0] = coerce(value, entry[1], node)
                return
            if e.instance is not None:
                if self._has_field(e.instance, n):
                    e.instance.fields[self._field_key(e.instance, n)] = value
                    return
            e = e.parent
        env.vars[n] = [value, None, 'normal']

    @staticmethod
    def _field_key(inst, n):
        if n in inst.fields:
            return n
        for k in inst.fields:
            if k.upper() == n:
                return k
        return None

    def _has_field(self, inst, n):
        return self._field_key(inst, n) is not None

    def _field(self, inst, n):
        k = self._field_key(inst, n)
        return _NO_FIELD if k is None else inst.fields[k]

    # -- classes / instances -------------------------------------------------
    def instantiate(self, qcls, args, node):
        inst = QInstance(qcls, {})
        for fname in qcls.fields:
            ftyp = qcls.field_types.get(fname)
            if ftyp == 'STRING':
                inst.fields[fname] = ''
            elif ftyp == 'INT':
                inst.fields[fname] = 0
            elif ftyp == 'FLOAT':
                inst.fields[fname] = 0.0
            elif ftyp == 'BOOL':
                inst.fields[fname] = False
            elif ftyp == 'LIST':
                inst.fields[fname] = QList()
            elif ftyp == 'DICT':
                inst.fields[fname] = QDict()
            else:
                inst.fields[fname] = None
        if qcls.ctor:
            menv = Env(self.env, 'local')
            menv.instance = inst
            self.bind_args(qcls.ctor, args, menv, node)
            try:
                for st in qcls.ctor.body:
                    self.exec_stmt(st, menv)
            except ReturnSignal:
                pass
        return inst

    def call_method(self, inst, fn, args, node_line=None):
        menv = Env(self.env, 'local')
        menv.instance = inst
        self.bind_args(fn, args, menv, None)
        try:
            for st in fn.body:
                self.exec_stmt(st, menv)
        except ReturnSignal as r:
            if fn.ret:
                return coerce(r.value, fn.ret, None)
            return r.value
        return None

    def bind_args(self, fn, args, env, node):
        if len(args) != len(fn.params):
            raise QBXError('ArgError', '%s expects %d argument(s), got %d.'
                           % (fn.name, len(fn.params), len(args)),
                           node.line if node else None, node.col if node else None,
                           self.filename)
        for (pname, ptyp), a in zip(fn.params, args):
            env.declare(pname, coerce(a, ptyp, node) if ptyp else a, ptyp)

    # -- dispatch used by call sites ------------------------------------------
    def call_function(self, fn, args, node):
        if isinstance(fn, Builtin):
            return fn.fn(self, node, args)
        menv = Env(self.env, 'local')
        self.bind_args(fn, args, menv, node)
        try:
            for st in fn.body:
                self.exec_stmt(st, menv)
        except ReturnSignal as r:
            if fn.ret_type:
                return coerce(r.value, fn.ret_type, node)
            return r.value
        return None

    def call_by_name(self, name, args, node):
        fn = self.functions.get(name.upper())
        if not fn:
            raise QBXError('NameError', "Undefined subroutine '%s'." % name,
                           node.line if node else None,
                           node.col if node else None, self.filename)
        return self.call_function(fn, args, node)
