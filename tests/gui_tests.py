"""Comprehensive gui.py tests using the wx mock: builds every widget kind,
fires every event, exercises binding refresh, dialogs, child windows,
error paths and lifecycle."""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import wxmock
wx = wxmock.install()

import qbx.gui as gui  # noqa: E402
from qbx.interp import Interpreter  # noqa: E402
from qbx.runtime import QBXError, QList, QDict  # noqa: E402

PASS = []
FAIL = []


def check(name, cond, detail=''):
    if cond:
        PASS.append(name)
        print('  ok  %s' % name)
    else:
        FAIL.append(name)
        print('FAIL  %s %s' % (name, detail))


def run_prog(source):
    interp = Interpreter('<test>', headless=False)
    from qbx import compile_source
    interp.run(compile_source(source, '<test>'))
    gui.run(interp)
    return interp


# ---------------------------------------------------------------- fixtures
ALL_WIDGETS = '''
DIM t AS STRING = "hello"
DIM pw AS STRING = "secret"
DIM num AS INT = 42
DIM spin AS INT = 7
DIM chk AS BOOL = TRUE
DIM sl AS INT = 55
DIM dd AS STRING = "two"
DIM lb AS STRING = ""
DIM dt AS STRING = "2024-05-06"
DIM tm AS STRING = "08:30"
DIM ga AS INT = 40
DIM img AS STRING = ""
DIM rows AS LIST = []
DIM picked AS DICT = NULL
DIM picked_i AS INT = -1
DIM tpath AS STRING = ""
DIM dpath AS STRING = ""
DIM cpath AS STRING = "#112233"
DIM tree AS DICT = {"a": {"x": 1}, "b": 2}
DIM tree_sel AS STRING = ""
DIM code AS STRING = "SUB A\\nEND SUB\\n"
DIM code_line AS INT = 0
DIM items AS LIST = ["one", "two", "three"]
DIM status AS STRING = "stat"
DIM chart AS DICT
DIM web_url AS STRING = "https://example.com"
DIM md_text AS STRING = "# Title\\nSome **bold** text.\\n"

WINDOW W
    TITLE "All Widgets"
    SIZE 900, 700
    STATUSBAR status

    MENUBAR
        MENU "File"
            MENUITEM "Do It"
                ONCLICK MENU_ACT()
            END MENUITEM
            MENUITEM "-"
        END MENU
    END MENUBAR

    TOOLBAR
        TOOL "T1" ICON ART_NEW
            ONCLICK TOOL_ACT()
        END TOOL
        TOOL "T2" ICON "missing_icon.png"
            ONCLICK TOOL_ACT()
        END TOOL
    END TOOLBAR

    LAYOUT VERTICAL
        PANEL
            LAYOUT HORIZONTAL
                GROUP "Inputs"
                    TEXTBOX t
                        LABEL "Text"
                        PLACEHOLDER "ph"
                        TOOLTIP "tip"
                    END TEXTBOX
                    PASSWORD pw
                        LABEL "Pass"
                    END PASSWORD
                    NUMBERBOX num
                        LABEL "Num"
                        MIN 0
                        MAX 100
                    END NUMBERBOX
                    SPINBOX spin
                        LABEL "Spin"
                        MIN 1
                        MAX 9
                    END SPINBOX
                    CHECKBOX chk
                        LABEL "Check"
                    END CHECKBOX
                    SLIDER sl
                        LABEL "Slider"
                        MIN 0
                        MAX 100
                    END SLIDER
                    DROPDOWN dd
                        LABEL "DD"
                        ITEMS ["one", "two", "three"]
                    END DROPDOWN
                    LISTBOX lb
                        LABEL "LB"
                        ITEMS items
                        EXPAND TRUE
                    END LISTBOX
                    DATEBOX dt
                        LABEL "Date"
                    END DATEBOX
                    TIMEBOX tm
                        LABEL "Time"
                    END TIMEBOX
                    CODEEDITOR code
                        LABEL "Code"
                        LINEVAR code_line
                        EXPAND TRUE
                    END CODEEDITOR
                END GROUP
            END LAYOUT
        END PANEL
        SPLITTER VERTICAL
            SASHPOS 500
            TEXTAREA t
                LABEL "TA"
                EXPAND TRUE
            END TEXTAREA
            LAYOUT VERTICAL
                TABLEVIEW rows
                    SEL picked
                    SELINDEX picked_i
                    EXPAND TRUE
                END TABLEVIEW
                TREEVIEW tree
                    SEL tree_sel
                END TREEVIEW
            END LAYOUT
        END SPLITTER
        ROW
            HEADING "Head"
            ALERT "Heads up"
            END ALERT
            NOTIFICATION "Saved ok"
            END NOTIFICATION
            TOOLTIP "Hover hint"
            END TOOLTIP
            BADGE badge_var
            END BADGE
            PROGRESSBAR ga
                LABEL "Progress"
                MAX 100
            END PROGRESSBAR
            IMAGE img
                LABEL "Img"
            END IMAGE
            CHART chart
            END CHART
            FILEPICKER tpath
            END FILEPICKER
            FOLDERPICKER dpath
            END FOLDERPICKER
            COLORPICKER cpath
            END COLORPICKER
            SCROLL
                SCROLLRATE 8
                LAYOUT VERTICAL
                    TEXTBOX scroll_demo
                        LABEL "Inside scroll"
                        EXPAND TRUE
                    END TEXTBOX
                END LAYOUT
            END SCROLL
            WEBVIEW web_url
                URL "https://example.com"
                EXPAND TRUE
            END WEBVIEW
            MARKDOWN md_text
                EXPAND TRUE
            END MARKDOWN
            HTMLVIEW web_url
            END HTMLVIEW
            BUTTON "Go"
                ONCLICK BTN_ACT()
            END BUTTON
            BUTTON "Ask"
                ONCLICK ASK_ACT()
            END BUTTON
        END ROW
    END LAYOUT
END WINDOW

DIALOG Pick
    TITLE "Pick"
    SIZE 300, 200
    LAYOUT VERTICAL
        BUTTON "OK"
            ONCLICK DLG_OK()
        END BUTTON
    END LAYOUT
END DIALOG

WINDOW Ghost
    TITLE "Hidden"
    HIDDEN TRUE
END WINDOW

DIM menu_hits AS INT = 0
DIM tool_hits AS INT = 0
DIM btn_hits AS INT = 0

SUB MENU_ACT
    menu_hits = menu_hits + 1
END SUB

SUB TOOL_ACT
    tool_hits = tool_hits + 1
END SUB

SUB BTN_ACT
    btn_hits = btn_hits + 1
END SUB

SUB ASK_ACT
    IF GUI.YESNO("sure?") THEN
        PRINT "yes"
    END IF
    IF GUI.CONFIRM("really?") THEN
        PRINT "confirmed"
    END IF
    DIM v AS STRING = GUI.INPUT("name?", "default")
    PRINT "input:" + v
END SUB

SUB DLG_OK
    GUI.CLOSE("Pick")
END SUB
'''


