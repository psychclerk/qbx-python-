"""A faithful mock of the wx API surface used by qbx.gui / qbx.styled.

Install with wxmock.install() BEFORE importing qbx.gui — it registers a
fake 'wx' and 'wx.stc' in sys.modules. Tests drive widgets by firing the
recorded event handlers via wxmock.fire().
"""
import sys
import types


class MockEvent:
    def __init__(self, name):
        self.name = name


class Event:
    def __init__(self, widget, **data):
        self.widget = widget
        self.skipped = False
        self.vetoed = False
        for k, v in data.items():
            if k.startswith('Get') and not callable(v):
                setattr(self, '_' + k, v)
                setattr(self, k,
                        (lambda kk: (lambda: getattr(self, '_' + kk)))(k))
            else:
                setattr(self, k, v)

    def GetEventObject(self):
        return self.widget

    def Skip(self):
        self.skipped = True

    def Veto(self):
        self.vetoed = True

    def ControlDown(self):
        return False

    def ShiftDown(self):
        return False

    def AltDown(self):
        return False


class _TheApp:
    instance = None


class PyDeadObjectError(Exception):
    pass


class Size:
    def __init__(self, x=-1, y=-1):
        self.x, self.y = x, y

    def __eq__(self, other):
        return isinstance(other, Size) and (self.x, self.y) == (other.x, other.y)

    def __iter__(self):
        return iter((self.x, self.y))

    def __repr__(self):
        return 'Size(%s,%s)' % (self.x, self.y)


class Colour:
    def __init__(self, spec='#000000'):
        spec = str(spec)
        if spec.startswith('#') and len(spec) == 7:
            self.r = int(spec[1:3], 16)
            self.g = int(spec[3:5], 16)
            self.b = int(spec[5:7], 16)
        else:
            self.r = self.g = self.b = 0

    def Red(self):
        return self.r

    def Green(self):
        return self.g

    def Blue(self):
        return self.b


class Font:
    def __init__(self, size=10, family=None, style=None, weight=None,
                 underline=False, face='', **kw):
        self.point = size
        self.face = face or 'MockFace'
        self.bold = False

    def IsOk(self):
        return True

    def GetFaceName(self):
        return self.face

    def GetPointSize(self):
        return self.point

    def SetPointSize(self, p):
        self.point = p

    def Bold(self):
        f = Font(self.point, face=self.face)
        f.bold = True
        return f


class DateTime:
    def __init__(self):
        self.d, self.mo, self.y = 1, 1, 1900
        self.hh, self.mm = 0, 0

    def Set(self, *a):
        if len(a) >= 3:
            self.d, self.mo, self.y = a[0], a[1] + 1, a[2]
        elif len(a) == 2:
            self.mm, self.hh = a[0], a[1]
        return self

    def Format(self, fmt):
        if fmt == '%Y-%m-%d':
            return '%04d-%02d-%02d' % (self.y, self.mo, self.d)
        if fmt == '%H:%M':
            return '%02d:%02d' % (self.hh, self.mm)
        return ''


class Bitmap:
    def __init__(self, source=None):
        self.source = source

    def ConvertToImage(self):
        return Image()

    def IsOk(self):
        return True


class Image:
    def __init__(self, path=None, kind=None):
        self.path = path
        self.ok = path is not None

    def IsOk(self):
        return self.ok

    def Scale(self, w, h, quality=None):
        return self

    def ConvertToBitmap(self):
        return Bitmap(self.path)


class Item:
    """Generic tree/menu item handle."""
    def __init__(self, label='', parent=None):
        self.label = label
        self.parent = parent
        self.children = []

    def IsOk(self):
        return self is not None


RESULT_QUEUE = []          # dialog results, popped in creation order
MESSAGEBOXES = []          # recorded (text, title, flags)
MESSAGEBOX_RESULT = []     # forced MessageBox results, popped per call


def _next_dialog_result(default):
    if RESULT_QUEUE:
        return RESULT_QUEUE.pop(0)
    return default


def MessageBox(text, title='', flags=0):
    MESSAGEBOXES.append((str(text), str(title), flags))
    if MESSAGEBOX_RESULT:
        return MESSAGEBOX_RESULT.pop(0)
    return 5100  # OK


