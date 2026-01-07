import subprocess, threading, queue


# ----------------------------
# UCI Engine wrapper
# ----------------------------

class UCIEngine:
    def __init__(self, cmd, shutdown_event):
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1
        )
        self.shutdown_event = shutdown_event
        self.q = queue.Queue()
        self.reader = threading.Thread(target=self._reader, daemon=True)
        self.reader.start()
        self._handshake()

    def _reader(self):
        for line in self.proc.stdout: # type: ignore
            self.q.put(line.strip())

    def send(self, cmd):
        if self.proc.poll() is None:
            self.proc.stdin.write(cmd + "\n") # type: ignore
            self.proc.stdin.flush() # type: ignore

    def _handshake(self):
        self.send("uci")
        while not self.shutdown_event.is_set():
            if self.q.get() == "uciok":
                break
        self.send("isready")
        while not self.shutdown_event.is_set():
            if self.q.get() == "readyok":
                break

    def set_position(self, moves, fen=None):
        if fen:
            self.send(f"position fen {fen} moves {' '.join(moves)}")
        else:
            self.send(f"position startpos moves {' '.join(moves)}")

    def go(self, limit_cmd):
        self.send(f"go {limit_cmd}")
        while not self.shutdown_event.is_set():
            try:
                line = self.q.get(timeout=0.1)
            except queue.Empty:
                continue
            if line.startswith("bestmove"):
                return line.split()[1]

        # Cooperative cancellation
        self.send("stop")
        return "(none)"

    def quit(self):
        try:
            self.send("quit")
        finally:
            if self.proc.poll() is None:
                self.proc.terminate()