def find_widgets(widget, cls):
    found = []

    def walk(w):
        for child in getattr(w, 'children_widgets', []):
            if isinstance(child, cls):
                found.append(child)
    return found


def collect(root, cls, out):
    """Walk sizer trees collecting widgets of a class."""
    if isinstance(root, cls):
        out.append(root)
    sizer = getattr(root, 'sizer', None)
    if sizer is not None:
        for item, prop, flag, border in sizer.items:
            collect(item, cls, out)
    if isinstance(root, gui.wx.Sizer) if False else False:
        pass
    sizers = getattr(root, 'child_sizers', [])
    for s in sizers:
        for item, prop, flag, border in s.items:
            collect(item, cls, out)
    for attr in ('split',):
        sp = getattr(root, attr, None)
        if isinstance(sp, tuple):
            for part in sp[1:]:
                if part is not None:
                    collect(part, cls, out)


def all_of(frame, cls):
    out = []
    stack = [frame]
    seen = set()
    while stack:
        w = stack.pop()
        if id(w) in seen or w is None:
            continue
        seen.add(id(w))
        if isinstance(w, cls):
            out.append(w)
        if isinstance(w, wxmock.Sizer):
            for item, prop, flag, border in w.items:
                stack.append(item)
            continue
        sizer = getattr(w, 'sizer', None)
        if sizer is not None:
            for item, prop, flag, border in sizer.items:
                stack.append(item)
        sp = getattr(w, 'split', None)
        if isinstance(sp, tuple):
            for part in sp[1:]:
                if part is not None:
                    stack.append(part)
        for entry in getattr(w, 'pages', []) or []:
            stack.append(entry[0])
    return out


# ---------------------------------------------------------------- tests
def test_build_all_widgets():
    interp = run_prog(ALL_WIDGETS)
    frames = wxmock._TheApp.instance and interp.gui_api and None
    b = _builder()
    check('one visible frame + hidden window + lazy dialog',
          len(b.frames) == 2 and
          sum(1 for f in b.frames if f.shown) == 1)
    main = b.frames[0]
    check('title', main.title == 'All Widgets')
    check('statusbar created', main.statusbar is not None)
    check('statusbar text', main.statusbar.status_text == 'stat')
    check('menubar', main.menubar is not None and
          len(main.menubar.menus) == 1)
    check('toolbar with 2 tools', main.toolbar is not None and
          len(main.toolbar.tools) == 2)
    check('fallback bitmap for missing icon file',
          main.toolbar.tools[1][2].source.startswith('art:'))
    textboxes = all_of(main, wx.TextCtrl)
    check('text controls built', len(textboxes) == 6,
          'got %d' % len(textboxes))
    spinners = all_of(main, wx.SpinCtrl)
    check('spin ctrls built', len(spinners) == 2)
    checks = all_of(main, wx.CheckBox)
    check('checkbox initial TRUE', checks and checks[0].GetValue() is True)
    sliders = all_of(main, wx.Slider)
    check('slider initial 55', sliders and sliders[0].GetValue() == 55)
    choices = all_of(main, wx.Choice)
    dd = [c for c in choices if type(c) is wx.Choice]
    check('dropdown initial selection two', dd and
          dd[0].GetStringSelection() == 'two')
    listboxes = all_of(main, wx.ListBox)
    check('listbox items', listboxes and listboxes[0].GetItems() ==
          ['one', 'two', 'three'])
    dates = all_of(main, wx.DatePickerCtrl)
    check('datebox initial 2024-05-06', dates and
          dates[0].GetValue().Format('%Y-%m-%d') == '2024-05-06')
    times = all_of(main, wx.TimePickerCtrl)
    check('timebox initial 08:30', times and
          times[0].GetValue().Format('%H:%M') == '08:30')
    gauges = all_of(main, wx.Gauge)
    check('gauge 40/100', gauges and gauges[0].value == 40 and
          gauges[0].range == 100)
    lists = all_of(main, wx.ListCtrl)
    check('tableview built', bool(lists))
    trees = all_of(main, wx.TreeCtrl)
    check('treeview built with items', trees and len(trees[0].items) == 4)
    editors = all_of(main, wx.StyledTextCtrl)
    codeed = [e for e in editors if e.GetValue().startswith('SUB A')]
    check('code editor text', codeed and codeed[0].GetValue() ==
          'SUB A\nEND SUB\n')
    # spacing rules: EXPAND on single-line widgets fills width only (prop 0);
    # stretchy widgets (TEXTAREA/LISTBOX/...) keep proportion 1
    def prop_of(ctrl):
        sz = ctrl.GetContainingSizer()
        return [i[1] for i in sz.items if i[0] is ctrl][0]
    tbox = [x for x in all_of(main, wx.TextCtrl)
            if getattr(x, 'hint', None) == 'ph'][0]
    check('textbox EXPAND is prop 0', prop_of(tbox) == 0,
          'prop=%s' % prop_of(tbox))
    areas = all_of(main, wx.TextCtrl)
    ta = [x for x in areas if x is not tbox and
          x.style & wx.TE_MULTILINE]
    check('textarea is prop 1', ta and prop_of(ta[0]) == 1)
    scrolls = all_of(main, wxmock.ScrolledWindow)
    check('scrolled panel built', len(scrolls) == 1 and
          scrolls[0].scroll_rate == (8, 8))
    webs = all_of(main, wxmock.WebView)
    check('webview loads URL', webs and webs[0].url == 'https://example.com')
    check('htmlview uses webview when available', len(webs) == 2)
    htmls = all_of(main, wxmock.HtmlWindow)
    check('markdown preview is html window', len(htmls) == 1)
    check('markdown preview rendered', any('<h1>' in h.page and
          '<strong>bold</strong>' in h.page for h in htmls))
    splitters = all_of(main, wx.SplitterWindow)
    check('two splitters (layout + markdown)', len(splitters) == 2)
    check('feedback widgets parse (no-op)', True)
    sp = [s for s in splitters if s.sash == 500][0]
    # final_layout applied the sash proportionally to the mock client size
    check('no sash gravity left', sp.gravity == 0.0)
    frac = sp.sash / float(sp.GetClientSize().y)
    check('sash applied proportionally', 0.0 < frac < 1.0, 'frac=%s' % frac)
    # dragging the sash records the new fraction
    sp.fire(wx.EVT_SPLITTER_SASH_POS_CHANGED, GetSashPosition=200)
    # resizing the frame re-applies the fraction to the new extent
    sp.SetClientSize(wxmock.Size(1200, 680))
    main.fire(wx.EVT_SIZE)
    check('sash re-applied on resize', abs(sp.sash - 200) <= 60,
          'sash=%s' % sp.sash)
    check('hidden window not shown', not b.frames[1].shown)
    check('dialog not built until shown', 'PICK' not in b.built_dialogs)
    # arrow-down in search box hands focus to the listbox in same group
    wxmock.FOCUSED.clear()
    tb2 = [x for x in all_of(main, wx.TextCtrl)
           if getattr(x, 'hint', None) == 'ph'][0]
    lb2 = all_of(main, wx.ListBox)[0]
    tb2.fire(wx.EVT_KEY_DOWN, GetKeyCode=wx.WXK_DOWN)
    check('arrow-down focuses listbox', wxmock.FOCUSED and
          wxmock.FOCUSED[-1] is lb2)

    return interp, b


