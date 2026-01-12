from threading import Event
from signal import signal, SIGINT


def install_signal_handlers() -> Event:
    shutdown_event = Event()

    def handle_sigint(signum, frame) -> None:
        shutdown_event.set()
    
    signal(SIGINT, handle_sigint)
    return shutdown_event