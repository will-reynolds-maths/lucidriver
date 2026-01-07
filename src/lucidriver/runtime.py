import signal, threading

shutdown_event = threading.Event()

def install_signal_handlers():
    def handle_sigint(signum, frame):
        shutdown_event.set()
    signal.signal(signal.SIGINT, handle_sigint)