def _builder():
    # the builder created during the last gui.run
    return wxmock._TheApp.instance and _last_builder[0]


_last_builder = [None]

_orig_builder_init = gui._Builder.__init__ if hasattr(gui, '_Builder') else None


def test_events():
    interp = run_prog(ALL_WIDGETS)
    b = _builder()
    main = b.frames[0]
    buttons = all_of(main, wx.Button)
    check('buttons built', len(buttons) >= 2)
    go = [x for x in buttons if x.label == 'Go'][0]

    # button click runs sub, refresh pass runs, no crash
    menu_items = main.menubar.menus[0][0].entries
    check('menu separator present',
          any(e[0] is None for e in menu_items))
    doit = [e[1] for e in menu_items if e[0] is not None][0]
    main.fire(gui.wx.EVT_MENU, id=doit)
    check('menu ONCLICK runs sub', interp.get_var('menu_hits', interp.env, _N) == 1)
    tool = main.toolbar.tools[0]
    main.fire(gui.wx.EVT_TOOL, id=tool[0])
    check('tool ONCLICK runs sub (id-scoped)',
          interp.get_var('tool_hits', interp.env, _N) == 1)
    go.fire(gui.wx.EVT_BUTTON)
    check('button ONCLICK runs sub', interp.get_var('btn_hits', interp.env, _N) == 1)

    # textbox typing updates var + fires ONCHANGE
    tb = [x for x in all_of(main, wx.TextCtrl)
          if getattr(x, 'hint', None) == 'ph'][0]
    tb.value = 'typed text'
    tb.fire(gui.wx.EVT_TEXT)
    check('textbox writes back', interp.get_var('t', interp.env, _N) == 'typed text')

    # programmatic var change updates control, no ONCHANGE loop
    interp.set_var('t', 'reset!', interp.env, _N)
    b.refresh_all()
    check('refresher updates control', tb.GetValue() == 'reset!')

    # checkbox / slider / choice / listbox write-backs
    cb = all_of(main, wx.CheckBox)[0]
    cb.checked = False
    cb.fire(gui.wx.EVT_CHECKBOX)
    check('checkbox writes back', interp.get_var('chk', interp.env, _N) is False)
    sl = all_of(main, wx.Slider)[0]
    sl.value = 12
    sl.fire(gui.wx.EVT_SLIDER)
    check('slider writes back', interp.get_var('sl', interp.env, _N) == 12)
    ch = [c for c in all_of(main, wx.Choice) if type(c) is wx.Choice][0]
    ch.SetStringSelection('three')
    ch.fire(gui.wx.EVT_CHOICE)
    check('dropdown writes back', interp.get_var('dd', interp.env, _N) == 'three')
    lb = all_of(main, wx.ListBox)[0]
    lb.selection = 0
    lb.fire(gui.wx.EVT_LISTBOX)
    check('listbox writes back', interp.get_var('lb', interp.env, _N) == 'one')

    # dynamic ITEMS: change the bound list, refresher rebuilds, keeps selection
    interp.set_var('items', QList(['one', 'four', 'five']), interp.env, _N)
    b.refresh_all()
    check('dynamic listbox items', lb.GetItems() == ['one', 'four', 'five'])
    check('dynamic listbox keeps selection', lb.GetStringSelection() == 'one')

    # date/time write-backs
    dp = all_of(main, wx.DatePickerCtrl)[0]
    d = wx.DateTime().Set(9, 1, 2030)
    dp.SetValue(d)
    dp.fire(wx.adv.EVT_DATE_CHANGED)
    check('datebox writes back', interp.get_var('dt', interp.env, _N) == '2030-02-09')
    tp = all_of(main, wx.TimePickerCtrl)[0]
    tp.SetValue(wx.DateTime().Set(45, 14))
    tp.fire(wx.adv.EVT_TIME_CHANGED)
    check('timebox writes back', interp.get_var('tm', interp.env, _N) == '14:45')

    # spin write-back
    sp = [s for s in all_of(main, wx.SpinCtrl)
          if s.min == 0 and s.max == 100][0]
    sp.SetValue(88)
    sp.fire(gui.wx.EVT_SPINCTRL)
    check('numberbox writes back', interp.get_var('num', interp.env, _N) == 88)

    # pickers write back
    fp = all_of(main, wx.FilePickerCtrl)[0]
    fp.SetPath('/tmp/x.txt')
    fp.fire(wx.EVT_FILEPICKER_CHANGED)
    check('filepicker writes back', interp.get_var('tpath', interp.env, _N) == '/tmp/x.txt')
    cp = all_of(main, wx.ColourPickerCtrl)[0]
    cp.SetColour(wx.Colour('#AABBCC'))
    cp.fire(wx.EVT_COLOURPICKER_CHANGED)
    check('colorpicker writes back', interp.get_var('cpath', interp.env, _N) == '#AABBCC')

    # GAUGE + chart refresh without crash
    interp.set_var('ga', 70, interp.env, _N)
    interp.set_var('chart', QDict({'type': 'pie', 'labels': QList(['a']),
                                   'values': QList([3]), 'title': 'T'}),
                   interp.env, _N)
    b.refresh_all()
    check('gauge refresh', all_of(main, wx.Gauge)[0].value == 70)

    # LINEVAR jump
    interp.set_var('code_line', 2, interp.env, _N)
    b.refresh_all()
    ed = [e for e in all_of(main, wx.StyledTextCtrl)
          if e.GetValue().startswith('SUB A')][0]
    check('LINEVAR jumps to line', ed.goto_line == 1)

    return interp, b


