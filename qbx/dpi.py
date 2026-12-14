"""Display DPI-awareness setup (must run before wx is imported)."""
import sys


def set_dpi_aware():
    if sys.platform == 'win32':
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PER_MONITOR_DPI_AWARE
            return
        except Exception:
            pass
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    elif sys.platform == 'darwin':
        try:
            import AppKit  # noqa: F401  (pyobjc)
        except Exception:
            pass
    # Linux/X11: GDK_SCALE handled by the desktop; nothing to force here.
