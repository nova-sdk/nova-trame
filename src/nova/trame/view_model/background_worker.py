"""Module for the BackgroundWorker view model."""

import inspect
import threading
import traceback
from collections.abc import Callable
from typing import Any, Optional

from pydantic import BaseModel, Field

from nova.mvvm.interface import BindingInterface


class TaskCancelled(BaseException):
    """Raised inside a background task when the user requests cancellation."""


# Returned in place of a result when a task is cancelled, as tasks can legitimately return None.
_CANCELLED = object()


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

    def __init__(self, task: Callable, binding: BindingInterface, on_result: Optional[Callable] = None) -> None:
        self.task = task
        self.binding = binding
        self.result_callback = on_result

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
                return _CANCELLED
            except SystemExit as e:
                # This only ends the thread, and the worker does not treat it as an error.
                if e.code in (None, 0):
                    return None
                message = e.code if isinstance(e.code, str) else f"Task exited with code {e.code}"
                raise RuntimeError(message) from e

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

    async def on_result(self, result: Any) -> None:
        if self.result_callback is None or result is _CANCELLED:
            return

        try:
            response = self.result_callback(result)
            if inspect.isawaitable(response):
                await response
        except Exception as e:
            # The worker only logs exceptions raised by callbacks, so they need to be reported to the user here.
            traceback.print_exc()
            self.on_error(type(e), e, traceback.format_exc())

    def reset_state(self) -> None:
        self.state.cancelling = False
        self.state.message = ""
        self.state.running = False
        self.state.value = 0

        self.state_bind.update_in_view(self.state)

    def run_task(self, *args: Any, **kwargs: Any) -> None:
        if self.state.running:
            return

        self.cancel_event = threading.Event()

        self.state.error_visible = False
        self.state.running = True
        self.state_bind.update_in_view(self.state)

        self.worker = self.binding.new_worker(self._make_task_cancellable(self.cancel_event), *args, **kwargs)
        self.worker.connect_progress(self.on_progress)
        self.worker.connect_error(self.on_error)
        self.worker.connect_result(self.on_result)
        self.worker.connect_finished(self.reset_state)

        try:
            self.worker.start()
        except Exception:
            # The thread may already be running, so ask it to stop the next time it reports progress.
            self.cancel_event.set()
            self.reset_state()
            raise