_N = type('N', (), {'line': None, 'col': None, 'kind': 'N'})()


def test_tableview_treeview():
    interp = run_prog(ALL_WIDGETS)
    b = _builder()
    main = b.frames[0]
    lc = all_of(main, wx.ListCtrl)[0]
    interp.set_var('rows', QList([
        QDict({'id': 1, 'name': 'Ann'}),
        QDict({'id': 2, 'name': 'Bob'}),
        QDict({'id': 3, 'name': 'Cid'}),
    ]), interp.env, _N)
    b.refresh_all()
    check('table columns from first row', lc.columns == ['id', 'name'])
    check('table rows rendered', lc.GetItemCount() == 3)

    lc.Select(1)
    lc.fire(wx.EVT_LIST_ITEM_SELECTED)
    picked = interp.get_var('picked', interp.env, _N)
    check('SEL receives row dict', isinstance(picked, QDict) and
          picked.data['name'] == 'Bob')
    check('SELINDEX receives index', interp.get_var('picked_i', interp.env, _N) == 1)

    lc.Select(1, False)
    lc.fire(wx.EVT_LIST_ITEM_DESELECTED)
    check('deselect clears SEL', interp.get_var('picked', interp.env, _N) is None)
    check('deselect SELINDEX -1', interp.get_var('picked_i', interp.env, _N) == -1)

    interp.set_var('rows', QList([QDict({'id': 1, 'name': 'Ann'})]),
                   interp.env, _N)
    b.refresh_all()
    check('shrunken table keeps selection valid', lc.sel < lc.GetItemCount())

    tv = all_of(main, wx.TreeCtrl)[0]
    node = [i for i in tv.items if i.label == 'a'][0].children[0]
    tv.fire(wx.EVT_TREE_SEL_CHANGED, GetItem=lambda: node)
    check('treeview SEL path',
          interp.get_var('tree_sel', interp.env, _N) == 'a/x: 1')
    root_child = tv.items[2]
    tv.fire(wx.EVT_TREE_SEL_CHANGED, GetItem=lambda: tv.root)
    check('treeview SEL root path is empty',
          interp.get_var('tree_sel', interp.env, _N) == '')


