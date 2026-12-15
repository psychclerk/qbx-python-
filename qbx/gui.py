"""DPI-aware wxPython renderer for QBX WINDOW/DIALOG blocks."""
import os
import sys
from .runtime import QBXError, QList, QDict, Env, to_display, truthy

try:
    import wx
except ImportError:
    wx = None

PIE_COLORS = ['#4472C4', '#ED7D31', '#A5A5A5', '#FFC000', '#5B9BD5',
              '#70AD47', '#264478', '#9E480E']


def _adv_event(evt_name):
    '''Resolve an event constant from wx core then wx.adv.'''
    evt = getattr(wx, evt_name, None)
    if evt is None:
        try:
            import wx.adv as _wxadv
            evt = getattr(_wxadv, evt_name, None)
        except ImportError:
            evt = None
    return evt


def _adv(cls_name):
    '''wx core first, then wx.adv (DatePickerCtrl/TimePickerCtrl live there).'''
    cls = getattr(wx, cls_name, None)
    if cls is None:
        try:
            import wx.adv as _wxadv
            cls = getattr(_wxadv, cls_name, None)
        except ImportError:
            cls = None
    return cls


def check_wx():
    if wx is None:
        raise QBXError('RuntimeError',
                       'wxPython is required for GUI programs. '
                       'Install it with: pip install wxPython')


def run(interp):
    check_wx()
    app = _QbxApp(interp)
    builder = getattr(app, 'builder', None)
    if builder is None or not builder.frames:
        return
    app.MainLoop()


if wx is not None:
    class _QbxApp(wx.App):
        def __init__(self, interp):
            self.interp = interp
            super().__init__(False)

        def OnInit(self):
            try:
                self.builder = _Builder(self.interp)
            except QBXError as e:
                e.filename = e.filename or self.interp.filename
                sys.stderr.write(e.format() + '\n')
                wx.MessageBox(e.format(), 'QBX Error', wx.OK | wx.ICON_ERROR)
                return False
            return bool(self.builder.frames)

        def OnExceptionInMainLoop(self):
            import traceback
            try:
                sys.stderr.write('QBX internal error:\n')
                traceback.print_exc()
            except Exception:
                pass
            return True


    class _GuiApi:
        def __init__(self, builder):
            self.b = builder

        def alert(self, msg=''):
            wx.MessageBox(str(msg), 'Alert', wx.OK | wx.ICON_WARNING)

        def notify(self, msg=''):
            wx.MessageBox(str(msg), 'Notification',
                          wx.OK | wx.ICON_INFORMATION)

        def close(self, name=None):
            if name is not None:
                fr = self.b.by_name.get(str(name).upper())
                if fr:
                    fr.Close(True)
                return None
            if self.b.main_frame:
                self.b.main_frame.Close(True)
            return None

        def quit(self):
            wx.GetApp().Exit()

        def yesno(self, msg=''):
            r = wx.MessageBox(str(msg), 'Confirm',
                              wx.YES_NO | wx.ICON_QUESTION)
            return r == wx.YES

        def confirm(self, msg=''):
            r = wx.MessageBox(str(msg), 'Confirm',
                              wx.OK_CANCEL | wx.ICON_QUESTION)
            return r == wx.OK

        def input(self, prompt='', default=''):
            dlg = wx.TextEntryDialog(None, str(prompt), 'Input',
                                     str(default or ''))
            r = dlg.ShowModal()
            val = dlg.GetValue()
            dlg.Destroy()
            return val if r == wx.ID_OK else None

        def fileopen(self, title='Open File', wildcard='', path=''):
            return self._filedlg(title, wildcard, path,
                                 wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)

        def filesave(self, title='Save File', wildcard='', path=''):
            return self._filedlg(title, wildcard, path,
                                 wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)

        def _filedlg(self, title, wildcard, path, style):
            path = str(path or '')
            dlg = wx.FileDialog(
                None, str(title),
                defaultDir=os.path.dirname(path) if path else '',
                defaultFile=os.path.basename(path) if path else '',
                wildcard=str(wildcard) if wildcard else
                'All files (*.*)|*.*', style=style)
            r = dlg.ShowModal()
            val = dlg.GetPath()
            dlg.Destroy()
            return val if r == wx.ID_OK else None

        def foldersel(self, title='Select Folder', path=''):
            dlg = wx.DirDialog(None, str(title), defaultPath=str(path or ''))
            r = dlg.ShowModal()
            val = dlg.GetPath()
            dlg.Destroy()
            return val if r == wx.ID_OK else None

        def addtab(self, wid, title=''):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is None:
                return -1
            pending = getattr(nb, '_qbx_pending', None)
            if pending:
                page, dtitle = pending.pop(0)
                nb.AddPage(page, str(title) if title else str(dtitle))
                nb.SetSelection(nb.GetPageCount() - 1)
                return nb.GetPageCount() - 1
            return self.new_editor_page(nb, str(title) if title
                                        else 'untitled')

        def _page_editor(self, nb, idx):
            page = nb.GetPage(int(idx))
            if page is None:
                return None
            for c in page.GetChildren():
                if hasattr(c, 'GetText') and hasattr(c, 'SetText'):
                    return c
            return None

        def tabtext(self, wid, idx):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is None:
                return ''
            try:
                ed = self._page_editor(nb, int(idx))
            except Exception:
                return ''
            if ed is not None:
                try:
                    return ed.GetText()
                except Exception:
                    return ''
            return ''

        def settabtext(self, wid, idx, text):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is None:
                return
            try:
                ed = self._page_editor(nb, int(idx))
                if ed is not None:
                    ed.SetText(str(text))
            except Exception:
                pass

        def settabtitle(self, wid, idx, title):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is not None:
                nb.SetPageText(int(idx), str(title))

        def selecttab(self, wid, idx):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is not None:
                nb.SetSelection(int(idx))

        def tabcount(self, wid):
            nb = self.b.widgets_by_id.get(str(wid).upper())
            if nb is not None:
                return nb.GetPageCount()
            return 0

        def new_editor_page(self, nb, title):
            import wx.stc as stc
            from .styled import configure_qbx_stc
            b = self.b
            page = wx.Panel(nb)
            ps = wx.BoxSizer(wx.VERTICAL)
            page.SetSizer(ps)
            name = '__BUF%d' % (nb.GetPageCount() + 1)
            ctrl = stc.StyledTextCtrl(page)
            configure_qbx_stc(ctrl, theme=None)
            builder = b

            def write(event, ctrl=ctrl, name=name, builder=builder):
                if builder._updating:
                    return
                builder.set_var(name, ctrl.GetText())
            ctrl.Bind(stc.EVT_STC_CHANGE, write)

            def refresh(ctrl=ctrl, name=name, builder=builder):
                v = str(builder.get_var(name, '') or '')
                if ctrl.GetText() != v:
                    ctrl.SetText(v)
            b.refreshers.append(refresh)

            ps.Add(ctrl, 1, wx.EXPAND | wx.ALL, b.dip(page, 4))
            nb.AddPage(page, str(title))
            nb.SetSelection(nb.GetPageCount() - 1)
            b.editors.append(ctrl)
            b.editor_names[id(ctrl)] = name
            return nb.GetPageCount() - 1

        def showdialog(self, name):
            return self.b.show_dialog(str(name))

        def showwindow(self, name):
            return self.b.show_window(str(name))

        def addchildwindow(self, wdef):
            fr = self.b.build_window(wdef, show=True)
            self.b.refresh_all()
            return fr

        def _focused_editor(self):
            w = None
            try:
                w = wx.Window.FindFocus()
            except Exception:
                w = None
            if w is not None and hasattr(w, 'GetText'):
                return w
            return self.b.editors[0] if self.b.editors else None

        def cut(self):
            w = self._focused_editor()
            if w is not None and hasattr(w, 'Cut'):
                w.Cut()
            return None

        def copy(self):
            w = self._focused_editor()
            if w is not None and hasattr(w, 'Copy'):
                w.Copy()
            return None

        def paste(self):
            w = self._focused_editor()
            if w is not None and hasattr(w, 'Paste'):
                w.Paste()
            return None

        def selectall(self):
            w = self._focused_editor()
            if w is not None and hasattr(w, 'SelectAll'):
                w.SelectAll()
            return None

        def find(self, text):
            w = self._focused_editor()
            if w is None or not str(text):
                return False
            s = w.GetText()
            sel = w.GetSelection()
            try:
                start = sel[1]
            except (TypeError, KeyError):
                start = 0
            if not isinstance(start, int):
                start = 0
            idx = s.find(str(text), start)
            if idx == -1:
                idx = s.find(str(text))
            if idx == -1:
                return False
            w.SetSelection(idx, idx + len(str(text)))
            return True

        def _sync_editor(self, w):
            name = self.b.editor_names.get(id(w))
            if name and hasattr(self.b, 'set_var'):
                self.b.set_var(name, w.GetText())

        def replace(self, find, repl):
            w = self._focused_editor()
            if w is None or not str(find):
                return 0
            s = w.GetText()
            n = s.count(str(find))
            if n:
                w.SetText(s.replace(str(find), str(repl)))
                self._sync_editor(w)
            return n

        def fontdialog(self, current=''):
            face, size = '', None
            if str(current):
                parts = str(current).split('|')
                face = parts[0]
                try:
                    size = int(parts[1])
                except (IndexError, ValueError):
                    size = None
            data = wx.FontData()
            if face:
                data.SetInitialFont(wx.Font(
                    size or 10, wx.FONTFAMILY_TELETYPE,
                    wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL, False, face))
            dlg = wx.FontDialog(None, data)
            r = dlg.ShowModal()
            if r == wx.ID_OK:
                f = dlg.GetFontData().GetChosenFont()
                val = '%s|%d' % (f.GetFaceName(), f.GetPointSize())
            else:
                val = None
            dlg.Destroy()
            return val

        def setfont(self, face, size):
            from .styled import apply_editor_font
            for ed in self.b.editors:
                try:
                    apply_editor_font(ed, face, size)
                except Exception:
                    pass
            return None

        def settheme(self, name):
            from .styled import apply_theme_all
            apply_theme_all(name)
            for b in list(ALL_BUILDERS):
                try:
                    b.retheme_widgets()
                except Exception:
                    pass
            return None

        def findreplace(self, initial=''):
            w = self._focused_editor()
            if w is None:
                return None
            start = str(initial or '')
            if not start and hasattr(w, 'GetStringSelection'):
                start = w.GetStringSelection() or ''
            parent = w
            for _ in range(10):
                p = parent.GetParent() if hasattr(parent, 'GetParent') \
                    else None
                if p is None:
                    break
                parent = p
            d = _FindReplaceDialog(parent, w, self.b, start)
            self.b.last_findreplace = d
            d.dlg.ShowModal()
            d.dlg.Destroy()
            return None

        def show(self, wid):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is not None:
                w.Show(True)
                self._relayout()
            return None

        def hide(self, wid):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is not None:
                w.Show(False)
                self._relayout()
            return None

        def visible(self, wid):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is None:
                return False
            try:
                return bool(w.IsShown() and not w.IsBeingDeleted())
            except Exception:
                return False

        def enable(self, wid, on=True):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is not None:
                w.Enable(bool(on))

        def disable(self, wid):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is not None:
                w.Disable()

        def value(self, wid):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is None:
                return None
            try:
                return w.GetValue()
            except Exception:
                return None

        def setvalue(self, wid, val):
            w = self.b.widgets_by_id.get(str(wid).upper())
            if w is None:
                return
            try:
                w.SetValue(val)
            except Exception:
                pass

        def _relayout(self):
            fr = self.b.main_frame
            if fr is not None:
                fr.Layout()
                self.b.refresh_all()



