"""Run every example through the IDE's execution path: SYSTEM.RUN in
TRY/CATCH with errors printed via PRINT — exactly what qbxide.bas's
DO_RUN does (output and errors go to the process console)."""
import io
import os
import sys
import contextlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXAMPLES = os.path.join(ROOT, 'bas_examples')
sys.path.insert(0, ROOT)

from qbx import run_file  # noqa: E402

EXPECT = {
    '01_hello.bas': ['Hello, World!', 'Hello Jagdish'],
    '02_scope.bas': ['Logins: 3'],
    '03_collections.bas': ['Popped 60', 'name = Jagdish'],
    '04_class.bas': ['Meera (17) — Flu', 'Visit total: 590'],
    '05_database.bas': ['Amit is 25', 'Database demo done'],
    '06_stdlib.bas': ['Invalid number:', 'Done'],
    '07_gui_demo.bas': [],
    'demogui.bas': [],
    'PatientManager.bas': [],
    'qbxide.bas': [],
}


def wrapper(example_path):
    return ('PRINT "---- run ----"\n'
            'TRY\n'
            '    SYSTEM.RUN(FILE.READ("%s"))\n'
            'CATCH e\n'
            '    PRINT "ERROR: " + e\n'
            'END TRY\n'
            'PRINT "---- done ----"\n' % example_path.replace('\\', '/'))


def main():
    failures = []
    for name, expects in EXPECT.items():
        path = os.path.join(EXAMPLES, name)
        tmpdb = os.path.join('/tmp', 'ide_test_cwd')
        os.makedirs(tmpdb, exist_ok=True)
        old = os.getcwd()
        os.chdir(tmpdb)
        try:
            tmp = os.path.join('/tmp', 'ide_wrapper.bas')
            with open(tmp, 'w') as f:
                f.write(wrapper(path))
            buf = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = run_file(tmp, headless=True, out=buf)
            out = buf.getvalue()
        finally:
            os.chdir(old)
        problems = []
        if code != 0:
            problems.append('exit=%s' % code)
        if 'RUNERR:' in out:
            problems.append(out.split('RUNERR:')[1].splitlines()[0])
        if 'ERROR [' in out or 'ERROR [' in err.getvalue():
            problems.append('uncaught error')
        for s in expects:
            if s not in out:
                problems.append('missing %r' % s)
        status = 'OK' if not problems else 'FAIL: %s' % '; '.join(problems)
        print('%-22s %s' % (name, status))
        if problems:
            failures.append((name, out, err.getvalue()))
    if failures:
        for name, out, err in failures:
            print('\n=== %s ===\n%s\n--- stderr ---\n%s' % (name, out, err))
        raise SystemExit(1)
    print('\nAll examples run cleanly through the IDE path.')


if __name__ == '__main__':
    main()