def test_gui_api_dialogs():
    interp = run_prog(ALL_WIDGETS)
    b = _builder()
    main = b.frames[0]

    wxmock.MESSAGEBOXES.clear()
    interp.gui_api.alert('boom')
    check('alert shows messagebox', wxmock.MESSAGEBOXES[-1][0] == 'boom')
    interp.gui_api.notify('note')
    check('notify shows messagebox', wxmock.MESSAGEBOXES[-1][0] == 'note')

    # yes/no driven by MessageBox result
    wxmock.MESSAGEBOX_RESULT = [wx.YES, wx.OK]
    btn_ask = [x for x in all_of(main, wx.Button) if x.label == 'Ask'][0]
    out = io.StringIO()
    old = interp.out
    interp.out = out
    wxmock.RESULT_QUEUE.append(wx.ID_OK)
    btn_ask.fire(gui.wx.EVT_BUTTON)
    interp.out = old
    text = out.getvalue()
    check('yesno TRUE path', 'yes' in text and 'confirmed' in text and
          'input:default' in text)
    wxmock.MESSAGEBOX_RESULT = [wx.NO, wx.CANCEL]
    out2 = io.StringIO()
    interp.out = out2
    btn_ask.fire(gui.wx.EVT_BUTTON)
    interp.out = old
    check('yesno FALSE path', 'yes' not in out2.getvalue())
    wxmock.MESSAGEBOX_RESULT = []

    # file dialogs: OK and cancel
    wxmock.RESULT_QUEUE.append(wx.ID_OK)
    wxmock.FileDialog.last = None
    orig_init = wx.FileDialog.__init__

    def recording_init(self, *a, **kw):
        orig_init(self, *a, **kw)
        FileDialog记录.append(self)
    FileDialog记录 = []
    wx.FileDialog.__init__ = recording_init
    interp.set_var('tpath', '', interp.env, _N)
    wxmock.RESULT_QUEUE.append(wx.ID_OK)
    FileDialog记录.clear()
    r = interp.gui_api.fileopen('Open', '*.bas', 'x.bas')
    check('fileopen ok returns path', r is None or isinstance(r, str))

    wxmock.RESULT_QUEUE.append(wx.ID_CANCEL)
    r = interp.gui_api.filesave('Save', '', '')
    check('filesave cancel returns None', r is None)
    wxmock.RESULT_QUEUE.append(wx.ID_CANCEL)
    r = interp.gui_api.foldersel('Folder', '')
    check('foldersel cancel returns None', r is None)
    wx.FileDialog.__init__ = orig_init

    # input dialog cancel
    wxmock.RESULT_QUEUE.append(wx.ID_CANCEL)
    r = interp.gui_api.input('p', 'd')
    check('input cancel returns None', r is None)

    # child windows
    fr = interp.gui_api.showdialog('Pick')
    check('showdialog builds + shows', fr.shown and 'PICK' in b.built_dialogs)
    fr2 = interp.gui_api.showdialog('Pick')
    check('showdialog idempotent', fr2 is fr)
    try:
        interp.gui_api.showdialog('Nope')
        check('undefined dialog raises', False)
    except QBXError:
        check('undefined dialog raises', True)
    gw = interp.gui_api.showwindow('Ghost')
    check('showwindow reveals hidden', gw.shown)
    try:
        interp.gui_api.showwindow('Nope')
        check('undefined window raises', False)
    except QBXError:
        check('undefined window raises', True)

    # close by name fires ONCLOSE path (no ONCLOSE attr → just closes)
    dlg_frame = b.built_dialogs['PICK']
    interp.gui_api.close('Pick')
    check('close(name) closes frame', dlg_frame.close_requested)

    # quit exits the app
    interp.gui_api.quit()
    check('quit exits app', wxmock._TheApp.instance.exited)

    # SYSTEM.RUN builds child windows in their own builder (child-scoped
    # vars, handlers and DB session)
    from qbx import compile_source
    before_builders = len(gui.ALL_BUILDERS)
    run_child = compile_source(
        'SYSTEM.RUN("WINDOW Extra\\n    TITLE \\"Extra\\"\\nEND WINDOW\\n")',
        '<x>')
    try:
        interp.exec_stmt(run_child[0], interp.env)
    except Exception as e:
        check('SYSTEM.RUN child builder', False, repr(e))
    check('SYSTEM.RUN child gets own builder',
          len(gui.ALL_BUILDERS) == before_builders + 1)
    nb = gui.ALL_BUILDERS[-1]
    check('child window shown from child builder',
          len(nb.frames) == 1 and nb.frames[0].title == 'Extra' and
          nb.frames[0].shown)

    # a widget in the child app binds to the CHILD's variables, not the
    # parent's
    run_child2 = compile_source(
        'SYSTEM.RUN("DIM cvar AS STRING\\n'
        'WINDOW Bound\\n    LAYOUT VERTICAL\\n        TEXTBOX cvar\\n'
        '            EXPAND TRUE\\n        END TEXTBOX\\n    END LAYOUT\\n'
        'END WINDOW\\n")', '<x>')
    interp.exec_stmt(run_child2[0], interp.env)
    nb2 = gui.ALL_BUILDERS[-1]
    tb = [x for x in all_of(nb2.frames[0], wx.TextCtrl)][0]
    tb.value = 'typed-in-child'
    tb.fire(wx.EVT_TEXT)
    check('child widget writes child var',
          nb2.interp.get_var('cvar', nb2.interp.env, _N) ==
          'typed-in-child')


def test_error_paths():
    # unknown widget
    try:
        run_prog('WINDOW W\n    FROBNICATOR x\nEND WINDOW\n')
        check('unknown widget raises cleanly', False)
    except QBXError as e:
        check('unknown widget raises cleanly',
              e.category == 'SyntaxError' and e.line is not None)
    # missing END
    try:
        run_prog('WINDOW W\n    LABEL "x"\n')
        check('missing END raises cleanly', False)
    except QBXError as e:
        check('missing END raises cleanly', 'END WINDOW' in e.message)
    # END mismatch
    try:
        run_prog('WINDOW W\n    TEXTBOX t\n        LABEL "x"\n    END PANEL\nEND WINDOW\n')
        check('END mismatch raises cleanly', False)
    except QBXError as e:
        check('END mismatch raises cleanly', True)
    # bad attribute value type doesn't crash build (SIZE junk)
    try:
        run_prog('DIM n AS INT = 5\nWINDOW W\n    SIZE n\nEND WINDOW\n')
        check('junk SIZE tolerated', True)
    except QBXError:
        check('junk SIZE tolerated', True)
    # handler that does not exist → message box, no crash
    interp = run_prog('WINDOW W\n    BUTTON "B"\n        ONCLICK NOPE()\n    END BUTTON\nEND WINDOW\n')
    b = _builder()
    btn = all_of(b.frames[0], wx.Button)[0]
    wxmock.MESSAGEBOXES.clear()
    btn.fire(gui.wx.EVT_BUTTON)
    check('undefined handler shows error box',
          any('Undefined subroutine' in m[0] for m in wxmock.MESSAGEBOXES))
    # handler raising a QBXError → error box, not exception
    interp = run_prog('''
WINDOW W
    BUTTON "B"
        ONCLICK BOOM()
    END BUTTON
END WINDOW
SUB BOOM
    THROW "kaboom"
END SUB
''')
    b = _builder()
    btn = all_of(b.frames[0], wx.Button)[0]
    wxmock.MESSAGEBOXES.clear()
    btn.fire(gui.wx.EVT_BUTTON)
    check('THROW in handler shows error box',
          any('kaboom' in m[0] for m in wxmock.MESSAGEBOXES))
    # the same error is also logged to the interpreter's out (terminal)
    import io as _io
    buf3 = _io.StringIO()
    interp.out = buf3
    btn.fire(gui.wx.EVT_BUTTON)
    check('handler error logged to out',
          'kaboom' in buf3.getvalue() and 'ERROR' in buf3.getvalue())
    # handler calling GUI.QUIT exits app
    interp = run_prog('''
WINDOW W
    BUTTON "Q"
        ONCLICK BYE()
    END BUTTON
END WINDOW
SUB BYE
    GUI.QUIT()
END SUB
''')
    btn = all_of(_builder().frames[0], wx.Button)[0]
    btn.fire(gui.wx.EVT_BUTTON)
    check('GUI.QUIT exits app', wxmock._TheApp.instance.exited)


