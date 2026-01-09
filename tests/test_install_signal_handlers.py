import pytest
import signal
from lucidriver.runtime import install_signal_handlers

def test_install_signal_handlers_sets_event_on_sigint(mocker):
    handlers = {}

    def fake_signal(sig, handler):
        handlers[sig] = handler

    mocker.patch("lucidriver.runtime.signal.signal", side_effect=fake_signal)

    shutdown_event = install_signal_handlers()

    assert not shutdown_event.is_set()

    # Simulate SIGINT
    handlers[signal.SIGINT](signal.SIGINT, None)

    assert shutdown_event.is_set()
