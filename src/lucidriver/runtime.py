import signal, threading

def install_signal_handlers():
    shutdown_event = threading.Event()

    def handle_sigint(signum, frame):
        shutdown_event.set()
    
    signal.signal(signal.SIGINT, handle_sigint)
    return shutdown_event