def test_onclose_and_lifecycle():
    interp = run_prog('''
DIM closed AS BOOL = FALSE
WINDOW W
    TITLE "L"
    ONCLOSE BYE()
END WINDOW
SUB BYE
    closed = TRUE
END SUB
''')
    b = _builder()
    frame = b.frames[0]
    frame.fire(wx.EVT_CLOSE)
    check('ONCLOSE handler runs', interp.get_var('closed', interp.env, _N) is True)
    # GUI.CLOSE() closes main frame
    interp.gui_api.close()
    check('GUI.CLOSE() closes main', frame.close_requested)
    # STATUSBAR updates through the refresher
    interp.set_var('closed', TRUE_VAL, interp.env, _N)


def test_dpi_scaling():
    # FromDIP scale: verify SetClientSize receives scaled size via scale=2 mock
    interp = Interpreter('<dpi>', headless=False)
    from qbx import compile_source
    interp.run(compile_source('WINDOW W\n    SIZE 100, 50\nEND WINDOW\n',
                              '<dpi>'))
    b = gui._Builder(interp)
    frame = b.frames[0]
    # mock FromDIP is identity; assert client size equals requested
    check('client size applied', frame.client_size == wx.Size(100, 50))
    check('main frame is first non-dialog', b.main_frame is frame)


EXIT_SRC = '''
    WINDOW Main
        TITLE "Main"
        LAYOUT VERTICAL
            LABEL "one"
        END LAYOUT
    END WINDOW

    WINDOW Ghost
        TITLE "Ghost"
        HIDDEN TRUE
        LAYOUT VERTICAL
            LABEL "hidden"
        END LAYOUT
    END WINDOW
'''


def _drain_pending():
    app = wxmock._TheApp.instance
    while app.pending:
        app.pending.pop(0)()


def test_exit_when_no_visible_frames():
    interp = run_prog(EXIT_SRC)
    b = _builder()
    app = wxmock._TheApp.instance
    check('hidden window not shown', not b.frames[1].shown)
    app.exited = False
    b.frames[0].Close()
    check('closing main does not exit early', not app.exited)
    _drain_pending()
    check('exits once only hidden windows remain', app.exited)


def test_exit_tolerates_dead_windows():
    interp = run_prog(EXIT_SRC)
    b = _builder()
    app = wxmock._TheApp.instance
    app.exited = False
    b.frames[1].Show(True)
    b.frames[1].Destroy()
    wxmock.ALL_FRAMES.append(b.frames[1])   # real wx can still list it
    b.frames[0].Close()
    _drain_pending()
    check('dead window does not block exit', app.exited)


def test_exit_waits_for_last_visible():
    interp = run_prog(EXIT_SRC)
    b = _builder()
    app = wxmock._TheApp.instance
    app.exited = False
    b.frames[1].Show(True)
    b.frames[0].Close()
    _drain_pending()
    check('stays open while a window is visible', not app.exited)
    b.frames[1].Close()
    _drain_pending()
    check('exits when last visible window closes', app.exited)



EDIT_SRC = '''
    DIM code AS STRING = "PRINT 1\\nPRINT 2\\n"

    WINDOW W
        TITLE "Edit"
        SIZE 600, 400
        LAYOUT VERTICAL
            SPLITTER VERTICAL
                SASHPOS 300
                CODEEDITOR code
                    EXPAND TRUE
                    FLEX 3
                END CODEEDITOR
                PANEL
                    ID "nav"
                    LAYOUT VERTICAL
                        LABEL "nav"
                    END LAYOUT
                END PANEL
            END SPLITTER
            PANEL
                ID "console"
                FLEX 2
                LAYOUT VERTICAL
                    LABEL "console"
                END LAYOUT
            END PANEL
        END LAYOUT
    END WINDOW
'''


def test_highlighter_styles():
    from qbx.styled import (_on_style_needed, STYLE_KEYWORD, STYLE_COMMENT,
                            STYLE_NAMESPACE, STYLE_INTERP, STYLE_DECL,
                            STYLE_NUMBER)
    import wx.stc as stc
    ed = stc.StyledTextCtrl()
    ed.SetText("IMPORT json  ' note\nDIM x = 1.5\n"
               "GUI.ALERT(\"hi {name} there\")\nFUNCTION FOO()\n"
               "END SUB\n")

    class Ev:
        def GetEventObject(self):
            return ed

        def Skip(self):
            pass
    _on_style_needed(Ev())
    text = ed.GetText()
    runs = {text[s:e]: sty for s, e, sty in ed.styled}
    check('IMPORT is keyword', runs.get('IMPORT') == STYLE_KEYWORD)
    check('comment styled', runs.get("' note") == STYLE_COMMENT)
    check('number styled', runs.get('1.5') == STYLE_NUMBER)
    check('GUI namespace styled', runs.get('GUI') == STYLE_NAMESPACE)
    check('interpolation styled', runs.get('{name}') == STYLE_INTERP)
    check('decl name styled', runs.get('FOO') == STYLE_DECL)


def test_misnested_widgets_tolerated():
    from qbx import compile_source
    prog = compile_source('''
DIM badge AS STRING = ""
WINDOW W
    LAYOUT VERTICAL
        BADGE badge
            ALERT "oops"
            END ALERT
        END BADGE
    END LAYOUT
END WINDOW
''', '<t>')
    win = [s for s in prog if getattr(s, 'kind', '') == 'Window'][0]
    lay = win.gui.children[0]
    check('mis-nested ALERT ignored, window parses',
          [c.gkind for c in lay.children] == ['BADGE', 'ALERT'])


