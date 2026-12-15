"""QBX parser: builds a generic Node tree from tokens."""
import os

from .runtime import QBXError
from .lexer import tokenize

WIDGET_KINDS = {
    'HEADING', 'LABEL', 'TEXTBOX', 'PASSWORD', 'NUMBERBOX', 'SPINBOX',
    'TEXTAREA', 'CHECKBOX', 'DROPDOWN', 'LISTBOX', 'DATEBOX', 'TIMEBOX',
    'BUTTON', 'SLIDER', 'IMAGE', 'PROGRESSBAR', 'BADGE', 'TABLEVIEW',
    'LISTVIEW', 'TREEVIEW', 'CODEEDITOR', 'CHART', 'FILEPICKER',
    'FOLDERPICKER', 'COLORPICKER', 'MENUITEM', 'TOOL',
    'ALERT', 'NOTIFICATION', 'TOOLTIP', 'WEBVIEW', 'HTMLVIEW', 'MARKDOWN',
}
CONTAINER_KINDS = {
    'LAYOUT', 'PANEL', 'SCROLL', 'GROUP', 'TABCONTROL', 'SPLITTER', 'ROW',
    'COLUMN', 'GRID', 'STACK', 'MENU', 'MENUBAR', 'TAB', 'TOOLBAR',
}
WINDOW_KINDS = {'WINDOW', 'DIALOG'}
ATTR_NAMES = {
    'TITLE', 'SIZE', 'PLACEHOLDER', 'MIN', 'MAX', 'VALUE',
    'ONCLICK', 'ONCHANGE', 'ONSUBMIT', 'ONCLOSE', 'ITEMS', 'CHOICES',
    'COLS', 'TEXT', 'TOOLTIP', 'FORMAT', 'STEP', 'CHECKED', 'READONLY',
    'ENABLED', 'FLEX', 'SPAN', 'ICON', 'ORIENTATION',
    'SEL', 'SELINDEX',
    'EXPAND', 'ICON', 'HIDDEN', 'WILDCARD', 'PROMPT',
    'SASHPOS', 'STATUSBAR', 'URL', 'ID', 'SCROLLRATE', 'STARTOPEN',
    'LINEVAR', 'THEME',
}

WIDGETS_WITH_LABEL = {
    'TEXTBOX', 'PASSWORD', 'NUMBERBOX', 'SPINBOX', 'TEXTAREA', 'CHECKBOX',
    'DROPDOWN', 'LISTBOX', 'DATEBOX', 'TIMEBOX', 'SLIDER', 'IMAGE',
    'PROGRESSBAR', 'TABLEVIEW', 'LISTVIEW', 'TREEVIEW', 'CODEEDITOR',
    'FILEPICKER', 'FOLDERPICKER', 'COLORPICKER',
}


def is_attr_for(kind, u):
    """LABEL is an attribute of input widgets, a widget kind elsewhere."""
    return u in ATTR_NAMES or (u == 'LABEL' and kind in WIDGETS_WITH_LABEL)


class Node:
    def __init__(self, kind, line, col, **kw):
        self.kind = kind
        self.line = line
        self.col = col
        self.__dict__.update(kw)


