"""Module for the BackgroundWorker view model."""

import threading
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel, Field

from nova.mvvm.interface import BindingInterface


class TaskCancelled(BaseException):
    """Raised inside a background task when the user requests cancellation."""


class BackgroundWorkerState(BaseModel):
    """Pydantic class for tracking BackgroundWorker state."""

    cancelling: bool = Field(default=False)
    error_message: str = Field(default="")
    error_visible: bool = Field(default=False)
    message: str = Field(default="")
    running: bool = Field(default=False)
    value: int = Field(default=0)


class BackgroundWorkerViewModel:
    """A view model responsible for managing a background task connected to a VProgress widget."""

    def __init__(self, task: Callable, binding: BindingInterface) -> None:
        self.task = task
        self.binding = binding

        self.cancel_event = threading.Event()
        self.state = BackgroundWorkerState()
        self.state_bind = self.binding.new_bind(self.state)

    def _make_task_cancellable(self, cancel_event: threading.Event) -> Callable:
        def wrapped(*args: Any, progress: Callable[[str, int], None], **kwargs: Any) -> Any:
            def check_progress(message: str, value: int) -> None:
                if cancel_event.is_set():
                    raise TaskCancelled()
                progress(message, value)

            try:
                return self.task(*args, progress=check_progress, **kwargs)
            except TaskCancelled:
                return None

        return wrapped

    def cancel_task(self) -> None:
        if not self.state.running or self.state.cancelling:
            return

        self.cancel_event.set()
        self.state.cancelling = True
        self.state.message = "Cancelling…"

        self.state_bind.update_in_view(self.state)

    def dismiss_error(self) -> None:
        # The message is kept so that it does not vanish while the snackbar is animating out.
        self.state.error_visible = False

        self.state_bind.update_in_view(self.state)

    def on_error(self, exc_type: type[BaseException], exc: BaseException, _traceback: str) -> None:
        details = str(exc)
        self.state.error_message = f"{exc_type.__name__}: {details}" if details else exc_type.__name__
        self.state.error_visible = True

        self.state_bind.update_in_view(self.state)

    def on_progress(self, message: str, value: int) -> None:
        if self.state.cancelling:
            return

        self.state.message = message
        self.state.value = value

        self.state_bind.update_in_view(self.state)

    def reset_state(self) -> None:
        self.state.cancelling = False
        self.state.message = ""
        self.state.running = False
        self.state.value = 0

        self.state_bind.update_in_view(self.state)

    def run_task(self) -> None:
        if self.state.running:
            return

        self.cancel_event = threading.Event()

        self.state.error_visible = False
        self.state.running = True
        self.state_bind.update_in_view(self.state)

        self.worker = self.binding.new_worker(self._make_task_cancellable(self.cancel_event))
        self.worker.connect_progress(self.on_progress)
        self.worker.connect_error(self.on_error)
        self.worker.connect_finished(self.reset_state)

        self.worker.start()