ALL_BUILDERS = []


def _theme_input_colours(spec):
    """Resolve a widget-level THEME attribute to (bg, fg) colours.
    TRUE -> active theme's console colors; a theme NAME -> that theme's
    colors; FALSE or '' -> None (widget stays native)."""
    from .styled import THEMES, CURRENT_THEME
    if spec is None or spec is False or spec == '':
        return None
    if isinstance(spec, str) and spec.upper() in THEMES:
        key = spec.upper()
    else:
        key = CURRENT_THEME[0]
    t = THEMES.get(key)
    if t is None:
        return None
    return (wx.Colour('#' + t['console_back']),
            wx.Colour('#' + t['console_fg']))


def _exit_if_no_visible_frames():
    """Leave the wx main loop when no top-level frame is shown — hidden
    windows (HIDDEN TRUE, lazy dialogs) must not keep the app alive.
    Tolerates windows already destroyed or being deleted."""
    app = wx.GetApp()
    if app is None:
        return
    try:
        tops = list(wx.GetTopLevelWindows())
    except Exception:
        return
    for w in tops:
        try:
            if w.IsShown() and not w.IsBeingDeleted():
                return
        except Exception:
            continue
    app.Exit()


class _Builder:
    def __init__(self, interp):
        self.interp = interp
        self._updating = False
        self.refreshers = []
        self.frames = []
        self.main_frame = None
        self.by_name = {}
        self.dialogs = {}
        self.built_dialogs = {}
        self.splitter_holders = []
        self.parent_listboxes = {}
        self.widgets_by_id = {}
        self.editors = []
        self.editor_names = {}
        self.themed = []
        self.last_findreplace = None
        self.api = _GuiApi(self)
        interp.gui_api = self.api
        ALL_BUILDERS.append(self)
        for wdef in interp.windows:
            if wdef.is_dialog:
                self.dialogs[wdef.name.upper()] = wdef
            else:
                hidden = truthy(self.attr(wdef.gui, 'HIDDEN', False))
                self.build_window(wdef, show=not hidden)
    # -- small helpers -------------------------------------------------
    def eval(self, expr):
        return self.interp.eval(expr, self.interp.env)

    def attr(self, node, name, default=None):
        e = node.attrs.get(name.upper())
        if e is None:
            return default
        return self.eval(e)

    def theme_widget(self, node, item):
        # Opt-in theming: THEME TRUE or THEME "name" colors the widget with
        # that theme's console colors. Code editors are skipped because they
        # use the full STC palette.
        ctrl = self._unbox_widget(item)
        if ctrl is None:
            return
        t = self.attr(node, 'THEME', None)
        if t is None or t is False or t == '':
            return
        if hasattr(ctrl, '_qbx_theme'):
            return
        colours = _theme_input_colours(t)
        if colours is None:
            return
        try:
            ctrl.SetBackgroundColour(colours[0])
            ctrl.SetForegroundColour(colours[1])
        except Exception:
            return
        ctrl._qbx_theme_attr = t
        self.themed.append(ctrl)

    @staticmethod
    def _unbox_widget(item):
        # wrap() may return a label sizer instead of the bare control;
        # prefer the input control over its LABEL StaticText.
        depth = 0
        while item is not None and not hasattr(item, 'SetBackgroundColour'):
            entry = getattr(item, 'items', None)
            if not entry or depth > 10:
                return None
            depth += 1
            kids = []
            for e in entry:
                child = e[0] if isinstance(e, (tuple, list)) else e
                if type(child).__name__ != 'StaticText':
                    kids.append(child)
            if not kids:
                first = entry[0]
                kids = [first[0] if isinstance(first, (tuple, list))
                        else first]
            item = kids[0]
        return item

    def retheme_widgets(self):
        for ctrl in list(self.themed):
            try:
                colours = _theme_input_colours(ctrl._qbx_theme_attr)
                if colours is None:
                    continue
                ctrl.SetBackgroundColour(colours[0])
                ctrl.SetForegroundColour(colours[1])
            except Exception:
                try:
                    self.themed.remove(ctrl)
                except Exception:
                    pass

    def bind_name(self, node):
        if node.args:
            a0 = node.args[0]
            if a0.kind == 'Var':
                return a0.name
            v = self.eval(a0)
            if isinstance(v, str):
                return v
        raise QBXError('SyntaxError', '%s requires a variable name.' % node.gkind,
                       node.line, node.col)

    def get_var(self, name, default=None):
        try:
            return self.interp.get_var(name, self.interp.env, _DUMMY)
        except QBXError:
            return default

    def set_var(self, name, value):
        if self._updating:
            return
        try:
            self.interp.set_var(name, value, self.interp.env, _DUMMY)
        except QBXError:
            pass

    def set_module_var(self, name, value):
        entry = self.interp.env.vars.get(name.upper())
        if entry is not None and not isinstance(entry[2], Env):
            entry[0] = value
            return
        try:
            self.interp.set_var(name, value, self.interp.env, _DUMMY)
        except QBXError:
            pass

    def disp(self, v):
        return to_display(v)

    def eval_display(self, expr, default=''):
        """Evaluate label-ish expressions; undefined vars render as ''."""
        try:
            return self.disp(self.eval(expr))
        except QBXError:
            return default

    def dip(self, win, v):
        try:
            return win.FromDIP(int(v))
        except Exception:
            return int(v)

    # -- events --------------------------------------------------------------
    def handler(self, node, attrname):
        expr = node.attrs.get(attrname)
        if expr is None:
            return None
        if expr.kind == 'Call' and expr.func.kind == 'Var':
            sub = expr.func.name
        elif expr.kind == 'Var':
            sub = expr.name
        else:
            raise QBXError('SyntaxError', '%s expects SUBNAME().' % attrname,
                           expr.line, expr.col)
        builder = self

        def cb(event):
            if builder._updating:
                return
            try:
                builder.interp.call_by_name(sub, [], expr)
            except SystemExit:
                wx.GetApp().Exit()
                return
            except QBXError as e:
                e.filename = e.filename or builder.interp.filename
                builder.interp.out.write(e.format() + '\n')
                try:
                    sys.stderr.write(e.format() + '\n')
                except Exception:
                    pass
                wx.MessageBox(e.format(), 'QBX Error', wx.OK | wx.ICON_ERROR)
            except Exception as e:
                msg = 'ERROR [RuntimeError]: %s' % e
                builder.interp.out.write(msg + '\n')
                try:
                    sys.stderr.write(msg + '\n')
                except Exception:
                    pass
                wx.MessageBox(msg, 'QBX Error', wx.OK | wx.ICON_ERROR)
            builder.refresh_all()
            if event is not None:
                try:
                    event.Skip()
                except Exception:
                    pass
        return cb

    def refresh_all(self):
        self._updating = True
        try:
            for fn in list(self.refreshers):
                try:
                    fn()
                except Exception:
                    pass
        finally:
            self._updating = False

    # -- windows ---------------------------------------------------------------
    def show_dialog(self, name):
        wdef = self.dialogs.get(str(name).upper())
        if not wdef:
            raise QBXError('NameError', "Undefined dialog '%s'." % name)
        key = wdef.name.upper()
        if key not in self.built_dialogs:
            self.built_dialogs[key] = self.build_window(wdef, show=False)
        fr = self.built_dialogs[key]
        fr.Show(True)
        fr.Raise()
        return fr

    def show_window(self, name):
        fr = self.by_name.get(str(name).upper())
        if not fr:
            raise QBXError('NameError', "Undefined window '%s'." % name)
        fr.Show(True)
        fr.Raise()
        return fr

    def build_window(self, wdef, show=True):
        node = wdef.gui
        title = str(self.attr(node, 'TITLE', '') or '')
        frame = wx.Frame(None, title=title)
        size = self.attr(node, 'SIZE')
        if isinstance(size, QList) and len(size.items) >= 2:
            w, h = int(size.items[0]), int(size.items[1])
        else:
            w, h = (640, 480) if wdef.is_dialog else (800, 600)
        frame.SetClientSize(frame.FromDIP(wx.Size(w, h)))
        panel = wx.Panel(frame)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        frame.SetSizer(outer)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)
        for child in node.children:
            if child.gkind == 'MENUBAR':
                frame.SetMenuBar(self.build_menubar(frame, child))
            elif child.gkind == 'TOOLBAR':
                frame.SetToolBar(self.build_toolbar(frame, child))
        for child in node.children:
            if child.gkind not in ('MENUBAR', 'TOOLBAR'):
                self.add_child(panel, sizer, child, grow=True)
        close_h = self.handler(node, 'ONCLOSE')

        def on_close(event, h=close_h):
            if h is not None:
                h(event)
            event.Skip()
            wx.CallAfter(_exit_if_no_visible_frames)

        def on_destroyed(event):
            wx.CallAfter(_exit_if_no_visible_frames)
            event.Skip()

        frame.Bind(wx.EVT_CLOSE, on_close)
        destroy_evt = getattr(wx, 'EVT_DESTROY', None)
        if destroy_evt is not None:
            frame.Bind(destroy_evt, on_destroyed)
        frame.Bind(wx.EVT_SIZE, lambda event: (self.apply_sashes(),
                                               event.Skip()))
        st_e = node.attrs.get('STATUSBAR')
        status_var = None
        if st_e is not None and st_e.kind == 'Var':
            status_var = st_e.name
        if status_var:
            sb = frame.CreateStatusBar()
            builder = self

            def refresh(sb=sb, name=str(status_var), builder=builder):
                sb.SetStatusText(builder.disp(builder.get_var(name, '')))
            self.refreshers.append(refresh)
            refresh()
        sizer.SetSizeHints(frame)
        frame.SetClientSize(frame.FromDIP(wx.Size(w, h)))
        if show:
            frame.Show()
            frame.SendSizeEvent()
            builder = self

            def final_layout(frame=frame, panel=panel, builder=builder):
                builder.refresh_all()
                builder.apply_sashes()
                panel.GetSizer().Layout()
                frame.Layout()
                frame.SendSizeEvent()

            wx.CallAfter(final_layout)
        self.frames.append(frame)
        if self.main_frame is None and not wdef.is_dialog:
            self.main_frame = frame
        self.by_name[wdef.name.upper()] = frame
        return frame

    def apply_sashes(self):
        """Keep each splitter's sash at its proportional position once the
        window has real sizes; the fraction updates when the user drags."""
        for holder in self.splitter_holders:
            sp = holder['sp']
            size = sp.GetClientSize()
            extent = size.y if holder['horiz'] else size.x
            if extent <= 1:
                continue
            if holder['frac'] is None and holder['pos']:
                holder['frac'] = holder['pos'] / float(extent)
            if holder['frac'] is not None:
                mn = self.dip(sp, 60)
                pos = int(holder['frac'] * extent)
                sp.SetSashPosition(max(mn, min(pos, extent - mn)))

    def build_menubar(self, frame, node):
        mb = wx.MenuBar()
        for menu in node.children:
            if menu.gkind != 'MENU':
                continue
            m = wx.Menu()
            title = self.eval_display(menu.args[0], 'Menu') if menu.args \
                else 'Menu'
            for item in menu.children:
                if item.gkind == 'MENUITEM':
                    label = self.eval_display(item.args[0], '-') if item.args \
                        else '-'
                    if label == '-':
                        m.AppendSeparator()
                        continue
                    mi = m.Append(-1, label)
                    h = self.handler(item, 'ONCLICK')
                    if h:
                        frame.Bind(wx.EVT_MENU, h, mi)
            mb.Append(m, title)
        return mb

    # -- containers ---------------------------------------------------------------
    STRETCHY_KINDS = frozenset((
        'TEXTAREA', 'LISTBOX', 'LISTVIEW', 'TABLEVIEW', 'TREEVIEW',
        'CODEEDITOR', 'CHART', 'MARKDOWN', 'WEBVIEW', 'HTMLVIEW'))

    def _can_grow(self, node):
        """True when this subtree contains a widget that can stretch to
        absorb extra vertical space (directly or inside sub-containers)."""
        if getattr(node, 'gkind', None) in self.STRETCHY_KINDS:
            return True
        for c in getattr(node, 'children', []) or []:
            if self._can_grow(c):
                return True
        return False

    def flex(self, node, default=0):
        f = self.attr(node, 'FLEX')
        if f is None:
            return default
        try:
            return max(0, int(f))
        except (TypeError, ValueError):
            return default

    def register_id(self, node, obj):
        wid = self.attr(node, 'ID')
        if wid is not None and obj is not None and hasattr(obj, 'Show'):
            self.widgets_by_id[str(wid).upper()] = obj
        return obj

    def add_child(self, parent, sizer, node, grow=False):
        k = node.gkind
        border = self.dip(parent, 4)
        grow = grow or truthy(self.attr(node, 'EXPAND', False))
        if k in ('LAYOUT', 'ROW', 'COLUMN', 'STACK'):
            orient = wx.VERTICAL
            arg0 = self.eval_display(node.args[0]).upper() if node.args \
                else ''
            if k == 'ROW':
                orient = wx.HORIZONTAL
            elif k == 'COLUMN' or k == 'STACK':
                orient = wx.VERTICAL
            if arg0 == 'VERTICAL':
                orient = wx.VERTICAL
            elif arg0 == 'HORIZONTAL':
                orient = wx.HORIZONTAL
            sub = wx.BoxSizer(orient)
            for child in node.children:
                self.add_child(parent, sub, child, grow=True)
            self.register_id(node, None)
            sizer.Add(sub, self.flex(
                node, 1 if (grow and self._can_grow(node)) else 0),
                wx.EXPAND | wx.ALL, border)
        elif k == 'PANEL':
            panel = wx.Panel(parent)
            ps = wx.BoxSizer(wx.VERTICAL)
            panel.SetSizer(ps)
            ptitle = self.attr(node, 'TITLE')
            if ptitle:
                h = wx.StaticText(panel, label=str(ptitle))
                f = h.GetFont()
                h.SetFont(f.Bold())
                ps.Add(h, 0, wx.ALL, self.dip(panel, 4))
            for child in node.children:
                self.add_child(panel, ps, child, grow=True)
            self.register_id(node, panel)
            sizer.Add(panel, self.flex(
                node, 1 if (grow and self._can_grow(node)) else 0),
                wx.EXPAND | wx.ALL, border)
        elif k == 'SCROLL':
            sw = wx.ScrolledWindow(parent)
            orient = wx.VERTICAL
            arg0 = self.eval_display(node.args[0]).upper() if node.args \
                else ''
            if arg0 == 'HORIZONTAL':
                orient = wx.HORIZONTAL
            elif arg0 == 'VERTICAL':
                orient = wx.VERTICAL
            ss = wx.BoxSizer(orient)
            for child in node.children:
                self.add_child(sw, ss, child, grow=True)
            sw.SetSizer(ss)
            rate = self.attr(node, 'SCROLLRATE')
            try:
                rate = int(rate) if rate is not None else 10
            except (TypeError, ValueError):
                rate = 10
            sw.SetScrollRate(self.dip(sw, rate), self.dip(sw, rate))
            sw.Layout()
            self.register_id(node, sw)
            sizer.Add(sw, self.flex(node, 1 if grow else 0),
                      wx.EXPAND | wx.ALL, border)
        elif k == 'GROUP':
            label = self.eval_display(node.args[0]) if node.args \
                else str(self.attr(node, 'TITLE', '') or '')
            box = wx.StaticBoxSizer(wx.VERTICAL, parent, label=label)
            sb = box.GetStaticBox()
            for child in node.children:
                self.add_child(sb, box, child, grow=True)
            sizer.Add(box, self.flex(
                node, 1 if self._can_grow(node) else 0),
                wx.EXPAND | wx.ALL, border)
        elif k == 'GRID':
            cols = int(self.attr(node, 'COLS', 2) or 2)
            gs = wx.GridSizer(cols, self.dip(parent, 4), self.dip(parent, 4))
            for child in node.children:
                self.add_child(parent, gs, child, grow=True)
            sizer.Add(gs, 1 if grow else 0, wx.EXPAND | wx.ALL, border)
        elif k == 'TABCONTROL':
            nb = wx.Notebook(parent)
            pending = []
            start = self.attr(node, 'STARTOPEN')
            try:
                start = int(start) if start is not None else None
            except (TypeError, ValueError):
                start = None
            added = 0
            for tab in node.children:
                if tab.gkind != 'TAB':
                    continue
                title = self.eval_display(tab.args[0], 'Tab') if tab.args \
                    else str(self.attr(tab, 'TITLE', 'Tab') or 'Tab')
                page = wx.Panel(nb)
                ps = wx.BoxSizer(wx.VERTICAL)
                page.SetSizer(ps)
                for child in tab.children:
                    self.add_child(page, ps, child, grow=True)
                if start is None or added < start:
                    nb.AddPage(page, title)
                else:
                    pending.append((page, title))
                added += 1
            nb._qbx_pending = pending
            self.register_id(node, nb)
            onchange = self.handler(node, 'ONCHANGE')
            if onchange is not None:
                try:
                    bname = self.bind_name(node)
                except QBXError:
                    bname = None
                def on_page_changed(event, nb=nb, bname=bname,
                                    onchange=onchange):
                    if bname:
                        self.set_module_var(bname, nb.GetSelection())
                    onchange(event)
                nb.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, on_page_changed)
            sizer.Add(nb, 1 if grow else 0, wx.EXPAND | wx.ALL, border)
        elif k == 'SPLITTER':
            sp = wx.SplitterWindow(parent, style=wx.SP_LIVE_UPDATE)
            kids = list(node.children)
            p1 = wx.Panel(sp)
            s1 = wx.BoxSizer(wx.VERTICAL)
            p1.SetSizer(s1)
            if kids:
                self.add_child(p1, s1, kids[0], grow=True)
            if len(kids) > 1:
                p2 = wx.Panel(sp)
                s2 = wx.BoxSizer(wx.VERTICAL)
                p2.SetSizer(s2)
                self.add_child(p2, s2, kids[1], grow=True)
                sp.SetMinimumPaneSize(self.dip(sp, 60))
                horiz = self.eval_display(node.args[0]).upper() == \
                    'HORIZONTAL' if node.args else False
                if horiz:
                    sp.SplitHorizontally(p1, p2)
                else:
                    sp.SplitVertically(p1, p2)
                holder = {'sp': sp, 'horiz': horiz, 'frac': None, 'pos': 0}
                sash = self.attr(node, 'SASHPOS')
                if sash:
                    holder['pos'] = self.dip(sp, int(sash))
                    sp.SetSashPosition(holder['pos'])
                self.splitter_holders.append(holder)

                def on_sash_moved(event, sp=sp, holder=holder):
                    size = sp.GetClientSize()
                    extent = size.y if holder['horiz'] else size.x
                    if extent > 1:
                        holder['frac'] = event.GetSashPosition() / float(extent)
                    event.Skip()
                sp.Bind(wx.EVT_SPLITTER_SASH_POS_CHANGED, on_sash_moved)
            else:
                sp.Initialize(p1)
            sizer.Add(sp, self.flex(
                node, 1 if (grow and self._can_grow(node)) else 0),
                wx.EXPAND | wx.ALL, border)
        elif k == 'DIALOG':
            dpanel = wx.Panel(parent, style=wx.SUNKEN_BORDER)
            ds = wx.BoxSizer(wx.VERTICAL)
            dpanel.SetSizer(ds)
            dtitle = self.attr(node, 'TITLE')
            if dtitle:
                h = wx.StaticText(dpanel, label=str(dtitle))
                f = h.GetFont()
                h.SetFont(f.Bold())
                ds.Add(h, 0, wx.ALL, self.dip(dpanel, 4))
            for child in node.children:
                self.add_child(dpanel, ds, child, grow=True)
            self.register_id(node, dpanel)
            sizer.Add(dpanel, self.flex(
                node, 1 if self._can_grow(node) else 0),
                wx.EXPAND | wx.ALL, border)
        elif k == 'TOOLBAR':
            tpanel = wx.Panel(parent)
            ts = wx.BoxSizer(wx.HORIZONTAL)
            tpanel.SetSizer(ts)
            for tchild in node.children:
                if tchild.gkind != 'MENUITEM':
                    continue
                tlabel = self.eval_display(tchild.args[0], '') \
                    if tchild.args else ''
                tb_btn = wx.Button(tpanel, label=str(tlabel))
                th = self.handler(tchild, 'ONCLICK')
                if th:
                    tb_btn.Bind(wx.EVT_BUTTON, th)
                ts.Add(tb_btn, 0, wx.ALL, self.dip(tpanel, 2))
            sizer.Add(tpanel, self.flex(node, 0), wx.EXPAND | wx.ALL, border)
        elif k == 'MENUBAR':
            pass
        else:
            built = self.build_widget(parent, node)
            if built is None:
                return
            ctrl, prop, expand = built
            self.theme_widget(node, ctrl)
            en = self.attr(node, 'ENABLED')
            if en is not None and not truthy(en):
                ctrl.Enable(False)
            hd = self.attr(node, 'HIDDEN')
            if hd is not None and truthy(hd):
                ctrl.Hide()
            ex = self.attr(node, 'EXPAND')
            if ex is not None and truthy(ex):
                expand = True
            prop = self.flex(node, prop)
            flag = (wx.EXPAND | wx.ALL) if expand else wx.ALL
            self.register_id(node, ctrl)
            sizer.Add(ctrl, prop, flag, border)

    @staticmethod
    def _is_dynamic(arg0):
        if arg0.kind == 'Var':
            return True
        if arg0.kind == 'Str':
            return any(not isinstance(p, str) for p in arg0.parts)
        return False

    def build_toolbar(self, frame, node):
        tb = frame.CreateToolBar(wx.TB_HORIZONTAL | wx.TB_TEXT | wx.TB_FLAT)
        bmpsize = int(self.attr(node, 'SIZE', 24) or 24)
        for tool in node.children:
            if tool.gkind != 'TOOL':
                continue
            label = self.eval_display(tool.args[0]) if tool.args else ''
            bmp = self.resolve_bitmap(frame, self.attr(tool, 'ICON', ''), bmpsize)
            tid = wx.NewIdRef()
            tb.AddTool(tid, label, bmp, wx.NullBitmap, wx.ITEM_NORMAL, label, label)
            h = self.handler(tool, 'ONCLICK')
            if h:
                frame.Bind(wx.EVT_TOOL, h, id=tid)
        tb.Realize()
        return tb

    def resolve_bitmap(self, win, spec, size=24):
        spec = str(spec or '')
        want = win.FromDIP(wx.Size(size, size))
        if spec.upper().startswith('ART_'):
            aid = getattr(wx, spec.upper(), wx.ART_INFORMATION)
            return wx.ArtProvider.GetBitmap(aid, wx.ART_TOOLBAR, want)
        if spec and os.path.exists(spec):
            img = wx.Image(spec, wx.BITMAP_TYPE_ANY)
            if img.IsOk():
                return wx.Bitmap(img).ConvertToImage().Scale(
                    want.x, want.y, wx.IMAGE_QUALITY_HIGH).ConvertToBitmap()
        return wx.ArtProvider.GetBitmap(wx.ART_NORMAL_FILE, wx.ART_TOOLBAR, want)

    # -- widgets -------------------------------------------------------------------
    def wrap(self, parent, node, ctrl, prop, expand):
        lbl = self.attr(node, 'LABEL')
        if lbl is None:
            return ctrl, prop, expand
        box = wx.BoxSizer(wx.VERTICAL)
        box.Add(wx.StaticText(parent, label=str(lbl)), 0)
        box.Add(ctrl, 1 if expand else 0, wx.EXPAND)
        return box, prop, expand

    def build_widget(self, parent, node):
        k = node.gkind
        if k == 'HEADING':
            st = wx.StaticText(parent, label=self.eval_display(node.args[0])
                               if node.args else '')
            f = st.GetFont()
            f = f.Bold()
            f.SetPointSize(max(10, int(f.GetPointSize() * 1.4)))
            st.SetFont(f)
            if node.args and self._is_dynamic(node.args[0]):
                def refresh(st=st, arg0=node.args[0], builder=self):
                    v = builder.disp(builder.eval(arg0))
                    if st.GetLabel() != v:
                        st.SetLabel(v)
                self.refreshers.append(refresh)
            return st, 0, False
        if k == 'LABEL':
            txt = self.eval_display(node.args[0]) if node.args else ''
            st = wx.StaticText(parent, label=txt)
            if node.args and self._is_dynamic(node.args[0]):
                def refresh(st=st, arg0=node.args[0], builder=self):
                    v = builder.disp(builder.eval(arg0))
                    if st.GetLabel() != v:
                        st.SetLabel(v)
                self.refreshers.append(refresh)
            return st, 0, False
        if k == 'BADGE':
            txt = self.eval_display(node.args[0]) if node.args else ''
            st = wx.StaticText(parent, label=txt)
            st.SetBackgroundColour(wx.Colour('#FFC000'))
            st.SetForegroundColour(wx.BLACK)
            if node.args and self._is_dynamic(node.args[0]):
                def refresh(st=st, arg0=node.args[0], builder=self):
                    v = builder.disp(builder.eval(arg0))
                    if st.GetLabel() != v:
                        st.SetLabel(v)
                self.refreshers.append(refresh)
            return st, 0, False
        if k == 'BUTTON':
            label = self.eval_display(node.args[0], 'OK') if node.args \
                else 'OK'
            b = wx.Button(parent, label=label)
            tt = self.attr(node, 'TOOLTIP')
            if tt is not None:
                b.SetToolTip(str(tt))
            h = self.handler(node, 'ONCLICK')
            if h:
                b.Bind(wx.EVT_BUTTON, h)
            return b, 0, False
        if k in ('TEXTBOX', 'PASSWORD', 'TEXTAREA'):
            return self.build_textlike(parent, node, k)
        if k in ('NUMBERBOX', 'SPINBOX'):
            name = self.bind_name(node)
            mn = int(self.attr(node, 'MIN', 0) or 0)
            mx = int(self.attr(node, 'MAX', 100) or 100)
            if mx <= mn:
                mx = mn + 100
            try:
                cur = int(self.get_var(name, mn))
            except (TypeError, ValueError):
                cur = mn
            cur = max(mn, min(cur, mx))
            ctrl = wx.SpinCtrl(parent, min=mn, max=mx, initial=cur)
            onchange = self.handler(node, 'ONCHANGE')

            def write(event, ctrl=ctrl, name=name, onchange=onchange):
                self.set_var(name, int(ctrl.GetValue()))
                if onchange:
                    onchange(event)
            ctrl.Bind(wx.EVT_SPINCTRL, write)
            ctrl.Bind(wx.EVT_TEXT, write)

            def refresh(ctrl=ctrl, name=name, builder=self):
                try:
                    v = int(builder.get_var(name, 0) or 0)
                except (TypeError, ValueError):
                    return
                if ctrl.GetValue() != v:
                    ctrl.SetValue(v)
            self.refreshers.append(refresh)
            return self.wrap(parent, node, ctrl, 0, False)
        if k == 'CHECKBOX':
            name = self.bind_name(node)
            lbl = self.attr(node, 'LABEL', name)
            cb = wx.CheckBox(parent, label=str(lbl or name))
            cb.SetValue(bool(self.get_var(name, False)))
            onchange = self.handler(node, 'ONCHANGE')

            def write(event, cb=cb, name=name, onchange=onchange):
                self.set_var(name, cb.GetValue())
                if onchange:
                    onchange(event)
            cb.Bind(wx.EVT_CHECKBOX, write)

            def refresh(cb=cb, name=name, builder=self):
                v = bool(builder.get_var(name, False))
                if cb.GetValue() != v:
                    cb.SetValue(v)
            self.refreshers.append(refresh)
            return cb, 0, False
        if k == 'SLIDER':
            name = self.bind_name(node)
            mn = int(self.attr(node, 'MIN', 0) or 0)
            mx = int(self.attr(node, 'MAX', 100) or 100)
            if mx <= mn:
                mx = mn + 100
            try:
                cur = int(self.get_var(name, mn))
            except (TypeError, ValueError):
                cur = mn
            sl = wx.Slider(parent, value=max(mn, min(cur, mx)), minValue=mn,
                           maxValue=mx, style=wx.SL_HORIZONTAL | wx.SL_LABELS)
            onchange = self.handler(node, 'ONCHANGE')

            def write(event, sl=sl, name=name, onchange=onchange):
                self.set_var(name, int(sl.GetValue()))
                if onchange:
                    onchange(event)
            sl.Bind(wx.EVT_SLIDER, write)

            def refresh(sl=sl, name=name, mn=mn, mx=mx, builder=self):
                try:
                    v = int(builder.get_var(name, mn) or 0)
                except (TypeError, ValueError):
                    return
                v = max(mn, min(v, mx))
                if sl.GetValue() != v:
                    sl.SetValue(v)
            self.refreshers.append(refresh)
            return self.wrap(parent, node, sl, 0, False)
        if k == 'DROPDOWN':
            name = self.bind_name(node)
            items_e = node.attrs.get('ITEMS') or node.attrs.get('CHOICES')
            items = []
            if items_e is not None:
                v = self.eval(items_e)
                if isinstance(v, QList):
                    items = [self.disp(x) for x in v.items]
            ctrl = wx.Choice(parent, choices=[str(x) for x in items])
            cur = self.disp(self.get_var(name, ''))
            if cur in [str(x) for x in items]:
                ctrl.SetStringSelection(cur)
            elif items:
                ctrl.SetSelection(0)
            onchange = self.handler(node, 'ONCHANGE')

            def write(event, ctrl=ctrl, name=name, onchange=onchange):
                sel = ctrl.GetStringSelection()
                if sel:
                    self.set_var(name, sel)
                if onchange:
                    onchange(event)
            ctrl.Bind(wx.EVT_CHOICE, write)

            def refresh(ctrl=ctrl, name=name, builder=self):
                sel = builder.disp(builder.get_var(name, ''))
                if sel and ctrl.GetStringSelection() != sel and sel in ctrl.GetItems():
                    ctrl.SetStringSelection(sel)
            self.refreshers.append(refresh)
            return self.wrap(parent, node, ctrl, 0, False)
        if k == 'LISTBOX':
            name = self.bind_name(node)
            items_e = node.attrs.get('ITEMS') or node.attrs.get('CHOICES')
            items = []
            if items_e is not None:
                v = self.eval(items_e)
                if isinstance(v, QList):
                    items = [self.disp(x) for x in v.items]
            ctrl = wx.ListBox(parent, choices=[str(x) for x in items])
            onchange = self.handler(node, 'ONCHANGE')
            dynamic = items_e is not None and items_e.kind == 'Var'
            seen = {'sig': None}

            def write(event, ctrl=ctrl, name=name, onchange=onchange):
                sel = ctrl.GetStringSelection()
                if sel:
                    self.set_var(name, sel)
                if onchange:
                    onchange(event)
            ctrl.Bind(wx.EVT_LISTBOX, write)
            self.parent_listboxes.setdefault(id(parent), []).append(ctrl)

            def refresh(ctrl=ctrl, name=name, items_e=items_e,
                        dynamic=dynamic, seen=seen, builder=self):
                if dynamic:
                    v = builder.get_var(items_e.name, None)
                    cur = [builder.disp(x) for x in v.items] \
                        if isinstance(v, QList) else []
                    sig = '|'.join(cur)
                    if sig != seen['sig']:
                        seen['sig'] = sig
                        sel = ctrl.GetStringSelection()
                        ctrl.Set(cur)
                        if sel in cur:
                            ctrl.SetStringSelection(sel)
                sel = builder.disp(builder.get_var(name, ''))
                if sel and ctrl.GetStringSelection() != sel and \
                        sel in ctrl.GetItems():
                    ctrl.SetStringSelection(sel)
            self.refreshers.append(refresh)
            ctrl.SetMinSize(ctrl.FromDIP(wx.Size(180, 100)))
            return self.wrap(parent, node, ctrl, 1, True)
        if k == 'DATEBOX':
            name = self.bind_name(node)
            dp = _adv('DatePickerCtrl')
            if dp is None:
                raise QBXError('RuntimeError',
                               'DatePickerCtrl is not available in this wx build.',
                               node.line, node.col)
            ctrl = dp(parent)
            cur = str(self.get_var(name, '') or '')

            def set_value(ctrl=ctrl, cur=cur):
                try:
                    parts = [int(x) for x in cur.split('-')]
                    if len(parts) == 3:
                        d = wx.DateTime()
                        d.Set(parts[2], parts[1] - 1, parts[0])
                        ctrl.SetValue(d)
                except Exception:
                    pass
            set_value()
            onchange = self.handler(node, 'ONCHANGE')

            def write(event, ctrl=ctrl, name=name, onchange=onchange):
                self.set_var(name, ctrl.GetValue().Format('%Y-%m-%d'))
                if onchange:
                    onchange(event)
            date_evt = _adv_event('EVT_DATE_CHANGED')
            if date_evt is not None:
                ctrl.Bind(date_evt, write)

            def refresh(ctrl=ctrl, name=name, builder=self):
                cur = str(builder.get_var(name, '') or '')
                try:
                    if ctrl.GetValue().Format('%Y-%m-%d') != cur:
                        parts = [int(x) for x in cur.split('-')]
                        if len(parts) == 3:
                            d = wx.DateTime()
                            d.Set(parts[2], parts[1] - 1, parts[0])
                            ctrl.SetValue(d)
                except Exception:
                    pass
            self.refreshers.append(refresh)
            return self.wrap(parent, node, ctrl, 0, False)
        if k == 'TIMEBOX':
            name = self.bind_name(node)
            cur = str(self.get_var(name, '') or '')
            tp = _adv('TimePickerCtrl')
            if tp is not None:
                ctrl = tp(parent)
                try:
                    hh, mm = (cur.split(':') + ['0', '0'])[:2]
                    t = wx.DateTime()
                    t.Set(int(mm), int(hh))
                    ctrl.SetValue(t)
                except Exception:
                    pass
                onchange = self.handler(node, 'ONCHANGE')

                def write(event, ctrl=ctrl, name=name, onchange=onchange):
                    self.set_var(name, ctrl.GetValue().Format('%H:%M'))
                    if onchange:
                        onchange(event)
                time_evt = _adv_event('EVT_TIME_CHANGED')
                if time_evt is not None:
                    ctrl.Bind(time_evt, write)

                def refresh(ctrl=ctrl, name=name, builder=self):
                    cur = str(builder.get_var(name, '') or '')
                    try:
                        if ctrl.GetValue().Format('%H:%M') != cur:
                            hh, mm = (cur.split(':') + ['0', '0'])[:2]
                            t = wx.DateTime()
                            t.Set(int(mm), int(hh))
                            ctrl.SetValue(t)
                    except Exception:
                        pass
                self.refreshers.append(refresh)
            else:
                ctrl = wx.TextCtrl(parent, value=cur)

                def write(event, ctrl=ctrl, name=name):
                    self.set_var(name, ctrl.GetValue())
                ctrl.Bind(wx.EVT_TEXT, write)

                def refresh(ctrl=ctrl, name=name, builder=self):
                    cur = str(builder.get_var(name, '') or '')
                    if ctrl.GetValue() != cur:
                        ctrl.ChangeValue(cur)
                self.refreshers.append(refresh)
            return self.wrap(parent, node, ctrl, 0, False)
        if k == 'IMAGE':
            name = self.bind_name(node)
            ctrl = wx.StaticBitmap(parent)
            builder = self

            def refresh(ctrl=ctrl, name=name, builder=builder):
                path = str(builder.get_var(name, '') or '')
                if path and os.path.exists(path):
                    img = wx.Image(path, wx.BITMAP_TYPE_ANY)
                    if img.IsOk():
                        ctrl.SetBitmap(wx.Bitmap(img))
                        sz = ctrl.GetContainingSizer()
                        if sz is not None:
                            sz.Layout()
            self.refreshers.append(refresh)
            refresh()
            return ctrl, 0, False
        if k == 'PROGRESSBAR':
            name = self.bind_name(node)
            g = wx.Gauge(parent, range=int(self.attr(node, 'MAX', 100) or 100))
            builder = self

            def refresh(g=g, name=name, builder=builder):
                try:
                    g.SetValue(int(builder.get_var(name, 0) or 0))
                except (TypeError, ValueError):
                    pass
            self.refreshers.append(refresh)
            refresh()
            return self.wrap(parent, node, g, 0, False)
        if k == 'TABLEVIEW':
            return self.build_tableview(parent, node)
        if k == 'LISTVIEW':
            name = self.bind_name(node)
            lbl = str(self.attr(node, 'LABEL', '') or 'Items')
            lc = wx.ListCtrl(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
            sel_e = node.attrs.get('SEL')
            sel_var = sel_e.name if (sel_e is not None and
                                     sel_e.kind == 'Var') else None
            onchange = self.handler(node, 'ONCHANGE')
            builder = self
            row_map = []

            def on_select(event, lc=lc, builder=builder, sel_var=sel_var,
                          onchange=onchange, row_map=row_map):
                idx = lc.GetFirstSelected()
                sel = row_map[idx] if idx != -1 and idx < len(row_map) \
                    else None
                if sel_var:
                    builder.set_module_var(sel_var, sel)
                if onchange:
                    onchange(event)
                # keep keyboard focus in the navigator: refreshers may
                # rebuild the editor while this handler runs
                try:
                    lc.SetFocus()
                except Exception:
                    pass
                # schedule a late re-assert so native click processing
                # and handler-triggered rebuilds cannot steal focus
                wx.CallAfter(lc.SetFocus)

            lc.Bind(wx.EVT_LIST_ITEM_SELECTED, on_select)
            lc.Bind(wx.EVT_LIST_ITEM_DESELECTED, on_select)

            def refresh(lc=lc, name=name, lbl=lbl, builder=builder,
                        sel_var=sel_var, row_map=row_map):
                v = builder.get_var(name, None)
                rows = v.items if isinstance(v, QList) else []
                rows = [r for r in rows]
                cols = []
                if rows and isinstance(rows[0], QDict):
                    cols = list(rows[0].data.keys())
                elif rows and isinstance(rows[0], dict):
                    cols = list(rows[0].keys())
                keep = str(builder.get_var(sel_var, '')) \
                    if sel_var else ''
                lc.ClearAll()
                if not cols:
                    lc.InsertColumn(0, lbl)
                    lc.SetColumnWidth(0, lc.FromDIP(240))
                else:
                    for ci, c in enumerate(cols):
                        lc.InsertColumn(ci, str(c))
                        lc.SetColumnWidth(ci, lc.FromDIP(140))
                row_map[:] = rows
                for r in rows:
                    data = r.data if isinstance(r, QDict) else \
                        (r if isinstance(r, dict) else {})
                    if cols:
                        vals = [builder.disp(data.get(c, ''))
                                for c in cols]
                    else:
                        vals = [builder.disp(r)]
                    idx = lc.InsertItem(lc.GetItemCount(),
                                        vals[0] if vals else '')
                    for ci in range(1, len(vals)):
                        lc.SetItem(idx, ci, vals[ci])
                if keep:
                    for i, r in enumerate(rows):
                        data = r.data if isinstance(r, QDict) else \
                            (r if isinstance(r, dict) else {})
                        first = builder.disp(data.get(cols[0], '')) \
                            if cols else builder.disp(r)
                        if first == keep:
                            lc.Select(i)
                            break
                if lc.GetItemCount():
                    i = lc.GetFirstSelected()
                    lc.SetItemState(i if i != -1 else 0,
                                    wx.LIST_STATE_FOCUSED,
                                    wx.LIST_STATE_FOCUSED)
            self.refreshers.append(refresh)
            refresh()
            lc.SetMinSize(lc.FromDIP(wx.Size(260, 120)))
            return self.wrap(parent, node, lc, 1, True)

        if k == 'CHART':
            name = self.bind_name(node)
            panel = wx.ChartPanel(parent) if hasattr(wx, 'ChartPanel') \
                else wx.Panel(parent)
            builder = self
            panel.Bind(wx.EVT_PAINT, _chart_painter(builder, name, panel))

            def refresh(panel=panel):
                panel.Refresh()
            self.refreshers.append(refresh)
            panel.SetMinSize(panel.FromDIP(wx.Size(280, 160)))
            return panel, 1, True
        if k == 'FILEPICKER':
            name = self.bind_name(node)
            fp = wx.FilePickerCtrl(parent)
            fp.SetPath(str(self.get_var(name, '') or ''))

            def write(event, fp=fp, name=name):
                self.set_var(name, fp.GetPath())
            fp.Bind(wx.EVT_FILEPICKER_CHANGED, write)

            def refresh(fp=fp, name=name, builder=self):
                p = str(builder.get_var(name, '') or '')
                if fp.GetPath() != p:
                    fp.SetPath(p)
            self.refreshers.append(refresh)
            return self.wrap(parent, node, fp, 0, False)
        if k == 'FOLDERPICKER':
            name = self.bind_name(node)
            fp = wx.DirPickerCtrl(parent)
            fp.SetPath(str(self.get_var(name, '') or ''))

            def write(event, fp=fp, name=name):
                self.set_var(name, fp.GetPath())
            fp.Bind(wx.EVT_DIRPICKER_CHANGED, write)

            def refresh(fp=fp, name=name, builder=self):
                p = str(builder.get_var(name, '') or '')
                if fp.GetPath() != p:
                    fp.SetPath(p)
            self.refreshers.append(refresh)
            return self.wrap(parent, node, fp, 0, False)
        if k == 'COLORPICKER':
            name = self.bind_name(node)
            cp = wx.ColourPickerCtrl(parent)
            cur = str(self.get_var(name, '') or '')
            try:
                cp.SetColour(wx.Colour(cur))
            except Exception:
                pass

            def write(event, cp=cp, name=name):
                c = cp.GetColour()
                self.set_var(name, '#%02X%02X%02X' % (c.Red(), c.Green(), c.Blue()))
            cp.Bind(wx.EVT_COLOURPICKER_CHANGED, write)

            def refresh(cp=cp, name=name, builder=self):
                cur = str(builder.get_var(name, '') or '')
                try:
                    c = cp.GetColour()
                    hexv = '#%02X%02X%02X' % (c.Red(), c.Green(), c.Blue())
                    if cur and hexv.upper() != cur.upper():
                        cp.SetColour(wx.Colour(cur))
                except Exception:
                    pass
            self.refreshers.append(refresh)
            return self.wrap(parent, node, cp, 0, False)
        if k == 'CODEEDITOR':
            name = self.bind_name(node)
            import wx.stc as stc
            from .styled import configure_qbx_stc
            ctrl = stc.StyledTextCtrl(parent)
            theme = self.attr(node, 'THEME', '')
            configure_qbx_stc(ctrl, theme=str(theme) if theme else None)
            self.editors.append(ctrl)
            self.editor_names[id(ctrl)] = name
            ctrl.SetText(str(self.get_var(name, '') or ''))
            onchange = self.handler(node, 'ONCHANGE')
            builder = self

            def write(event, ctrl=ctrl, name=name, onchange=onchange,
                      builder=builder):
                if builder._updating:
                    return
                builder.set_var(name, ctrl.GetText())
                if onchange:
                    onchange(event)
            ctrl.Bind(stc.EVT_STC_CHANGE, write)

            line_e = node.attrs.get('LINEVAR')
            line_var = line_e.name if line_e is not None and \
                line_e.kind == 'Var' else None
            state = {'last': -1}

            def refresh(ctrl=ctrl, name=name, builder=builder,
                        line_var=line_var, state=state):
                v = str(builder.get_var(name, '') or '')
                if ctrl.GetText() != v:
                    ctrl.SetText(v)
                    ctrl.Colourise(0, -1)
                if line_var:
                    try:
                        ln = int(builder.get_var(line_var, -1))
                    except (TypeError, ValueError):
                        return
                    if ln >= 1 and ln != state['last']:
                        state['last'] = ln
                        ctrl.GotoLine(min(ln, ctrl.GetLineCount()) - 1)
            self.refreshers.append(refresh)
            return ctrl, 1, True
        if k == 'TREEVIEW':
            return self.build_treeview(parent, node)
        if k in ('WEBVIEW', 'HTMLVIEW'):
            return self.build_webview(parent, node)
        if k == 'MARKDOWN':
            return self.build_markdown(parent, node)
        if k in ('ALERT', 'NOTIFICATION', 'TOOLTIP'):
            if k == 'TOOLTIP' or not node.args:
                return None
            txt = self.eval_display(node.args[0])
            prefix = '! ' if k == 'ALERT' else '(i) '
            st = wx.StaticText(parent, label=prefix + txt)
            if k == 'ALERT':
                st.SetForegroundColour(wx.Colour('#B00000'))
            return st, 0, False
        raise QBXError('SyntaxError', 'Unknown widget %r.' % k,
                       node.line, node.col)

    def build_webview(self, parent, node):
        name = self.bind_name(node)
        try:
            import wx.html2 as html2
            ctrl = html2.WebView.New(parent)
            is_web = True
        except Exception:
            import wx.html as html
            ctrl = html.HtmlWindow(parent)
            is_web = False
        state = {'last': None}

        def load(val, ctrl=ctrl, is_web=is_web, state=state):
            s = str(val or '')
            if not s:
                return
            if s == state['last']:
                return
            state['last'] = s
            try:
                if s.lstrip().startswith('<'):
                    if is_web:
                        ctrl.SetPage(s, '')
                    else:
                        ctrl.SetPage(s)
                else:
                    if is_web:
                        ctrl.LoadURL(s)
                    else:
                        ctrl.LoadPage(s)
            except Exception:
                pass

        url = self.attr(node, 'URL')
        if url is not None:
            load(url)
        builder = self

        def refresh(ctrl=ctrl, name=name, builder=builder, load=load):
            v = builder.get_var(name, None)
            if v is not None:
                load(v)
        self.refreshers.append(refresh)
        return self.wrap(parent, node, ctrl, 1, True)

    def build_markdown(self, parent, node):
        name = self.bind_name(node)
        import wx.html as html
        from .markdown import to_html
        from .styled import configure_qbx_stc
        import wx.stc as stc
        splitter = wx.SplitterWindow(parent)
        editor = stc.StyledTextCtrl(splitter)
        mtheme = self.attr(node, 'THEME', '')
        configure_qbx_stc(editor, theme=str(mtheme) if mtheme else None)
        self.editors.append(editor)
        self.editor_names[id(editor)] = name
        preview = html.HtmlWindow(splitter)
        splitter.SplitVertically(editor, preview)
        splitter.SetSashPosition(splitter.FromDIP(320))
        splitter.SetMinimumPaneSize(splitter.FromDIP(120))
        text = str(self.get_var(name, '') or '')
        editor.SetText(text)
        preview.SetPage(to_html(text))
        onchange = self.handler(node, 'ONCHANGE')
        builder = self

        def write(event, editor=editor, name=name, onchange=onchange,
                  builder=builder):
            if builder._updating:
                return
            builder.set_var(name, editor.GetText())
            preview.SetPage(to_html(editor.GetText()))
            if onchange:
                onchange(event)
        editor.Bind(stc.EVT_STC_CHANGE, write)

        def refresh(editor=editor, preview=preview, name=name,
                    builder=builder):
            v = str(builder.get_var(name, '') or '')
            if editor.GetText() != v:
                editor.SetText(v)
                preview.SetPage(to_html(v))
        self.refreshers.append(refresh)
        tt = self.attr(node, 'TOOLTIP')
        if tt is not None:
            editor.SetToolTip(str(tt))
        return splitter, 1, True

    def build_textlike(self, parent, node, k):
        name = self.bind_name(node)
        style = 0
        if k == 'PASSWORD':
            style = wx.TE_PASSWORD
        elif k == 'TEXTAREA':
            style = wx.TE_MULTILINE
        val = self.get_var(name, '')
        if val is None:
            val = ''
        ctrl = wx.TextCtrl(parent, value=str(val), style=style)
        ph = self.attr(node, 'PLACEHOLDER')
        if ph is not None and hasattr(ctrl, 'SetHint'):
            ctrl.SetHint(str(ph))
        onchange = self.handler(node, 'ONCHANGE')
        onsubmit = self.handler(node, 'ONSUBMIT')
        builder = self

        def write(event, ctrl=ctrl, name=name, onchange=onchange, builder=builder):
            builder.set_var(name, ctrl.GetValue())
            if onchange:
                onchange(event)
        ctrl.Bind(wx.EVT_TEXT, write)

        def refresh(ctrl=ctrl, name=name, builder=builder):
            v = builder.get_var(name, '')
            s = '' if v is None else str(v)
            if ctrl.GetValue() != s:
                ctrl.ChangeValue(s)
        builder.refreshers.append(refresh)
        tt = self.attr(node, 'TOOLTIP')
        if tt is not None:
            ctrl.SetToolTip(str(tt))
        if onsubmit:
            ctrl.Bind(wx.EVT_TEXT_ENTER, onsubmit)
        if k == 'TEXTAREA':
            ctrl.SetMinSize(ctrl.FromDIP(wx.Size(-1, 80)))
            return self.wrap(parent, node, ctrl, 1, True)
        if k == 'TEXTBOX':
            builder_ref = self

            def on_key(event, ctrl=ctrl, parent=parent, builder=builder_ref):
                if event.GetKeyCode() == wx.WXK_DOWN and not \
                        (event.ShiftDown() or event.ControlDown()):
                    lbs = builder.parent_listboxes.get(id(parent))
                    if lbs:
                        lb = lbs[0]
                        if lb.GetSelection() == wx.NOT_FOUND and lb.GetCount():
                            lb.SetSelection(0)
                        lb.SetFocus()
                        return
                event.Skip()
            ctrl.Bind(wx.EVT_KEY_DOWN, on_key)
        ctrl.SetMinSize(ctrl.FromDIP(wx.Size(140, 24)))
        return self.wrap(parent, node, ctrl, 0, False)

    def build_tableview(self, parent, node):
        name = self.bind_name(node)
        lc = wx.ListCtrl(parent, style=wx.LC_REPORT)
        builder = self
        sel_var = None
        sel_e = node.attrs.get('SEL')
        if sel_e is not None and sel_e.kind == 'Var':
            sel_var = sel_e.name
        selidx_var = None
        sidx_e = node.attrs.get('SELINDEX')
        if sidx_e is not None and sidx_e.kind == 'Var':
            selidx_var = sidx_e.name
        selidx_var = selidx_var if selidx_var and selidx_var != sel_var else None

        row_map = []

        def on_select(event, lc=lc, builder=builder, sel_var=sel_var,
                      selidx_var=selidx_var, row_map=row_map):
            idx = lc.GetFirstSelected()
            sel = row_map[idx] if idx != -1 and idx < len(row_map) else None
            if sel_var:
                builder.set_module_var(sel_var, sel)
            if selidx_var:
                builder.set_module_var(selidx_var, idx if idx != -1 else -1)
            event.Skip()

        lc.Bind(wx.EVT_LIST_ITEM_SELECTED, on_select)
        lc.Bind(wx.EVT_LIST_ITEM_DESELECTED, on_select)

        last_cols = ['']

        def refresh(lc=lc, name=name, builder=builder, selidx_var=selidx_var,
                    last_cols=last_cols):
            v = builder.get_var(name, None)
            rows = v.items if isinstance(v, QList) else []
            rows = [r for r in rows]
            keep = lc.GetFirstSelected()
            cols = []
            if rows and isinstance(rows[0], QDict):
                cols = list(rows[0].data.keys())
                last_cols[:] = list(cols)
            elif rows and isinstance(rows[0], dict):
                cols = list(rows[0].keys())
                last_cols[:] = list(cols)
            elif last_cols and last_cols[0]:
                cols = list(last_cols)
            lc.ClearAll()
            for ci, c in enumerate(cols):
                lc.InsertColumn(ci, str(c))
                lc.SetColumnWidth(ci, lc.FromDIP(130))
            row_map[:] = rows
            for r in rows:
                data = r.data if isinstance(r, QDict) else \
                    r if isinstance(r, dict) else {}
                idx = lc.InsertItem(lc.GetItemCount(),
                                    builder.disp(data.get(cols[0]) if cols else ''))
                for ci in range(1, len(cols)):
                    lc.SetItem(idx, ci, builder.disp(data.get(cols[ci])))
            if selidx_var and keep != -1 and keep < lc.GetItemCount():
                lc.Select(keep)
        self.refreshers.append(refresh)
        refresh()
        lc.SetMinSize(lc.FromDIP(wx.Size(360, 140)))
        return self.wrap(parent, node, lc, 1, True)

    def build_treeview(self, parent, node):
        if not node.args:
            tv = wx.TreeCtrl(parent)
            root = tv.AddRoot('root')
            for c in node.children:
                if c.gkind in ('LABEL', 'HEADING') and c.args:
                    tv.AppendItem(root, self.eval_display(c.args[0]))
                elif c.gkind is None and c.kind == 'Str':
                    tv.AppendItem(root, self.disp(c))
            tv.ExpandAllChildren(root)
            tv.SetMinSize(tv.FromDIP(wx.Size(220, 120)))
            return tv, 0, False
        name = self.bind_name(node)
        tv = wx.TreeCtrl(parent)
        builder = self
        sel_e = node.attrs.get('SEL')
        sel_var = sel_e.name if sel_e is not None and sel_e.kind == 'Var' \
            else None

        def build_items(tv, parent_id, v):
            items = v.data if isinstance(v, QDict) else \
                v.items if isinstance(v, QList) else []
            for k, val in (items.items() if isinstance(items, dict)
                           else enumerate(items)):
                key = builder.disp(k)
                if isinstance(val, (QDict, QList, dict, list)):
                    child = tv.AppendItem(parent_id, key)
                    build_items(tv, child, val)
                else:
                    tv.AppendItem(parent_id, key + ': ' + builder.disp(val))

        def refresh(tv=tv, name=name, builder=builder):
            v = builder.get_var(name, None)
            if not isinstance(v, (QDict, QList)):
                return
            tv.DeleteAllItems()
            root = tv.AddRoot('root')
            build_items(tv, root, v)
            tv.ExpandAllChildren(root)

        def on_select(event, tv=tv, builder=builder, sel_var=sel_var):
            item = event.GetItem()
            if sel_var and item is not None and item.IsOk():
                path = []
                while item is not None and item.IsOk():
                    parent = tv.GetItemParent(item)
                    if parent is None or not parent.IsOk():
                        break
                    path.append(tv.GetItemText(item))
                    item = parent
                builder.set_module_var(sel_var, '/'.join(reversed(path)))
            event.Skip()

        tv.Bind(wx.EVT_TREE_SEL_CHANGED, on_select)
        self.refreshers.append(refresh)
        refresh()
        tv.SetMinSize(tv.FromDIP(wx.Size(220, 120)))
        return self.wrap(parent, node, tv, 1, True)



class _FindReplaceDialog:
    """Built-in Find / Replace dialog for CODEEDITOR / TEXTAREA widgets."""

    def __init__(self, parent, editor, builder, initial=''):
        self.editor = editor
        self.builder = builder
        self.dlg = wx.Dialog(parent, title='Find / Replace')
        box = wx.BoxSizer(wx.VERTICAL)
        box.Add(wx.StaticText(self.dlg, label='Find what:'), 0,
                wx.ALL, self._b)
        self.find_box = wx.TextCtrl(self.dlg, value=str(initial or ''))
        box.Add(self.find_box, 0, wx.EXPAND | wx.ALL, self._b)
        box.Add(wx.StaticText(self.dlg, label='Replace with:'), 0,
                wx.ALL, self._b)
        self.repl_box = wx.TextCtrl(self.dlg)
        box.Add(self.repl_box, 0, wx.EXPAND | wx.ALL, self._b)
        self.match_case = wx.CheckBox(self.dlg, label='Match case')
        box.Add(self.match_case, 0, wx.ALL, self._b)
        self.status = wx.StaticText(self.dlg, label='')
        box.Add(self.status, 0, wx.ALL, self._b)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.find_btn = wx.Button(self.dlg, label='Find Next')
        self.repl_btn = wx.Button(self.dlg, label='Replace')
        self.all_btn = wx.Button(self.dlg, label='Replace All')
        self.close_btn = wx.Button(self.dlg, label='Close')
        row.Add(self.find_btn, 0, wx.ALL, self._b)
        row.Add(self.repl_btn, 0, wx.ALL, self._b)
        row.Add(self.all_btn, 0, wx.ALL, self._b)
        row.Add(self.close_btn, 0, wx.ALL, self._b)
        box.Add(row, 0, wx.ALIGN_CENTER)
        self.dlg.SetSizer(box)
        self.find_btn.Bind(wx.EVT_BUTTON, self.on_find)
        self.repl_btn.Bind(wx.EVT_BUTTON, self.on_replace)
        self.all_btn.Bind(wx.EVT_BUTTON, self.on_replace_all)
        self.close_btn.Bind(wx.EVT_BUTTON, self.on_close)

    _b = 6

    def _casefold(self, s):
        return s if self.match_case.GetValue() else s.lower()

    def _find(self):
        needle = self.find_box.GetValue()
        if not needle:
            return False
        hay = self._casefold(self.editor.GetText())
        needle = self._casefold(needle)
        sel = self.editor.GetSelection()
        start = sel[1] if isinstance(sel, tuple) and len(sel) == 2 else 0
        if not isinstance(start, int) or isinstance(start, bool):
            start = 0
        idx = hay.find(needle, start)
        if idx == -1:
            idx = hay.find(needle)
        if idx == -1:
            self.status.SetLabel('Not found.')
            return False
        self.editor.SetSelection(idx, idx + len(needle))
        self.status.SetLabel('Found.')
        return True

    def _sync(self):
        name = self.builder.editor_names.get(id(self.editor))
        if name:
            self.builder.set_var(name, self.editor.GetText())
            self.builder.refresh_all()

    def on_find(self, event):
        self._find()
        if event is not None and hasattr(event, 'Skip'):
            event.Skip()

    def on_replace(self, event):
        needle = self.find_box.GetValue()
        if needle:
            s = self.editor.GetText()
            sel = self.editor.GetSelection()
            if isinstance(sel, tuple) and len(sel) == 2 and sel[0] < sel[1]:
                seg = s[sel[0]:sel[1]]
                fold = self.match_case.GetValue()
                if seg == needle or (not fold and
                                     seg.lower() == needle.lower()):
                    repl = self.repl_box.GetValue()
                    self.editor.SetText(
                        s[:sel[0]] + repl + s[sel[1]:])
                    self._sync()
        self._find()
        if event is not None and hasattr(event, 'Skip'):
            event.Skip()

    def on_replace_all(self, event):
        needle = self.find_box.GetValue()
        repl = self.repl_box.GetValue()
        if needle:
            s = self.editor.GetText()
            if self.match_case.GetValue():
                n = s.count(needle)
                if n:
                    self.editor.SetText(s.replace(needle, repl))
            else:
                low, nlow = s.lower(), needle.lower()
                n = low.count(nlow)
                if n:
                    out = []
                    pos = 0
                    while True:
                        i = low.find(nlow, pos)
                        if i == -1:
                            out.append(s[pos:])
                            break
                        out.append(s[pos:i])
                        out.append(repl)
                        pos = i + len(needle)
                    self.editor.SetText(''.join(out))
            self.status.SetLabel('Replaced %d.' % n)
            self._sync()
        if event is not None and hasattr(event, 'Skip'):
            event.Skip()

    def on_close(self, event):
        self.dlg.EndModal(wx.ID_OK)
        if event is not None and hasattr(event, 'Skip'):
            event.Skip()


# -- chart painting -------------------------------------------------------------
def _chart_painter(builder, name, panel):
    def on_paint(event):
        dc = wx.PaintDC(panel)
        dc.SetBackground(wx.Brush(panel.GetBackgroundColour()))
        dc.Clear()
        spec = builder.get_var(name, None)
        data = spec.data if isinstance(spec, QDict) else {}
        ctype = str(data.get('type', 'bar'))
        labels = data.get('labels')
        values = data.get('values')
        labels = labels.items if isinstance(labels, QList) else []
        values = values.items if isinstance(values, QList) else []
        nums = [float(v) if isinstance(v, (int, float)) and
                not isinstance(v, bool) else 0.0 for v in values]
        w, h = panel.GetClientSize()
        title = data.get('title')
        top = 8
        if title:
            dc.DrawText(str(title), 8, 4)
            top = 26
        if not nums or w < 60 or h < 40:
            return
        if ctype == 'pie':
            total = sum(nums) or 1.0
            cx, cy, r = w / 2.0, top + (h - top) / 2.0, min(w, h - top) / 2.0 - 8
            ang = 0.0
            for i, v in enumerate(nums):
                ext = 360.0 * v / total
                dc.SetBrush(wx.Brush(wx.Colour(PIE_COLORS[i % len(PIE_COLORS)])))
                dc.DrawEllipticArc(cx - r, cy - r, 2 * r, 2 * r, ang, ang + ext)
                ang += ext
            return
        left, right, bottom = 44, w - 12, h - 24
        plot_w, plot_h = right - left, bottom - top
        maxv = max(nums) or 1.0
        minv = min(0.0, min(nums))
        rng = (maxv - minv) or 1.0

        def y(v):
            return bottom - (v - minv) / rng * plot_h
        dc.SetPen(wx.Pen(wx.Colour('#888888')))
        dc.DrawLine(left, bottom, right, bottom)
        dc.DrawLine(left, top, left, bottom)
        if ctype == 'bar':
            n = len(nums)
            bw = plot_w / n
            dc.SetBrush(wx.Brush(wx.Colour('#4472C4')))
            for i, v in enumerate(nums):
                x0 = left + i * bw + bw * 0.15
                dc.DrawRectangle(int(x0), int(y(v)), max(2, int(bw * 0.7)),
                                 int(bottom - y(v)))
                if i < len(labels):
                    dc.DrawText(str(labels[i]), int(x0), int(bottom) + 2)
        else:
            pts = []
            n = len(nums)
            for i, v in enumerate(nums):
                px = left + (plot_w * i / max(1, n - 1) if n > 1 else plot_w / 2)
                pts.append((int(px), int(y(v))))
            dc.SetPen(wx.Pen(wx.Colour('#ED7D31'), 2))
            dc.DrawLines(pts)
            dc.SetBrush(wx.Brush(wx.Colour('#ED7D31')))
            for px, py in pts:
                dc.DrawCircle(px, py, 3)
            for i, (px, py) in enumerate(pts):
                if i < len(labels):
                    dc.DrawText(str(labels[i]), px - 8, int(bottom) + 2)
    return on_paint


_DUMMY = None


class _DummyNode:
    line = None
    col = None
    kind = 'Dummy'



_DUMMY = _DummyNode()

