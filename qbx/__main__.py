import sys
from . import run_file


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv)
    if len(argv) < 2:
        sys.stderr.write('Usage: python -m qbx <script.bas> [args...]\n')
        return 2
    return run_file(argv[1], args=argv[2:])


if __name__ == '__main__':
    sys.exit(main())
