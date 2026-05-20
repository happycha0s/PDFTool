"""Async worker: runs PDF operations off the main GUI thread."""

import threading
import queue


class AsyncWorker:
    """Run a target function in a background thread and deliver results
    back to the main thread via callbacks."""

    def __init__(self):
        self._queue = queue.Queue()
        self._root = None

    @property
    def root(self):
        return self._root

    @root.setter
    def root(self, tk_root):
        self._root = tk_root

    def run(self, target, args=(), kwargs=None, on_success=None, on_error=None):
        """Execute target(*args, **kwargs) in a daemon thread.

        on_success(result) and on_error(error_message_str) are called
        on the main thread when the operation finishes.
        """
        if kwargs is None:
            kwargs = {}

        def wrapper():
            try:
                result = target(*args, **kwargs)
                self._queue.put(("success", result, on_success))
            except Exception as e:
                self._queue.put(("error", str(e), on_error))

        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()
        self._poll()

    def _poll(self):
        try:
            status, payload, callback = self._queue.get_nowait()
            if callback and self._root:
                self._root.after(0, callback, payload)
        except queue.Empty:
            if self._root:
                self._root.after(100, self._poll)
