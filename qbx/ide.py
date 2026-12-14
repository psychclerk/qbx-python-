"""QBX IDE — a code editor for the dialect with syntax highlighting,
a console pane, and Run/Stop (F5). Launch: python -m qbx ide [file.bas]"""
import os
import queue
import subprocess
import sys
import threading

from .dpi import set_dpi_aware
set_dpi_aware()

try:
    import wx
    import wx.stc as stc
except ImportError:
    wx = None


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if wx is None:
        sys.stderr.write('QBX IDE requires wxPython. '
                         'Install it with: pip install wxPython\n')
        return 1
    app = wx.App(False)
    frame = _IDEFrame(argv)
    frame.Show()
    app.MainLoop()
    return 0


QBX_FILE_WILDCARD = 'QBX files (*.bas)|*.bas|All files (*.*)|*.*'


if wx is not None:
    class _IDEFrame(wx.Frame):
        def __init__(self, args):
            super().__init__(None, title='QBX IDE',
                             size=self.FromDIP(wx.Size(1040, 720)))
            self.path = os.path.abspath(args[0]) if args else None
            self.proc = None
            self.q = queue.Queue()
            self.dirty = False

            self._build_menu()
            self._build_toolbar()
            self._build_splitter()
            self.CreateStatusBar()
            self._update_title()
            self.timer = wx.Timer(self)
            self.Bind(wx.EVT_TIMER, self._drain, self.timer)
            self.timer.Start(120)
            self.Bind(wx.EVT_CLOSE, self._on_close)
            self.Bind(wx.EVT_IDLE, self._on_idle)
            if self.path and os.path.exists(self.path):
                self._load(self.path)
            else:
                self._set_sample()

        # -- UI construction ------------------------------------------
        def _build_menu(self):
            mb = wx.MenuBar()
            fm = wx.Menu()
            fm.Append(wx.ID_NEW, '&New\tCtrl+N')
            fm.Append(wx.ID_OPEN, '&Open...\tCtrl+O')
            fm.Append(wx.ID_SAVE, '&Save\tCtrl+S')
            fm.Append(wx.ID_SAVEAS, 'Save &As...\tCtrl+Shift+S')
            fm.AppendSeparator()
            fm.Append(wx.ID_EXIT, 'E&xit\tAlt+F4')
            rm = wx.Menu()
            rm.Append(wx.ID_EXECUTE, '&Run\tF5')
            rm.Append(wx.ID_STOP, 'S&top\tCtrl+F2')
            hm = wx.Menu()
            hm.Append(wx.ID_ABOUT, '&About')
            mb.Append(fm, '&File')
            mb.Append(rm, '&Run')
            mb.Append(hm, '&Help')
            self.SetMenuBar(mb)
            self.Bind(wx.EVT_MENU, lambda e: self._new(), id=wx.ID_NEW)
            self.Bind(wx.EVT_MENU, lambda e: self._open(), id=wx.ID_OPEN)
            self.Bind(wx.EVT_MENU, lambda e: self._save(), id=wx.ID_SAVE)
            self.Bind(wx.EVT_MENU, lambda e: self._save_as(),
                      id=wx.ID_SAVEAS)
            self.Bind(wx.EVT_MENU, lambda e: self.Close(), id=wx.ID_EXIT)
            self.Bind(wx.EVT_MENU, lambda e: self.run(), id=wx.ID_EXECUTE)
            self.Bind(wx.EVT_MENU, lambda e: self.stop(), id=wx.ID_STOP)
            self.Bind(wx.EVT_MENU, self._about, id=wx.ID_ABOUT)

        def _build_toolbar(self):
            tb = self.CreateToolBar(wx.TB_HORIZONTAL | wx.TB_TEXT |
                                    wx.TB_FLAT)
            bmp = wx.ArtProvider.GetBitmap

            def add(tid, label, art, handler):
                t = tb.AddTool(tid, label,
                               bmp(art, wx.ART_TOOLBAR,
                                   self.FromDIP(wx.Size(24, 24))), label)
                self.Bind(wx.EVT_TOOL, handler, id=tid)
            add(wx.ID_OPEN, 'Open', wx.ART_FILE_OPEN,
                lambda e: self._open())
            add(wx.ID_SAVE, 'Save', wx.ART_FILE_SAVE,
                lambda e: self._save())
            add(wx.ID_EXECUTE, 'Run', wx.ART_GO_FORWARD,
                lambda e: self.run())
            add(wx.ID_STOP, 'Stop', wx.ART_DELETE,
                lambda e: self.stop())
            tb.Realize()

        def _build_splitter(self):
            from .styled import configure_qbx_stc, default_face
            sp = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE)
            self.editor = stc.StyledTextCtrl(sp)
            self.console = stc.StyledTextCtrl(sp)
            configure_qbx_stc(self.editor)
            configure_qbx_stc(self.console, readonly=True)
            self.console.SetBackgroundColour(wx.Colour('#1E1E1E'))
            self.console.StyleSetSpec(0, 'fore:#D4D4D4,face:%s,size:%d'
                                      % default_face())
            self.editor.SetMarginWidth(0, 0)
            self.editor.Bind(stc.EVT_STC_MODIFIED, self._mark_dirty)
            self.editor.Bind(wx.EVT_KEY_DOWN, self._editor_key)
            sp.SplitHorizontally(self.editor, self.console)
            sp.SetSashGravity(0.72)
            sp.SetSashPosition(int(self.GetSize().y * 0.66))

        # -- editor helpers ---------------------------------------------
        def _editor_key(self, event):
            if event.ControlDown() and event.GetKeyCode() in (ord('s'), ord('S')):
                self._save()
                return
            if event.ControlDown() and event.GetKeyCode() in (ord('n'), ord('N')):
                self._new()
                return
            event.Skip()

        def _set_sample(self):
            self.editor.SetText('DIM name AS STRING = "World"\n'
                                'FOR i = 1 TO 3\n'
                                '    PRINT "Hello {name} " + i\n'
                                'NEXT\n'
                                'PRINT "Done"\n')
            self.editor.Colourise(0, -1)
            self.dirty = False

        def _update_title(self, star=''):
            base = os.path.basename(self.path) if self.path else 'untitled.bas'
            self.SetTitle('%s%s — QBX IDE' % (base, star))
            if self.path:
                self.SetStatusText(self.path)

        def _mark_dirty(self, event):
            if not self.dirty:
                self.dirty = True
                self._update_title('*')
            event.Skip()

        def _on_idle(self, event):
            event.Skip()

        # -- file ops ------------------------------------------------------
        def _new(self):
            self.path = None
            self._set_sample()
            self._update_title()

        def _open(self):
            dlg = wx.FileDialog(self, 'Open QBX file',
                                wildcard=QBX_FILE_WILDCARD,
                                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST)
            ok = dlg.ShowModal() == wx.ID_OK
            path = dlg.GetPath() if ok else None
            dlg.Destroy()
            if ok:
                self._load(path)

        def _load(self, path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    self.editor.SetText(f.read())
                self.editor.Colourise(0, -1)
                self.path = os.path.abspath(path)
                self.dirty = False
                self._update_title()
            except OSError as e:
                wx.MessageBox('Cannot open: %s' % e, 'QBX IDE',
                              wx.OK | wx.ICON_ERROR)

        def _save(self):
            if not self.path:
                self._save_as()
                return
            try:
                with open(self.path, 'w', encoding='utf-8') as f:
                    f.write(self.editor.GetText())
                self.dirty = False
                self._update_title()
            except OSError as e:
                wx.MessageBox('Cannot save: %s' % e, 'QBX IDE',
                              wx.OK | wx.ICON_ERROR)

        def _save_as(self):
            dlg = wx.FileDialog(self, 'Save QBX file',
                                wildcard=QBX_FILE_WILDCARD,
                                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
            ok = dlg.ShowModal() == wx.ID_OK
            path = dlg.GetPath() if ok else None
            dlg.Destroy()
            if ok:
                self.path = path
                self._update_title()
                self._save()

        # -- run / stop ------------------------------------------------------
        def run(self):
            if self.proc and self.proc.poll() is None:
                wx.MessageBox('A program is already running.', 'QBX IDE',
                              wx.OK | wx.ICON_INFORMATION)
                return
            workdir = os.path.dirname(self.path) if self.path else os.getcwd()
            if self.path:
                self._save()
            tmp = os.path.join(workdir, '.qbx_run_%d.bas' % os.getpid())
            try:
                with open(tmp, 'w', encoding='utf-8') as f:
                    f.write(self.editor.GetText())
                self.proc = subprocess.Popen(
                    [sys.executable, '-m', 'qbx', tmp],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    cwd=workdir, text=True, bufsize=1)
            except OSError as e:
                self._console_line('ERROR: %s\n' % e)
                return
            self._console_clear()
            self._console_line('Running %s ...\n'
                               % (self.path or 'untitled buffer'))
            self.SetStatusText('Running...')
            threading.Thread(target=self._reader, args=(tmp,),
                             daemon=True).start()

        def _reader(self, tmp):
            proc = self.proc
            try:
                for line in proc.stdout:
                    self.q.put(line)
                rc = proc.wait()
                self.q.put('\n[process finished with exit code %s]\n' % rc)
            except Exception as e:
                self.q.put('\n[reader error: %s]\n' % e)
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                self.q.put(None)

        def stop(self):
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
                self._console_line('[stopped by user]\n')

        def _drain(self, event):
            try:
                while True:
                    item = self.q.get_nowait()
                    if item is None:
                        self.proc = None
                        self.SetStatusText('Ready.')
                        continue
                    self._console_line(item)
            except queue.Empty:
                pass

        def _console_clear(self):
            self.console.SetReadOnly(False)
            self.console.ClearAll()

        def _console_line(self, text):
            self.console.SetReadOnly(False)
            self.console.AddText(text)
            self.console.SetReadOnly(True)
            self.console.ScrollToLine(self.console.GetLineCount())

        def _about(self, event):
            wx.MessageBox('QBX IDE — editor for the QBX dialect\n'
                          'Syntax highlighting, Run (F5), console output.',
                          'About QBX IDE', wx.OK | wx.ICON_INFORMATION)

        def _on_close(self, event):
            if self.dirty:
                r = wx.MessageBox('Save changes before exiting?', 'QBX IDE',
                                  wx.YES_NO_CANCEL | wx.ICON_QUESTION)
                if r == wx.ID_CANCEL:
                    event.Veto()
                    return
                if r == wx.ID_YES and not self._save():
                    event.Veto()
                    return
            self.stop()
            event.Skip()
