"""QBX — a QBasic-style language with a DPI-aware wxPython GUI runtime."""
from .runtime import QBXError

__version__ = '1.0.0'


def _enable_ansi():
    """Enable ANSI escape sequences on Windows consoles (no-op elsewhere)."""
    import sys
    if sys.platform != 'win32':
        return
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if k32.GetConsoleMode(h, ctypes.byref(mode)):
            k32.SetConsoleMode(h, mode.value | 0x0004)
    except Exception:
        pass


def compile_source(source, filename='<source>'):
    from .lexer import tokenize
    from .parser import Parser
    return Parser(tokenize(source, filename), filename).parse_program()


def run_file(path, headless=False, args=None, out=None):
    """Run a .bas file. Returns process exit code."""
    import sys
    sys.setrecursionlimit(20000)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            source = f.read()
    except OSError as e:
        sys.stderr.write('ERROR: cannot read %s: %s\n' % (path, e.strerror))
        return 1
    try:
        program = compile_source(source, path)
    except QBXError as e:
        e.filename = e.filename or path
        sys.stderr.write(e.format() + '\n')
        return 1
    from .interp import Interpreter
    interp = Interpreter(path, headless=headless, out=out)
    interp.script_args = list(args if args is not None else sys.argv[2:])
    if out is None and sys.stdout.isatty():
        _enable_ansi()
    try:
        interp.run(program)
    except QBXError as e:
        e.filename = e.filename or path
        sys.stderr.write(e.format() + '\n')
        return 1
    except RecursionError:
        sys.stderr.write('%s\nERROR [RuntimeError]: Stack overflow (too much recursion).\n' % path)
        return 1
    if interp.windows and not headless:
        from .dpi import set_dpi_aware
        set_dpi_aware()
        from . import gui
        try:
            gui.run(interp)
        except QBXError as e:
            e.filename = e.filename or path
            sys.stderr.write(e.format() + '\n')
            return 1
    return 0