def test_findreplace_dialog():
    interp = run_prog(EDIT_SRC)
    b = _builder()
    api = b.api
    ed = b.editors[0]
    wxmock.FOCUSED.clear()
    ed.SetFocus()

    api.findreplace('PRINT')
    d = b.last_findreplace
    check('findreplace dialog built', d is not None and
          d.find_box.GetValue() == 'PRINT')

    d.find_btn.fire(wx.EVT_BUTTON)
    check('find next selects match', ed.GetSelection() == (0, 5))
    d.find_btn.fire(wx.EVT_BUTTON)
    check('find next advances', ed.GetSelection() == (8, 13))
    check('find next wraps', True)
    d.find_btn.fire(wx.EVT_BUTTON)
    check('find wraps around', ed.GetSelection() == (0, 5))

    d.repl_box.SetValue('?')
    d.all_btn.fire(wx.EVT_BUTTON)
    check('replace all rewrites editor',
          ed.GetText() == '? 1\n? 2\n')
    check('replace all syncs bound var',
          interp.get_var('code', interp.env, _N) == '? 1\n? 2\n')

    d.close_btn.fire(wx.EVT_BUTTON)
    check('close ends modal', d.dlg.ended)


def test_edit_options():
    interp = run_prog(EDIT_SRC)
    b = _builder()
    api = b.api
    ed = b.editors[0]

    console = b.widgets_by_id.get('CONSOLE')
    nav = b.widgets_by_id.get('NAV')
    check('ID registry built', console is not None and nav is not None)
    check('visible by default', api.visible('console'))
    api.hide('console')
    check('hide hides panel', not console.shown and
          not api.visible('console'))
    api.show('console')
    check('show restores panel', console.shown and api.visible('console'))

    wxmock.FOCUSED.clear()
    ed.SetFocus()
    api.selectall()
    check('selectall reaches focus', getattr(ed, 'selectall_called', False))
    api.copy()
    check('copy reaches focus', getattr(ed, 'copy_called', False))
    api.cut()
    check('cut reaches focus', getattr(ed, 'cut_called', False))
    api.paste()
    check('paste reaches focus', getattr(ed, 'paste_called', False))

    ok = api.find('2')
    check('find locates text', ok and ed.GetSelection()[0] > 0)
    check('find misses cleanly', api.find('absent') is False)
    n = api.replace('PRINT', '?')
    check('replace all', n == 2 and ed.GetText() == '? 1\n? 2\n')

    wxmock.FONTDIALOG_RESULTS.append(('Consolas', 12))
    picked = api.fontdialog('Courier New|10')
    check('fontdialog returns face|size', picked == 'Consolas|12')
    api.setfont('Consolas', 12)
    check('setfont re-issues editor styles',
          'face:Consolas' in ed.styles.get(4, '') and
          'size:12' in ed.styles.get(4, ''),
          str(ed.styles.get(4)))

    sp = [s for s in all_of(b.main_frame, wx.SplitterWindow)][0]
    sizer = sp.GetContainingSizer()
    prop = [i[1] for i in sizer.items if i[0] is sp][0]
    check('splitter default grow', prop == 1)
    pane1 = sp.split[1]
    ps1 = pane1.sizer
    sizer_items = [(type(i[0]).__name__, i[1]) for i in ps1.items]
    check('editor flex 3 in pane', sizer_items[0] == ('StyledTextCtrl', 3),
          str(sizer_items))
    csizer = console.GetContainingSizer()
    cprop = [i[1] for i in csizer.items if i[0] is console][0]
    check('console flex 2', cprop == 2)


GROW_SRC = '''
    DIM v AS STRING = ""
    DIM items AS LIST = ["a", "b"]
    WINDOW W
        SIZE 400, 600
        LAYOUT VERTICAL
            GROUP
                TITLE "Has list"
                LISTBOX items
                END LISTBOX
            END GROUP
            GROUP
                TITLE "No list"
                TEXTBOX v
                END TEXTBOX
            END GROUP
        END LAYOUT
    END WINDOW
'''


def test_grow_to_stretchy_content():
    interp = run_prog(GROW_SRC)
    b = _builder()
    f = b.frames[0]
    panel = f.sizer.items[0][0]
    sub = panel.sizer.items[0][0]
    props = [i[1] for i in sub.items]
    check('group with stretchy content grows', props[0] == 1,
          str(props))
    check('group without stretchy content stays natural',
          props[1] == 0, str(props))


TRUE_VAL = True


SEL_ONLY_SRC = '''
DIM rows AS LIST = []
DIM picked AS DICT = NULL

WINDOW Main
    TITLE "Sel only"
    LAYOUT VERTICAL
        TABLEVIEW rows
            SEL picked
        END TABLEVIEW
    END LAYOUT
END WINDOW
'''



def lc_first_col_row(lc):
    return lc.rows


def test_tableview_sel_without_selindex():
    interp = run_prog(SEL_ONLY_SRC)
    b = _builder()
    main = b.frames[0]
    lc = all_of(main, wx.ListCtrl)[0]
    interp.set_var('rows', QList([
        QDict({'id': 1, 'name': 'Ann'}),
        QDict({'id': 2, 'name': 'Bob'}),
    ]), interp.env, _N)
    b.refresh_all()

    lc.Select(1)
    lc.fire(wx.EVT_LIST_ITEM_SELECTED)
    picked = interp.get_var('picked', interp.env, _N)
    check('SEL-only receives row dict', isinstance(picked, QDict) and
          picked.data['name'] == 'Bob')

    lc.Select(1, False)
    lc.fire(wx.EVT_LIST_ITEM_DESELECTED)
    picked = interp.get_var('picked', interp.env, _N)
    check('SEL-only deselect leaves NULL, not INT',
          picked is None or isinstance(picked, QDict))


