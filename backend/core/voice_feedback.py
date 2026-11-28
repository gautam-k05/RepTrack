import queue
import threading


class VoiceFeedback:
    """Non-blocking Windows SAPI voice feedback with a bounded queue."""

    def __init__(self, max_queue_size=4):
        self.speech_queue = queue.Queue(maxsize=max_queue_size)
        self.thread = None
        self.started = False
        self._lock = threading.Lock()

    def start(self):
        with self._lock:
            if self.thread is not None and self.thread.is_alive():
                return
            self.speech_queue = queue.Queue(maxsize=self.speech_queue.maxsize)
            self.thread = threading.Thread(
                target=self._speech_worker,
                daemon=True,
                name="RepTrackVoice",
            )
            self.started = True
            self.thread.start()

    def _speech_worker(self):
        pythoncom = None
        speaker = None
        try:
            import pythoncom as com_module
            import win32com.client

            pythoncom = com_module
            pythoncom.CoInitialize()
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate = 3
            speaker.Volume = 100
            print("[VOICE] Windows speech engine initialized.")

            while True:
                message = self.speech_queue.get()
                try:
                    if message is None:
                        break
                    speaker.Speak(message)
                except Exception as error:
                    print("[VOICE ERROR]", error)
                finally:
                    self.speech_queue.task_done()
        except Exception as error:
            print("[VOICE INITIALIZATION ERROR]", error)
        finally:
            speaker = None
            if pythoncom is not None:
                try:
                    pythoncom.CoUninitialize()
                except Exception:
                    pass
            self.started = False
            print("[VOICE] Worker stopped.")

    def speak(self, message):
        if not message or not self.started or self.thread is None or not self.thread.is_alive():
            return False
        try:
            self.speech_queue.put_nowait(str(message))
            return True
        except queue.Full:
            # Prefer recent feedback over a long backlog of stale rep announcements.
            try:
                self.speech_queue.get_nowait()
                self.speech_queue.task_done()
            except queue.Empty:
                pass
            try:
                self.speech_queue.put_nowait(str(message))
                return True
            except queue.Full:
                return False

    def shutdown(self):
        thread = self.thread
        if thread is None or not thread.is_alive():
            self.started = False
            return
        # Drop queued stale announcements so shutdown is prompt.
        while True:
            try:
                self.speech_queue.get_nowait()
                self.speech_queue.task_done()
            except queue.Empty:
                break
        try:
            self.speech_queue.put_nowait(None)
        except queue.Full:
            pass
        thread.join(timeout=5)
        if thread.is_alive():
            print("[VOICE] Worker did not stop within 5 seconds.")