class Widget:
    def __init__(self, parent=None, **kw):
        self.parent = parent
        self.bindings = {}
        self.enabled = True
        self.shown = True
        self.tooltip = None
        self.destroyed = False
        self.children = []
        if parent is not None and isinstance(parent, Widget):
            parent.children.append(self)
        for k, v in kw.items():
            setattr(self, k, v)

    def GetChildren(self):
        return list(self.children)

    def SetBackgroundColour(self, c):
        self.bg = c

    def SetForegroundColour(self, c):
        self.fg = c

    def Bind(self, evt, handler, id=None, source=None):
        self.bindings.setdefault((evt, id), []).append(handler)

    def fire(self, evt, **data):
        event = Event(self, **data)
        key = data.get('id')
        handlers = list(self.bindings.get((evt, key), []))
        if key is not None:
            handlers += self.bindings.get((evt, None), [])
        for h in handlers:
            h(event)
        return event

    def FromDIP(self, v):
        return v

    def SetFocus(self):
        FOCUSED.append(self)

    def SetToolTip(self, tip):
        self.tooltip = tip

    def Show(self, show=True):
        self.shown = bool(show)

    def IsShown(self):
        if self.destroyed:
            raise PyDeadObjectError('window destroyed')
        return self.shown

    def IsBeingDeleted(self):
        return self.destroyed

    def SetMinSize(self, s):
        self.min_size = s

    def GetMinSize(self):
        return getattr(self, 'min_size', None)

    def Refresh(self):
        self.refreshed = True

    def SetStatusText(self, text):
        self.status_text = str(text)

    def GetContainingSizer(self):
        return getattr(self, 'containing_sizer', None)

    def GetParent(self):
        return self.parent

    def Destroy(self):
        self.destroyed = True
        if self in ALL_FRAMES:
            ALL_FRAMES.remove(self)
        self.fire(sys.modules['wx'].EVT_DESTROY)


FOCUSED = []


class Sizer:
    def __init__(self, orient=0, *args, **kw):
        self.items = []
        self.orient = orient

    def Add(self, item, proportion=0, flag=0, border=0, **kw):
        self.items.append((item, proportion, flag, border))
        if isinstance(item, Widget):
            item.containing_sizer = self
        return item

    def Layout(self):
        self.laid_out = True

    def SetSizeHints(self, *a):
        pass

    def GetStaticBox(self):
        return getattr(self, 'static_box', None)

    def SetItemMinSize(self, *a):
        pass


class StaticBoxSizer(Sizer):
    def __init__(self, orient=0, parent=None, label='', **kw):
        super().__init__(orient)
        self.static_box = parent
        self.parent = parent
        if parent is not None and isinstance(parent, Widget):
            parent.children.append(self)


ALL_FRAMES = []


class Frame(Widget):
    def __init__(self, parent=None, title='', **kw):
        super().__init__(parent, title=title)
        ALL_FRAMES.append(self)
        self.shown = False
        self.menubar = None
        self.toolbar = None
        self.statusbar = None
        self.status_text = ''
        self.close_requested = False

    def SetClientSize(self, size):
        self.client_size = size

    def GetClientSize(self):
        return getattr(self, 'client_size', Size(800, 600))

    def GetSize(self):
        return getattr(self, 'client_size', Size(800, 600))

    def SetMenuBar(self, mb):
        self.menubar = mb

    def SetToolBar(self, tb):
        self.toolbar = tb

    def CreateToolBar(self, style=0):
        self.toolbar = ToolBar(self)
        return self.toolbar

    def CreateStatusBar(self):
        self.statusbar = Widget(self)
        return self.statusbar

    def GetMenuBar(self):
        return self.menubar

    def GetToolBar(self):
        return self.toolbar

    def GetStatusBar(self):
        return self.statusbar

    def SetStatusText(self, text):
        self.status_text = str(text)

    def Show(self, show=True):
        self.shown = bool(show)

    def Raise(self):
        self.raised = True

    def SendSizeEvent(self):
        self.size_event = True

    def Layout(self):
        self.laid_out = True

    def SetSizer(self, sizer):
        self.sizer = sizer

    def Close(self, force=False):
        self.close_requested = True
        ev = self.fire(sys.modules['wx'].EVT_CLOSE)
        if ev.skipped and not ev.vetoed:
            self.Destroy()
        return ev

    def SetTitle(self, t):
        self.title = t