class Parser:
    def __init__(self, tokens, filename=''):
        self.toks = tokens
        self.i = 0
        self.filename = filename

    # ---- token helpers -------------------------------------------------
    def peek(self, k=0):
        j = min(self.i + k, len(self.toks) - 1)
        return self.toks[j]

    def advance(self):
        t = self.toks[self.i]
        if t.kind != 'EOF':
            self.i += 1
        return t

    def at(self, value=None, kind=None):
        t = self.peek()
        if kind is not None:
            return t.kind == kind
        if value is None:
            return False
        if t.kind == 'NAME':
            return t.value.upper() == value
        if t.kind == 'OP':
            return t.value == value
        return False

    def accept(self, value=None, kind=None):
        if self.at(value, kind):
            return self.advance()
        return None

    def expect(self, value=None, kind=None):
        if not self.at(value, kind):
            t = self.peek()
            want = value if value is not None else (kind or 'token')
            got = repr(t.value) if t.kind != 'EOF' else 'end of file'
            self.error("Expected %s but found %s" % (want, got), t)
        return self.advance()

    def error(self, msg, tok=None):
        tok = tok or self.peek()
        raise QBXError('SyntaxError', msg, tok.line, tok.col, self.filename)

    def skip_seps(self):
        while self.peek().kind in ('NEWLINE', 'COLON'):
            self.advance()

    def skip_nl(self):
        while self.peek().kind == 'NEWLINE':
            self.advance()

    # ---- program / blocks ----------------------------------------------
    def parse_program(self):
        return self.parse_block(())

    def parse_block(self, stops):
        stops = {s.upper() for s in stops}
        stmts = []
        while True:
            t = self.peek()
            if t.kind == 'EOF':
                break
            if t.kind == 'NAME' and t.value.upper() in stops:
                break
            if t.kind == 'NAME' and t.value.upper() == 'INCLUDE':
                self.advance()
                stmts.extend(self.parse_include(stops))
                continue
            if t.kind in ('NEWLINE', 'COLON'):
                self.advance()
                continue
            stmts.append(self.parse_statement())
            while self.peek().kind in ('NEWLINE', 'COLON'):
                self.advance()
        return stmts

    def parse_include(self, stops):
        tok = self.expect(kind='STRING')
        path = tok.value
        base = os.path.dirname(os.path.abspath(self.filename)) \
            if self.filename else os.getcwd()
        full = path if os.path.isabs(path) else \
            os.path.normpath(os.path.join(base, path))
        key = os.path.abspath(full)
        stack = getattr(self, '_include_stack', None)
        if stack is None:
            stack = self._include_stack = set()
        if key in stack:
            raise QBXError('ImportError',
                           "Circular INCLUDE: %s" % path,
                           tok.line, tok.col, self.filename)
        if not os.path.exists(full):
            raise QBXError('ImportError', "INCLUDE file not found: %s" % path,
                           tok.line, tok.col, self.filename)
        save_toks, save_i, save_fn = self.toks, self.i, self.filename
        stack.add(key)
        try:
            with open(full, 'r', encoding='utf-8') as f:
                src = f.read()
            self.toks = tokenize(src, full)
            self.i = 0
            self.filename = full
            stmts = self.parse_block(stops)
        finally:
            stack.discard(key)
            self.toks, self.i, self.filename = save_toks, save_i, save_fn
        return stmts

    # ---- statements ------------------------------------------------------
    def parse_statement(self):
        t = self.peek()
        if t.kind != 'NAME':
            self.error('Unexpected %s' % (repr(t.value) if t.kind != 'EOF' else 'end of file'))
        u = t.value.upper()
        if u == 'DIM':
            return self.parse_dim(False)
        if u == 'GLOBAL':
            return self.parse_dim(True)
        if u == 'CLASS':
            return self.parse_class()
        if u in ('FUNCTION', 'SUB'):
            return self.parse_routine(u)
        if u == 'IF':
            return self.parse_if()
        if u == 'FOR':
            return self.parse_for()
        if u == 'WHILE':
            return self.parse_while()
        if u == 'DO':
            return self.parse_do()
        if u == 'SELECT':
            return self.parse_select()
        if u == 'EXIT':
            return self.parse_exit()
        if u == 'TRY':
            return self.parse_try()
        if u == 'THROW':
            tok = self.advance()
            return Node('Throw', tok.line, tok.col, value=self.parse_expr())
        if u == 'FINDREPLACE':
            tok = self.advance()
            initial = None
            if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                initial = self.parse_expr()
            return Node('FindReplace', tok.line, tok.col, initial=initial)
        if u == 'RETURN':
            tok = self.advance()
            value = None
            if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                value = self.parse_expr()
            return Node('Return', tok.line, tok.col, value=value)
        if u == 'PRINT':
            tok = self.advance()
            exprs = []
            if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                exprs.append(self.parse_expr())
                while self.accept(','):
                    exprs.append(self.parse_expr())
            return Node('Print', tok.line, tok.col, exprs=exprs)
        if u == 'COLOR':
            tok = self.advance()
            fg = bg = None
            if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                fg = self.parse_expr()
                if self.accept(','):
                    bg = self.parse_expr()
            return Node('Color', tok.line, tok.col, fg=fg, bg=bg)
        if u == 'IMPORT':
            tok = self.advance()
            parts = [self.expect(kind='NAME').value]
            while self.peek().kind == 'OP' and self.peek().value == '.':
                self.advance()
                parts.append(self.expect(kind='NAME').value)
            alias = None
            if self.peek().kind == 'NAME' and self.peek().value.upper() == 'AS':
                self.advance()
                alias = self.expect(kind='NAME').value
            return Node('Import', tok.line, tok.col,
                        module='.'.join(parts), alias=alias)
        if u == 'FROM':
            tok = self.advance()
            parts = [self.expect(kind='NAME').value]
            while self.peek().kind == 'OP' and self.peek().value == '.':
                self.advance()
                parts.append(self.expect(kind='NAME').value)
            kw = self.expect(kind='NAME')
            if kw.value.upper() != 'IMPORT':
                self.error("Expected IMPORT after module name in FROM")
            items = []
            while True:
                item = self.expect(kind='NAME').value
                alias = None
                if self.peek().kind == 'NAME' and \
                        self.peek().value.upper() == 'AS':
                    self.advance()
                    alias = self.expect(kind='NAME').value
                items.append((item, alias))
                if not self.accept(','):
                    break
            return Node('FromImport', tok.line, tok.col,
                        module='.'.join(parts), items=items)
        if u == 'CALL':
            self.advance()
            expr = self.parse_expr(allow_eq=False)
            return Node('ExprStmt', t.line, t.col, expr=expr)
        if u in WINDOW_KINDS:
            self.advance()
            name = self.expect(kind='NAME')
            gui = self.parse_gui(u)
            return Node('Window', t.line, t.col, name=name.value,
                        gui=gui, is_dialog=(u == 'DIALOG'))
        if u == 'END' or u == 'ELSE' or u == 'ELSEIF' or u == 'NEXT' or \
           u == 'WEND' or u == 'LOOP' or u == 'CASE' or u == 'FINALLY' or \
           u == 'CATCH':
            self.error("'%s' without a matching block" % u)
        expr = self.parse_expr(allow_eq=False)
        if self.accept('='):
            value = self.parse_expr()
            if expr.kind not in ('Var', 'Member', 'Index'):
                self.error('Invalid assignment target', t)
            return Node('Assign', t.line, t.col, target=expr, value=value)
        return Node('ExprStmt', t.line, t.col, expr=expr)

    def parse_type(self):
        t = self.expect(kind='NAME')
        u = t.value.upper()
        if u == 'CLASS':
            cls = self.expect(kind='NAME')
            return 'CLASS', cls.value
        return u, None

    def parse_dim(self, is_global):
        tok = self.advance()
        decls = []
        while True:
            name = self.expect(kind='NAME')
            typ = None
            cls = None
            if self.accept('AS'):
                typ, cls = self.parse_type()
            init = None
            if self.accept('='):
                init = self.parse_expr()
            decls.append(Node('Decl', name.line, name.col, name=name.value,
                              typ=typ, cls=cls, init=init))
            if not self.accept(','):
                break
        return Node('Dim', tok.line, tok.col, global_=is_global, decls=decls)

    def parse_params(self):
        params = []
        self.expect('(')
        if not self.at(')'):
            while True:
                pname = self.expect(kind='NAME')
                ptyp = None
                if self.accept('AS'):
                    ptyp, _ = self.parse_type()
                params.append((pname.value, ptyp))
                if not self.accept(','):
                    break
        self.expect(')')
        return params

    def parse_routine(self, kind, class_name=None):
        tok = self.advance()
        if self.at(kind='NAME') and not self.at('('):
            name = self.advance().value
        else:
            name = class_name or 'CONSTRUCTOR'
        params = self.parse_params() if self.at('(') else []
        ret = None
        if kind != 'CONSTRUCTOR' and self.accept('AS'):
            ret = self.expect(kind='NAME').value.upper()
        self.skip_seps()
        body = self.parse_block(('END',))
        self.expect('END')
        self.expect(kind)
        return Node('FuncDef', tok.line, tok.col, name=name,
                    params=params, ret=ret, body=body, is_sub=(kind == 'SUB'),
                    ctor=(kind == 'CONSTRUCTOR'))

    def parse_class(self):
        tok = self.advance()
        name = self.expect(kind='NAME').value
        fields = []
        field_types = {}
        methods = {}
        ctor = None
        self.skip_seps()
        while not self.at('END'):
            t = self.peek()
            if t.kind != 'NAME':
                self.error('Expected member declaration inside CLASS')
            u = t.value.upper()
            if u == 'DIM':
                d = self.parse_dim(False)
                for decl in d.decls:
                    fields.append(decl.name)
                    field_types[decl.name] = decl.typ
            elif u in ('FUNCTION', 'SUB', 'CONSTRUCTOR'):
                m = self.parse_routine(u, class_name=name)
                if m.ctor:
                    ctor = m
                else:
                    methods[m.name.upper()] = m
            else:
                self.error('Unexpected %r in CLASS body' % t.value)
            self.skip_seps()
        self.expect('END')
        self.expect('CLASS')
        return Node('ClassDef', tok.line, tok.col, name=name, fields=fields,
                    field_types=field_types, methods=methods, ctor=ctor)

    def parse_if(self):
        tok = self.advance()
        cond = self.parse_expr()
        self.expect('THEN')
        if self.peek().kind == 'NEWLINE':
            self.advance()
            branches = [(cond, self.parse_block(('ELSEIF', 'ELSE', 'END')))]
            else_body = None
            while self.at('ELSEIF'):
                self.advance()
                c2 = self.parse_expr()
                self.expect('THEN')
                self.skip_seps()
                branches.append((c2, self.parse_block(('ELSEIF', 'ELSE', 'END'))))
            if self.accept('ELSE'):
                self.skip_seps()
                else_body = self.parse_block(('END',))
            self.expect('END')
            self.expect('IF')
            return Node('If', tok.line, tok.col, branches=branches,
                        else_body=else_body)
        stmts = []
        if self.accept(':'):
            pass
        stmts.append(self.parse_statement())
        while self.accept(':'):
            stmts.append(self.parse_statement())
        else_stmts = None
        if self.at('ELSE'):
            self.advance()
            else_stmts = [self.parse_statement()]
            while self.accept(':'):
                else_stmts.append(self.parse_statement())
        return Node('If', tok.line, tok.col, branches=[(cond, stmts)],
                    else_body=else_stmts)

    def parse_for(self):
        tok = self.advance()
        if self.accept('EACH'):
            var = self.expect(kind='NAME').value
            self.expect('IN')
            it = self.parse_expr()
            self.skip_seps()
            body = self.parse_block(('NEXT', 'END'))
            self.expect('NEXT')
            if self.at(kind='NAME'):
                self.advance()
            return Node('ForEach', tok.line, tok.col, var=var, iter=it, body=body)
        var = self.expect(kind='NAME').value
        self.expect('=')
        start = self.parse_expr(allow_eq=False)
        self.expect('TO')
        end = self.parse_expr(allow_eq=False)
        step = None
        if self.accept('STEP'):
            step = self.parse_expr(allow_eq=False)
        self.skip_seps()
        body = self.parse_block(('NEXT', 'END'))
        self.expect('NEXT')
        if self.at(kind='NAME'):
            self.advance()
        return Node('For', tok.line, tok.col, var=var, start=start, end=end,
                    step=step, body=body)

    def parse_while(self):
        tok = self.advance()
        cond = self.parse_expr()
        self.skip_seps()
        body = self.parse_block(('WEND', 'END'))
        self.expect('WEND')
        return Node('While', tok.line, tok.col, cond=cond, body=body)

    def parse_do(self):
        tok = self.advance()
        pre_kind = pre_cond = None
        if self.accept('WHILE'):
            pre_kind = 'WHILE'
            pre_cond = self.parse_expr()
        elif self.accept('UNTIL'):
            pre_kind = 'UNTIL'
            pre_cond = self.parse_expr()
        self.skip_seps()
        body = self.parse_block(('LOOP', 'END'))
        post_kind = post_cond = None
        self.expect('LOOP')
        if self.accept('WHILE'):
            post_kind = 'WHILE'
            post_cond = self.parse_expr()
        elif self.accept('UNTIL'):
            post_kind = 'UNTIL'
            post_cond = self.parse_expr()
        return Node('Do', tok.line, tok.col, pre_kind=pre_kind, pre_cond=pre_cond,
                    body=body, post_kind=post_kind, post_cond=post_cond)

    def parse_select(self):
        tok = self.advance()
        self.expect('CASE')
        expr = self.parse_expr()
        self.skip_seps()
        cases = []
        else_body = None
        while not self.at('END'):
            if self.accept('CASE'):
                if self.accept('ELSE'):
                    self.skip_seps()
                    else_body = self.parse_block(('CASE', 'END'))
                    continue
                values = []
                first = self.parse_expr(allow_eq=False)
                if self.accept('TO'):
                    second = self.parse_expr(allow_eq=False)
                    values.append(('range', first, second))
                else:
                    values.append(('val', first))
                    while self.accept(','):
                        values.append(('val', self.parse_expr(allow_eq=False)))
                if self.peek().kind == 'COLON':
                    self.advance()
                self.skip_seps()
                body = self.parse_block(('CASE', 'END'))
                cases.append((values, body))
            else:
                self.error('Expected CASE inside SELECT CASE')
        self.expect('END')
        self.expect('SELECT')
        return Node('Select', tok.line, tok.col, expr=expr, cases=cases,
                    else_body=else_body)

    def parse_exit(self):
        tok = self.advance()
        kind_tok = self.expect(kind='NAME')
        kind = kind_tok.value.upper()
        if kind not in ('FOR', 'WHILE', 'DO', 'FUNCTION', 'SUB'):
            self.error('EXIT must be followed by FOR, WHILE, DO, FUNCTION or SUB',
                       kind_tok)
        return Node('Exit', tok.line, tok.col, exit_kind=kind)

    def parse_try(self):
        tok = self.advance()
        self.skip_seps()
        body = self.parse_block(('CATCH', 'FINALLY', 'END'))
        catch_name = None
        catch_body = None
        finally_body = None
        if self.accept('CATCH'):
            if self.at(kind='NAME') and not self.at('FINALLY') and not self.at('END'):
                catch_name = self.advance().value
            self.skip_seps()
            catch_body = self.parse_block(('FINALLY', 'CATCH', 'END'))
        if self.accept('FINALLY'):
            self.skip_seps()
            finally_body = self.parse_block(('END',))
        self.expect('END')
        self.expect('TRY')
        return Node('Try', tok.line, tok.col, body=body, catch_name=catch_name,
                    catch_body=catch_body, finally_body=finally_body)

    # ---- expressions -----------------------------------------------------
    def parse_expr(self, allow_eq=True):
        return self.parse_or(allow_eq)

    def parse_or(self, allow_eq):
        left = self.parse_and(allow_eq)
        while self.accept('OR'):
            right = self.parse_and(allow_eq)
            left = Node('Bin', left.line, left.col, op='OR', left=left, right=right)
        return left

    def parse_and(self, allow_eq):
        left = self.parse_not(allow_eq)
        while self.accept('AND'):
            right = self.parse_not(allow_eq)
            left = Node('Bin', left.line, left.col, op='AND', left=left, right=right)
        return left

    def parse_not(self, allow_eq):
        if self.accept('NOT'):
            e = self.parse_not(allow_eq)
            return Node('Unary', e.line, e.col, op='NOT', operand=e)
        return self.parse_cmp(allow_eq)

    def parse_cmp(self, allow_eq):
        left = self.parse_add(allow_eq)
        while True:
            t = self.peek()
            if t.kind == 'OP' and t.value in ('<>', '!=', '<', '>', '<=', '>='):
                op = self.advance().value
            elif t.kind == 'OP' and t.value == '==':
                op = self.advance().value
            elif t.kind == 'OP' and t.value == '=' and allow_eq:
                op = self.advance().value
            else:
                break
            right = self.parse_add(allow_eq)
            left = Node('Bin', left.line, left.col, op=op, left=left, right=right)
        return left

    def parse_add(self, allow_eq):
        left = self.parse_mul(allow_eq)
        while True:
            t = self.peek()
            if t.kind == 'OP' and t.value in ('+', '-'):
                op = self.advance().value
                right = self.parse_mul(allow_eq)
                left = Node('Bin', left.line, left.col, op=op, left=left, right=right)
            else:
                break
        return left

    def parse_mul(self, allow_eq):
        left = self.parse_unary(allow_eq)
        while True:
            if self.accept('MOD'):
                op = 'MOD'
            else:
                t = self.peek()
                if t.kind == 'OP' and t.value in ('*', '/', '%'):
                    op = self.advance().value
                else:
                    break
            right = self.parse_unary(allow_eq)
            left = Node('Bin', left.line, left.col, op=op, left=left, right=right)
        return left

    def parse_unary(self, allow_eq):
        t = self.peek()
        if t.kind == 'OP' and t.value == '-':
            self.advance()
            e = self.parse_unary(allow_eq)
            return Node('Unary', t.line, t.col, op='-', operand=e)
        if t.kind == 'OP' and t.value == '+':
            self.advance()
            return self.parse_unary(allow_eq)
        return self.parse_postfix(allow_eq)

    def parse_postfix(self, allow_eq):
        e = self.parse_primary(allow_eq)
        while True:
            t = self.peek()
            if t.kind == 'OP' and t.value == '(':
                self.advance()
                self.skip_nl()
                args = []
                if not self.at(')'):
                    args.append(self.parse_expr())
                    while self.accept(','):
                        self.skip_nl()
                        if self.at(')'):
                            break
                        args.append(self.parse_expr())
                    self.skip_nl()
                self.expect(')')
                e = Node('Call', e.line, e.col, func=e, args=args)
            elif t.kind == 'OP' and t.value == '[':
                self.advance()
                idx = self.parse_expr()
                self.expect(']')
                e = Node('Index', e.line, e.col, base=e, index=idx)
            elif t.kind == 'OP' and t.value == '.':
                self.advance()
                name = self.expect(kind='NAME')
                e = Node('Member', e.line, e.col, base=e, name=name.value)
            else:
                break
        return e

    def parse_primary(self, allow_eq):
        t = self.peek()
        if t.kind == 'NUMBER':
            self.advance()
            return Node('Num', t.line, t.col, value=t.value)
        if t.kind == 'STRING':
            self.advance()
            return self.parse_interpolated(t)
        if t.kind == 'NAME':
            u = t.value.upper()
            if u == 'TRUE':
                self.advance()
                return Node('Bool', t.line, t.col, value=True)
            if u == 'FALSE':
                self.advance()
                return Node('Bool', t.line, t.col, value=False)
            if u == 'NULL':
                self.advance()
                return Node('Null', t.line, t.col, value=None)
            if u == 'NEW':
                self.advance()
                cls = self.expect(kind='NAME').value
                args = []
                if self.at('('):
                    self.advance()
                    self.skip_nl()
                    if not self.at(')'):
                        args.append(self.parse_expr())
                        while self.accept(','):
                            self.skip_nl()
                            if self.at(')'):
                                break
                            args.append(self.parse_expr())
                        self.skip_nl()
                    self.expect(')')
                return Node('New', t.line, t.col, cls=cls, args=args)
            self.advance()
            return Node('Var', t.line, t.col, name=t.value)
        if t.kind == 'OP' and t.value == '(':
            self.advance()
            e = self.parse_expr()
            self.expect(')')
            return e
        if t.kind == 'OP' and t.value == '[':
            self.advance()
            self.skip_nl()
            items = []
            if not self.at(']'):
                items.append(self.parse_expr())
                while self.accept(','):
                    self.skip_nl()
                    if self.at(']'):
                        break
                    items.append(self.parse_expr())
                self.skip_nl()
            self.expect(']')
            return Node('ListLit', t.line, t.col, items=items)
        if t.kind == 'OP' and t.value == '{':
            self.advance()
            self.skip_nl()
            pairs = []
            if not self.at('}'):
                while True:
                    self.skip_nl()
                    key = self.parse_expr()
                    self.expect(kind='COLON')
                    self.skip_nl()
                    val = self.parse_expr()
                    pairs.append((key, val))
                    if not self.accept(','):
                        break
                    self.skip_nl()
                    if self.at('}'):
                        break
                self.skip_nl()
            self.expect('}')
            return Node('DictLit', t.line, t.col, pairs=pairs)
        self.error('Unexpected %s in expression' %
                   (repr(t.value) if t.kind != 'EOF' else 'end of file'))

    def parse_interpolated(self, tok):
        text = tok.value
        parts = []
        buf = []
        i = 0
        n = len(text)
        while i < n:
            c = text[i]
            if c == '{' and i + 1 < n and (text[i + 1].isalpha() or text[i + 1] == '_'):
                j = text.find('}', i + 1)
                if j != -1:
                    if buf:
                        parts.append(''.join(buf))
                        buf = []
                    inner = text[i + 1:j]
                    sub = Parser(tokenize(inner, self.filename), self.filename)
                    expr = sub.parse_expr()
                    parts.append(expr)
                    i = j + 1
                    continue
            if c == '{' and i + 1 < n and text[i + 1] == '{':
                buf.append('{')
                i += 2
                continue
            buf.append(c)
            i += 1
        if buf:
            parts.append(''.join(buf))
        if not parts:
            parts = ['']
        return Node('Str', tok.line, tok.col, parts=parts)

    # ---- GUI blocks --------------------------------------------------------
    def parse_gui(self, kind):
        tok = self.toks[self.i - 1]
        node = Node('GuiBlock', tok.line, tok.col, gkind=kind, args=[],
                    attrs={}, children=[])
        self.parse_gui_body(node, kind, kind in CONTAINER_KINDS or kind in WINDOW_KINDS)
        return node

    def parse_gui_body(self, node, kind, is_container):
        self.skip_seps()
        while True:
            t = self.peek()
            if t.kind == 'EOF':
                self.error('Missing END %s' % kind)
            if t.kind == 'NAME' and t.value.upper() == 'END':
                end_tok = self.advance()
                end_kind = self.expect(kind='NAME').value.upper()
                if end_kind != kind:
                    if is_container:
                        if end_kind in WIDGET_KINDS:
                            # stray END from a mis-nested widget block:
                            # ignore it and keep scanning for our END
                            self.skip_seps()
                            continue
                    else:
                        # a widget's body ends implicitly at an END for
                        # something else; rewind and let the parent read it
                        self.i -= 2
                        return
                    self.error('Expected END %s but found END %s' % (kind, end_kind))
                return
            if t.kind != 'NAME':
                self.error('Expected widget, attribute or END %s' % kind)
            u = t.value.upper()
            is_child = (u in CONTAINER_KINDS or u == 'DIALOG' or
                        (u in WIDGET_KINDS and is_container))
            if u in WIDGET_KINDS and not is_attr_for(kind, u) and \
                    not is_container and u != kind:
                # mis-nested widget (e.g. ALERT inside BADGE): parse and
                # ignore rather than fail the whole window
                self.advance()
                args = []
                if self.peek().kind not in ('NEWLINE', 'COLON'):
                    args.append(self.parse_gui_arg())
                    while self.accept(','):
                        args.append(self.parse_gui_arg())
                self.parse_widget_block(u, args, t)
                self.skip_seps()
                continue
            if is_child:
                self.advance()
                args = []
                if self.peek().kind not in ('NEWLINE', 'COLON'):
                    args.append(self.parse_gui_arg())
                    while self.accept(','):
                        args.append(self.parse_gui_arg())
                if u in CONTAINER_KINDS or u == 'DIALOG':
                    child = Node('GuiBlock', t.line, t.col, gkind=u, args=args,
                                 attrs={}, children=[])
                    self.parse_gui_body(child, u, True)
                else:
                    child = self.parse_widget_block(u, args, t)
                node.children.append(child)
            elif u not in ATTR_NAMES and u not in WIDGET_KINDS and \
                    u not in CONTAINER_KINDS and \
                    not is_attr_for(kind, u):
                self.error("Unknown widget or attribute '%s' inside %s"
                           % (u, kind))
            else:
                self.advance()
                value = None
                if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                    first = self.parse_icon_name() if u == 'ICON' \
                        else self.parse_gui_arg()
                    vals = [first]
                    while self.accept(','):
                        vals.append(self.parse_expr())
                    value = first if len(vals) == 1 else \
                        Node('ListLit', t.line, t.col, items=vals)
                node.attrs[u] = value
            self.skip_seps()

    def parse_gui_arg(self):
        """Bare orientation words in GUI args/attrs are strings, not vars."""
        t = self.peek()
        if t.kind == 'NAME' and t.value.upper() in ('VERTICAL', 'HORIZONTAL'):
            nxt = self.toks[min(self.i + 1, len(self.toks) - 1)]
            if not (nxt.kind == 'OP' and nxt.value == '('):
                self.advance()
                return Node('Str', t.line, t.col, parts=[t.value.upper()])
        return self.parse_expr()

    def parse_icon_name(self):
        """ICON values are bare names (ART_FILE_OPEN) or strings."""
        t = self.peek()
        if t.kind == 'NAME':
            self.advance()
            return Node('Str', t.line, t.col, parts=[t.value])
        return self.parse_gui_arg()

    def parse_widget_block(self, kind, args, tok):
        """A widget child. Single-line widgets (no attributes, no END) and
        multi-line widgets with attributes and END KIND are both accepted."""
        node = Node('GuiBlock', tok.line, tok.col, gkind=kind, args=args,
                    attrs={}, children=[])
        n = len(self.toks)
        # same-line attributes first: e.g.  TOOL "New" ICON ART_NEW
        while self.peek().kind == 'NAME' and \
                is_attr_for(kind, self.peek().value.upper()):
            at = self.advance()
            value = None
            if self.peek().kind not in ('NEWLINE', 'COLON', 'EOF'):
                value = self.parse_icon_name() \
                    if at.value.upper() == 'ICON' else self.parse_gui_arg()
            node.attrs[at.value.upper()] = value
        t = self.peek()
        if t.kind != 'NEWLINE':
            return node
        t2 = self.toks[min(self.i + 1, n - 1)]
        t3 = self.toks[min(self.i + 2, n - 1)]
        if t2.kind == 'NAME' and t2.value.upper() == 'END' and \
           t3.kind == 'NAME' and t3.value.upper() == kind:
            self.advance()
            self.advance()
            self.advance()
            return node
        if t2.kind == 'NAME' and is_attr_for(kind, t2.value.upper()):
            self.parse_gui_body(node, kind, False)
        return node