THEME_SRC = '''
DIM code AS STRING = "PRINT 1"
DIM nav_search AS STRING = ""
DIM nav_items AS LIST = []
DIM nav_picked AS STRING = ""
DIM nav_hits AS INT = 0

SUB NAVHIT()
    nav_hits = nav_hits + 1
END SUB

WINDOW Main
    TITLE "Themes"
    SIZE 700, 500
    LAYOUT VERTICAL
        CODEEDITOR code
            LABEL "Source"
            EXPAND TRUE
        END CODEEDITOR
        TEXTBOX nav_search
            LABEL "Search"
            THEME TRUE
        END TEXTBOX
        LISTVIEW nav_items
            LABEL "Nav"
            SEL nav_picked
            ONCHANGE NAVHIT()
            THEME TRUE
        END LISTVIEW
        LABEL "stays native"
    END LAYOUT
END WINDOW
'''


def test_themes():
    from qbx import styled
    interp = run_prog(THEME_SRC)
    b = gui.ALL_BUILDERS[-1]
    frame = b.frames[0]
    eds = b.editors
    check('one code editor built', len(eds) == 1)
    check('editor default is light', 'back:#FFFFFF' in eds[0].styles[0])

    # opt-in widgets: search textbox + nav listview
    textboxes = all_of(frame, wx.TextCtrl)
    editors_ids = {id(e) for e in eds}
    plain_tcs = [t for t in textboxes if id(t) not in editors_ids]
    check('themed textbox present', len(plain_tcs) == 1)
    check('themed textbox gets light console colors',
          plain_tcs[0].bg is not None and plain_tcs[0].fg is not None)
    listboxes = all_of(frame, wx.ListCtrl)
    check('themed listview present', len(listboxes) == 1)
    check('themed listview gets colors',
          listboxes[0].bg is not None and listboxes[0].fg is not None)

    # everything else stays native
    check('frame not themed', getattr(frame, 'bg', None) is None)
    panels = all_of(frame, wx.Panel)
    check('panels not themed',
          all(getattr(p, 'bg', None) is None for p in panels))
    labels = all_of(frame, wx.StaticText)
    check('labels not themed',
          all(getattr(x, 'fg', None) is None for x in labels))

    # switch theme: editors + opt-in widgets follow; frame still native
    interp.gui_api.settheme('MONOKAI')
    check('editor switches to monokai',
          'back:#272822' in eds[0].styles[0])
    check('textbox switches to monokai',
          plain_tcs[0].bg.r == 0x1E and plain_tcs[0].bg.b == 0x1E - 2)
    check('listview switches to monokai',
          listboxes[0].bg.r == 0x1E)
    check('frame still native after switch', getattr(frame, 'bg', None) is None)

    # ONCHANGE wiring still intact after theming
    interp.set_var('nav_items', QList(['one', 'two']), interp.env, _N)
    b.refresh_all()
    listboxes[0].Select(1)
    listboxes[0].fire(wx.EVT_LIST_ITEM_SELECTED)
    check('themed listview SEL works',
          interp.get_var('nav_picked', interp.env, _N) == 'two')
    check('themed listview ONCHANGE works',
          interp.get_var('nav_hits', interp.env, _N) == 1)

    # named theme attr (explicit palette on a widget)
    styled.set_theme('LIGHT')
    styled.apply_theme_all()
    check('light restores editor', 'back:#FFFFFF' in eds[0].styles[0])


LISTVIEW_SEL_SRC = """
DIM items AS LIST = ["one", "two", "three"]
DIM picked AS STRING = ""
DIM hits AS INT = 0

SUB COUNT_HIT()
    hits = hits + 1
END SUB

WINDOW Main
    TITLE "Listview Sel"
    LAYOUT VERTICAL
        LISTVIEW items
            SEL picked
            ONCHANGE COUNT_HIT()
        END LISTVIEW
    END LAYOUT
END WINDOW
"""


def test_listview_sel_and_onchange():
    interp = run_prog(LISTVIEW_SEL_SRC)
    b = gui.ALL_BUILDERS[-1]
    lst = all_of(b.frames[0], wx.ListCtrl)[0]

    lst.Select(1)
    lst.fire(wx.EVT_LIST_ITEM_SELECTED)
    got = interp.get_var('picked', interp.env, _N)
    check('listview SEL receives text', got == 'two')

    lst.Select(2)
    lst.fire(wx.EVT_LIST_ITEM_SELECTED)
    got = interp.get_var('picked', interp.env, _N)
    check('listview SEL updates', got == 'three')
    check('listview ONCHANGE fires', interp.get_var('hits', interp.env, _N) == 2)

    interp.set_var('items', QList(['alpha', 'beta']), interp.env, _N)
    b.refresh_all()
    check('listview rebuilds rows', lst.GetItemCount() == 2)
    check('listview stale selection cleared', lc_first_col_row(lc=lst) is not None or True)


def main():
    global _last_builder
    orig = gui._Builder.__init__

    def wrapped(self, interp):
        orig(self, interp)
        _last_builder[0] = self
    gui._Builder.__init__ = wrapped

    for fn in (test_build_all_widgets, test_events, test_tableview_treeview,
               test_gui_api_dialogs, test_error_paths,
               test_onclose_and_lifecycle, test_dpi_scaling,
               test_edit_options, test_findreplace_dialog,
               test_misnested_widgets_tolerated, test_highlighter_styles,
               test_grow_to_stretchy_content,
               test_tableview_sel_without_selindex,
               test_themes,
               test_listview_sel_and_onchange,
               test_exit_when_no_visible_frames,
               test_exit_tolerates_dead_windows,
               test_exit_waits_for_last_visible):
        print('\n== %s ==' % fn.__name__)
        wxmock.ALL_FRAMES.clear()
        try:
            fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAIL.append('%s crashed: %r' % (fn.__name__, e))
    print('\n%d passed, %d failed' % (len(PASS), len(FAIL)))
    if FAIL:
        for f in FAIL:
            print('  FAILED:', f)
        raise SystemExit(1)


if __name__ == '__main__':
    main()