class Panel(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.SetSizer(kw.pop('sizer', None)) if 'sizer' in kw else None

    def SetSizer(self, sizer):
        self.sizer = sizer

    def GetSizer(self):
        return self.sizer

    def Layout(self):
        self.laid_out = True


class ScrolledWindow(Panel):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.scroll_rate = (0, 0)

    def SetScrollRate(self, x, y):
        self.scroll_rate = (x, y)


class StaticText(Widget):
    def __init__(self, parent=None, label='', **kw):
        super().__init__(parent)
        self.label = str(label)
        self._font = Font(9)

    def GetFont(self):
        return self._font

    def SetFont(self, f):
        self._font = f

    def SetLabel(self, l):
        self.label = str(l)

    def GetLabel(self):
        return self.label

    def SetBackgroundColour(self, c):
        self.bg = c

    def SetForegroundColour(self, c):
        self.fg = c


class TextCtrl(Widget):
    def __init__(self, parent=None, value='', style=0, **kw):
        super().__init__(parent)
        self.value = str(value)
        self.style = style
        self.hint = None
        self.min_size = None

    def GetValue(self):
        return self.value

    def SetValue(self, v):
        self.value = str(v)

    def ChangeValue(self, v):
        self.value = str(v)

    def GetText(self):
        return self.value

    def SetText(self, v):
        self.value = str(v)

    def AddText(self, v):
        self.value += str(v)

    def ClearAll(self):
        self.value = ''

    def SetHint(self, hint):
        self.hint = hint

    def SetMinSize(self, s):
        self.min_size = s

    def SetEditable(self, e):
        self.editable = e

    def Cut(self):
        self.cut_called = True

    def Copy(self):
        self.copy_called = True

    def Paste(self):
        self.paste_called = True

    def SelectAll(self):
        self.selectall_called = True

    def GetSelection(self):
        return getattr(self, 'sel_range', (0, 0))

    def SetSelection(self, a, b=None):
        self.sel_range = (a, b if b is not None else a)

    def GetStringSelection(self):
        r = getattr(self, 'sel_range', (0, 0))
        if isinstance(r, tuple) and r[0] < r[1]:
            return self.value[r[0]:r[1]]
        return ''

    def SetFont(self, f):
        self.font = f

    def SetReadOnly(self, ro):
        self.readonly = ro

    def ScrollToLine(self, line):
        self.scrolled_to = line

    def GetLineCount(self):
        return (self.value.count('\n') + 1) if self.value else 1


class SpinCtrl(Widget):
    def __init__(self, parent=None, min=0, max=100, initial=0, **kw):
        super().__init__(parent)
        self.min, self.max = min, max
        self.value = initial

    def GetValue(self):
        return self.value

    def SetValue(self, v):
        self.value = int(v)


class CheckBox(Widget):
    def __init__(self, parent=None, label='', **kw):
        super().__init__(parent)
        self.label = str(label)
        self.checked = False

    def GetValue(self):
        return self.checked

    def SetValue(self, v):
        self.checked = bool(v)


class Slider(Widget):
    def __init__(self, parent=None, value=0, minValue=0, maxValue=100,
                 style=0, **kw):
        super().__init__(parent)
        self.value = value
        self.minValue = minValue
        self.maxValue = maxValue

    def GetValue(self):
        return self.value

    def SetValue(self, v):
        self.value = int(v)


class Choice(Widget):
    def __init__(self, parent=None, choices=None, **kw):
        super().__init__(parent)
        self.choices = list(choices or [])
        self.selection = -1

    def GetItems(self):
        return list(self.choices)

    def GetStringSelection(self):
        if 0 <= self.selection < len(self.choices):
            return self.choices[self.selection]
        return ''

    def SetStringSelection(self, s):
        if s in self.choices:
            self.selection = self.choices.index(s)
            return True
        return False

    def SetSelection(self, i):
        self.selection = i

    def GetSelection(self):
        return self.selection


class ListBox(Choice):
    def __init__(self, parent=None, choices=None, **kw):
        super().__init__(parent, choices)
        self.min_size = None

    def Set(self, items):
        self.choices = [str(x) for x in items]
        if self.selection >= len(self.choices):
            self.selection = -1

    def GetCount(self):
        return len(self.choices)

    def SetMinSize(self, s):
        self.min_size = s


class _AdvPicker(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.value = ''

    def GetPath(self):
        return self.value

    def SetPath(self, p):
        self.value = str(p)


class DatePickerCtrl(_AdvPicker):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.value = DateTime()

    def GetValue(self):
        return self.value

    def SetValue(self, d):
        self.value = d


class TimePickerCtrl(_AdvPicker):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.value = DateTime()

    def GetValue(self):
        return self.value

    def SetValue(self, t):
        self.value = t


class FilePickerCtrl(_AdvPicker):
    pass


class DirPickerCtrl(_AdvPicker):
    pass


class ColourPickerCtrl(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.colour = Colour('#000000')

    def GetColour(self):
        return self.colour

    def SetColour(self, c):
        self.colour = c if isinstance(c, Colour) else Colour(str(c))


class Gauge(Widget):
    def __init__(self, parent=None, range=100, **kw):
        super().__init__(parent)
        self.range = range
        self.value = 0

    def SetValue(self, v):
        self.value = int(v)


class ListCtrl(Widget):
    def __init__(self, parent=None, style=0, **kw):
        super().__init__(parent)
        self.columns = []
        self.rows = []
        self.sel = -1
        self.min_size = None

    def ClearAll(self):
        self.columns = []
        self.rows = []
        self.sel = -1

    def InsertColumn(self, i, label):
        self.columns.insert(i, str(label))

    def SetColumnWidth(self, i, w):
        pass

    def SetItemState(self, i, state, mask):
        if 0 <= i < len(self.rows):
            self.sel = i

    def InsertItem(self, i, label):
        self.rows.append([str(label)])
        return len(self.rows) - 1

    def SetItem(self, i, col, label):
        if i < len(self.rows):
            while len(self.rows[i]) <= col:
                self.rows[i].append('')
            self.rows[i][col] = str(label)

    def GetItemCount(self):
        return len(self.rows)

    def GetFirstSelected(self):
        return self.sel

    def Select(self, i, on=True):
        self.sel = i if on else -1

    def SetMinSize(self, s):
        self.min_size = s


class TreeItem(Item):
    pass


class TreeCtrl(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.items = []
        self.root = None
        self.min_size = None

    def DeleteAllItems(self):
        self.items = []
        self.root = None

    def AddRoot(self, label):
        self.root = TreeItem(str(label))
        self.items.append(self.root)
        return self.root

    def AppendItem(self, parent, label):
        item = TreeItem(str(label), parent)
        parent.children.append(item)
        self.items.append(item)
        return item

    def ExpandAllChildren(self, item):
        self.expanded = True

    def GetItemText(self, item):
        return item.label

    def GetItemParent(self, item):
        return item.parent

    def SetMinSize(self, s):
        self.min_size = s


class StaticBitmap(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.bitmap = None

    def SetBitmap(self, bmp):
        self.bitmap = bmp


class Button(Widget):
    def __init__(self, parent=None, label='', **kw):
        super().__init__(parent)
        self.label = str(label)


class Notebook(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.pages = []

    def AddPage(self, page, title):
        self.pages.append((page, str(title)))

    def GetPageCount(self):
        return len(self.pages)

    def GetPage(self, idx):
        if 0 <= idx < len(self.pages):
            return self.pages[idx][0]
        return None

    def SetSelection(self, idx):
        if 0 <= idx < len(self.pages):
            self.sel = idx

    def GetSelection(self):
        return getattr(self, 'sel', 0)


class SplitterWindow(Widget):
    def __init__(self, parent=None, style=0, **kw):
        super().__init__(parent)
        self.client_size = Size(980, 680)
        self.sash = 0
        self.gravity = 0.0
        self.min_pane = 0
        self.split = None

    def SetSashPosition(self, pos):
        self.sash = pos

    def SetSashGravity(self, g):
        self.gravity = g

    def SetClientSize(self, size):
        self.client_size = size

    def GetClientSize(self):
        return getattr(self, 'client_size', Size(980, 680))

    def SetMinimumPaneSize(self, v):
        self.min_pane = v

    def SplitHorizontally(self, p1, p2):
        self.split = ('h', p1, p2)

    def SplitVertically(self, p1, p2):
        self.split = ('v', p1, p2)

    def Initialize(self, p1):
        self.split = ('none', p1, None)


class MenuBar:
    def __init__(self):
        self.menus = []

    def Append(self, menu, title):
        self.menus.append((menu, str(title)))


class Menu:
    def __init__(self):
        self.entries = []

    def Append(self, id, label):
        item = Item(str(label))
        self.entries.append((id, item))
        return item

    def AppendSeparator(self):
        self.entries.append((None, '-'))


class ToolBar(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.tools = []

    def AddTool(self, id, label, bitmap, bmp2=None, kind=None, short='',
                long=''):
        self.tools.append((id, str(label), bitmap))
        return (id, label)

    def Realize(self):
        pass


class ArtProvider:
    @staticmethod
    def GetBitmap(id_, client=None, size=None):
        return Bitmap('art:%s' % id_)


class App:
    def __init__(self, redirect=False, *a, **kw):
        _TheApp.instance = self
        self.pending = []
        self.exited = False
        self.initialized = self.OnInit()
        if not self.initialized:
            _TheApp.instance = None

    def OnInit(self):
        return True

    def MainLoop(self):
        self.running = True
        while self.pending and not self.exited:
            cb = self.pending.pop(0)
            cb()
        self.running = False

    def Exit(self):
        self.exited = True
        self.pending = []

    @staticmethod
    def GetApp():
        return _TheApp.instance

    @staticmethod
    def GetTopLevelWindows():
        return list(ALL_FRAMES)


def CallAfter(fn):
    if _TheApp.instance:
        _TheApp.instance.pending.append(fn)
    else:
        fn()


def NewIdRef():
    NewIdRef.counter += 1
    return NewIdRef.counter


NewIdRef.counter = 1000


class Dialog(Widget):
    def __init__(self, parent=None, title='', **kw):
        super().__init__(parent, title=title)
        self.modal_result = _next_dialog_result(5100)
        self.ended = False

    def ShowModal(self):
        self.shown_modal = True
        return self.modal_result

    def EndModal(self, r):
        self.ended = True
        self.modal_result = r

    def SetSizer(self, sizer):
        self.sizer = sizer

    def Destroy(self):
        self.destroyed = True
        if self in ALL_FRAMES:
            ALL_FRAMES.remove(self)
        self.fire(sys.modules['wx'].EVT_DESTROY)


class FileDialog:
    def __init__(self, parent=None, title='', defaultDir='', defaultFile='',
                 wildcard='', style=0, **kw):
        self.title = title
        self.result = _next_dialog_result(None)
        self.path = None

    def ShowModal(self):
        return self.result

    def GetPath(self):
        return self.path

    def Destroy(self):
        pass


class DirDialog(FileDialog):
    def __init__(self, parent=None, title='', defaultPath='', **kw):
        super().__init__(parent, title)
        self.defaultPath = defaultPath


class TextEntryDialog(FileDialog):
    def __init__(self, parent=None, message='', title='', value='', **kw):
        super().__init__(parent, title)
        self.value = value

    def GetValue(self):
        return self.value


class Font:
    def __init__(self, size=10, family=0, style=0, weight=0, underline=False,
                 face=''):
        self.size = size
        self.family = family
        self.face = face

    def IsOk(self):
        return True

    def GetFaceName(self):
        return self.face

    def GetPointSize(self):
        return self.size

    def SetPointSize(self, size):
        self.size = size

    def Bold(self):
        return self


class FontData:
    def __init__(self):
        self.initial = None

    def SetInitialFont(self, f):
        self.initial = f


FONTDIALOG_RESULTS = []    # queued (face, size) tuples; empty = cancelled


class FontDialog:
    def __init__(self, parent=None, data=None):
        self.data = data
        if FONTDIALOG_RESULTS:
            face, size = FONTDIALOG_RESULTS.pop(0)
            self.chosen = Font(size, face=face)
            self.result = 5100
        else:
            self.chosen = None
            self.result = 5101

    def ShowModal(self):
        return self.result

    def GetFontData(self):
        outer = self

        class FD:
            def GetChosenFont(self):
                return outer.chosen
        return FD()

    def Destroy(self):
        pass


class HtmlWindow(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.page = ''
        self.url = ''

    def SetPage(self, page, title=''):
        self.page = str(page)

    def LoadPage(self, url):
        self.url = str(url)


class WebView(Widget):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.page = ''
        self.url = ''

    @staticmethod
    def New(parent=None, url=''):
        return WebView(parent)

    def SetPage(self, page, title=''):
        self.page = str(page)

    def LoadURL(self, url):
        self.url = str(url)


class StyledTextCtrl(TextCtrl):
    def __init__(self, parent=None, **kw):
        super().__init__(parent)
        self.lexer = None
        self.styled = []
        self.styles = {}

    def SetLexer(self, l):
        self.lexer = l

    def StyleSetSpec(self, style, spec):
        self.styles[style] = spec

    def StyleSetBackground(self, style, colour):
        self.styles['bg' + str(style)] = (style, str(colour))

    def StyleSetForeground(self, style, colour):
        self.styles['fg' + str(style)] = (style, str(colour))

    def SetMarginType(self, m, t):
        pass

    def SetMarginWidth(self, m, w):
        pass

    def SetTabWidth(self, w):
        pass

    def SetIndentationGuides(self, g):
        pass

    def Colourise(self, a, b):
        self.colourised = True

    def StartStyling(self, pos):
        self.at = pos

    def SetStyling(self, length, style):
        self.styled.append((self.at, self.at + length, style))
        self.at += length

    def GotoLine(self, line):
        self.goto_line = line

    def SetSelection(self, a, b=None):
        self.sel_range = (a, b if b is not None else a)

    def PositionFromLine(self, l):
        return 0

    def LineFromPosition(self, p):
        return 0


def install():
    wx = types.ModuleType('wx')

    names = {
        # classes
        'App': App, 'Frame': Frame, 'Panel': Panel, 'Sizer': Sizer,
        'ScrolledWindow': ScrolledWindow,
        'Dialog': Dialog,
        'BoxSizer': Sizer, 'GridSizer': Sizer, 'StaticBoxSizer': StaticBoxSizer,
        'StaticText': StaticText, 'TextCtrl': TextCtrl, 'SpinCtrl': SpinCtrl,
        'CheckBox': CheckBox, 'Slider': Slider, 'Choice': Choice,
        'ListBox': ListBox, 'Button': Button, 'Notebook': Notebook,
        'SplitterWindow': SplitterWindow, 'Gauge': Gauge,
        'ListCtrl': ListCtrl, 'TreeCtrl': TreeCtrl, 'StaticBitmap': StaticBitmap,
        'Bitmap': Bitmap, 'Image': Image, 'Colour': Colour, 'Font': Font,
        'DateTime': DateTime, 'MenuBar': MenuBar, 'Menu': Menu,
        'ToolBar': ToolBar, 'ArtProvider': ArtProvider, 'FileDialog': FileDialog,
        'DirDialog': DirDialog, 'TextEntryDialog': TextEntryDialog,
        'DatePickerCtrl': DatePickerCtrl, 'TimePickerCtrl': TimePickerCtrl,
        'DatePickerCtrl': DatePickerCtrl, 'TimePickerCtrl': TimePickerCtrl,
        'StyledTextCtrl': StyledTextCtrl,
        'FilePickerCtrl': FilePickerCtrl, 'DirPickerCtrl': DirPickerCtrl,
        'ColourPickerCtrl': ColourPickerCtrl, 'Size': Size, 'Menu': Menu,
        'CallAfter': CallAfter, 'NewIdRef': NewIdRef, 'MessageBox': MessageBox,
        'GetApp': App.GetApp,
        'GetTopLevelWindows': App.GetTopLevelWindows,
    }
    for k, v in names.items():
        setattr(wx, k, v)

    # events
    for e in ('EVT_CLOSE', 'EVT_BUTTON', 'EVT_TOOL', 'EVT_MENU', 'EVT_TEXT',
              'EVT_TEXT_ENTER', 'EVT_KEY_DOWN', 'EVT_SPINCTRL', 'EVT_CHECKBOX',
              'EVT_SLIDER', 'EVT_CHOICE', 'EVT_LISTBOX', 'EVT_LIST_ITEM_SELECTED',
              'EVT_LIST_ITEM_DESELECTED', 'EVT_TREE_SEL_CHANGED',
              'EVT_FILEPICKER_CHANGED', 'EVT_DIRPICKER_CHANGED',
              'EVT_COLOURPICKER_CHANGED', 'EVT_PAINT', 'EVT_SIZE',
              'EVT_SPLITTER_SASH_POS_CHANGED', 'EVT_NOTEBOOK_PAGE_CHANGED',
              'EVT_DESTROY'):
        setattr(wx, e, MockEvent(e))

    # constants
    consts = {
        'VERTICAL': 1, 'HORIZONTAL': 2, 'EXPAND': 4, 'ALL': 8,
        'ALIGN_CENTER': 16, 'ALIGN_CENTRE': 16, 'ALIGN_RIGHT': 32,
        'LEFT': 64, 'TOP': 128, 'RIGHT': 256, 'BOTTOM': 512,
        'SUNKEN_BORDER': 1024,
        'SP_LIVE_UPDATE': 16, 'LC_REPORT': 32, 'LC_SINGLE_SEL': 2,
        'LIST_STATE_FOCUSED': 1, 'LIST_STATE_SELECTED': 2, 'TE_PASSWORD': 64,
        'TE_MULTILINE': 128, 'TB_HORIZONTAL': 256, 'TB_TEXT': 512,
        'TB_FLAT': 1024, 'SL_HORIZONTAL': 2048, 'SL_LABELS': 4096,
        'ITEM_NORMAL': 8192, 'BITMAP_TYPE_ANY': 16384,
        'IMAGE_QUALITY_HIGH': 32768, 'FD_OPEN': 1, 'FD_SAVE': 2,
        'FD_FILE_MUST_EXIST': 4, 'FD_OVERWRITE_PROMPT': 8,
        'OK': 5100, 'YES': 5103, 'NO': 5104, 'CANCEL': 5101,
        'ID_OK': 5100, 'ID_CANCEL': 5101, 'NOT_FOUND': -1,
        'ICON_WARNING': 100, 'ICON_INFORMATION': 200, 'ICON_ERROR': 300,
        'ICON_QUESTION': 400, 'YES_NO': 5, 'OK_CANCEL': 6,
        'WXK_DOWN': 308, 'NULLBITMAP': 'null', 'ART_INFORMATION': 'info',
        'ART_NORMAL_FILE': 'file', 'BLACK': Colour('#000000'),
        'FONTFAMILY_TELETYPE': 70, 'FONTSTYLE_NORMAL': 80,
        'FONTWEIGHT_NORMAL': 90, 'ART_NEW': 'art_new',
        'ART_FILE_OPEN': 'art_open', 'ART_FILE_SAVE': 'art_save',
        'ART_GO_FORWARD': 'art_go', 'ART_CROSS_MARK': 'art_x',
        'ART_CUT': 'art_cut', 'ART_COPY': 'art_copy',
        'ART_PASTE': 'art_paste', 'ART_FIND': 'art_find',
        'ART_DELETE': 'art_delete', 'ART_TOOLBAR': 'client',
    'ART_NORMAL_FILE2': 'f2',
    }
    for k, v in consts.items():
        setattr(wx, k, v)
    wx.NullBitmap = Bitmap('null')

    class WindowNamespace:
        @staticmethod
        def FindFocus():
            return FOCUSED[-1] if FOCUSED else None
    wx.Window = WindowNamespace
    wx.ART_TOOLBAR = 'client'

    wx.Font = Font
    wx.FontData = FontData
    wx.FontDialog = FontDialog

    stc = types.ModuleType('wx.stc')
    for k in ('STC_LEX_CONTAINER', 'STC_MARGIN_NUMBER', 'SC_IV_LOOKBOTH',
              'STC_INDENTGUID_LOOKBOTH'):
        setattr(stc, k, 1)
    for k in ('EVT_STC_STYLENEEDED', 'EVT_STC_CHANGE', 'EVT_STC_MODIFIED',
              'EVT_PAINT'):
        setattr(stc, k, MockEvent(k))
    stc.StyledTextCtrl = StyledTextCtrl

    html = types.ModuleType('wx.html')
    html.HtmlWindow = HtmlWindow

    html2 = types.ModuleType('wx.html2')
    html2.WebView = WebView

    adv = types.ModuleType('wx.adv')
    adv.DatePickerCtrl = DatePickerCtrl
    adv.TimePickerCtrl = TimePickerCtrl
    adv.EVT_DATE_CHANGED = MockEvent('EVT_DATE_CHANGED')
    adv.EVT_TIME_CHANGED = MockEvent('EVT_TIME_CHANGED')

    wx.adv = adv
    sys.modules['wx'] = wx
    sys.modules['wx.stc'] = stc
    sys.modules['wx.adv'] = adv
    sys.modules['wx.html'] = html
    sys.modules['wx.html2'] = html2
    wx.html = html
    wx.html2 = html2
    return wx
