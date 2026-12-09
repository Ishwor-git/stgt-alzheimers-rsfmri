"""
Stop signals
-------------
SIGTERM (e.g. `kill <pid>`, a job scheduler or notebook stopping the process)
is turned into KeyboardInterrupt while training runs, so it pauses training
the same way Ctrl+C does: the resume state is saved before the process exits.
"""

import signal
import threading
from contextlib import contextmanager


def _raise_interrupt(signum, frame):
    raise KeyboardInterrupt(f"received signal {signum}")


@contextmanager
def sigterm_as_interrupt():
    """Signal handlers can only be set from the main thread; elsewhere this does nothing."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    previous = signal.signal(signal.SIGTERM, _raise_interrupt)
    try:
        yield
    finally:
        signal.signal(signal.SIGTERM, previous)
