"""Run QBX example programs headlessly and check expected output."""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXAMPLES = os.path.join(ROOT, 'bas_examples')
sys.path.insert(0, ROOT)

from qbx import run_file  # noqa: E402
from qbx.runtime import QBXError  # noqa: E402


def run(path):
    buf = io.StringIO()
    code = run_file(path, headless=True, out=buf)
    return code, buf.getvalue()


def expect(name, substrings, cwd_change=False):
    path = os.path.join(EXAMPLES, name)
    old = os.getcwd()
    if cwd_change:
        os.chdir(EXAMPLES)
    try:
        code, out = run(path)
    finally:
        os.chdir(old)
    ok = code == 0 and all(s in out for s in substrings)
    print('%-28s %s' % (name, 'OK' if ok else 'FAIL (exit=%s)' % code))
    if not ok:
        print('--- output ---')
        print(out)
        raise SystemExit(1)
    return out


def main():
    expect('01_hello.bas', ['Hello, World!', 'Hello Jagdish', 'Next year you will be 46'])
    expect('02_scope.bas', ['App: Patient Manager', 'Logins: 3'])
    out = expect('03_collections.bas', ['4', 'TRUE', '95', 'Popped 60'])
    expect('04_class.bas', ['TRUE', 'Meera (17) — Flu', 'FALSE'])
    expect('05_database.bas', ['Amit is 25', 'Adults: 2', 'Database demo done'],
           cwd_change=True)
    expect('06_stdlib.bas', ['5', '3.57', '12', '1024', 'Ba', 'a|b|c',
                             'Invalid number:', 'Done'])
    expect('08_python_import.bas',
           ['3.141592653589793', '12', '3', '[3, 1, 4, 1, 5]', '8', 'QBX',
            '2', '42', 'a', 'b', 'c', 'Caught: Expecting value:',
            'apple', 'fig', 'pear', 'Python import demo done'])
    # parse-only for GUI examples (headless run registers windows, no GUI)
    for gui_example in ('07_gui_demo.bas', 'PatientManager.bas', 'demogui.bas', 'qbxide.bas'):
        path = os.path.join(EXAMPLES, gui_example)
        code, out = run(path)
        print('%-28s %s' % (gui_example, 'OK' if code == 0 else 'FAIL'))
        if code != 0:
            raise SystemExit(1)
    print('All headless tests passed.')


if __name__ == '__main__':
    main()
