"""Module for BackgroundWorker's view definition."""

import logging
from collections.abc import Callable
from typing import Any, Optional

from trame.app import get_server
from trame.widgets import html
from trame.widgets import vuetify3 as vuetify
from trame_client.widgets.core import AbstractElement

from nova.mvvm.trame_binding import TrameBinding
from nova.trame import ThemedApp, get_app
from nova.trame.view_model.background_worker import BackgroundWorkerViewModel

logger = logging.getLogger(__name__)


class _WorkerStack(html.Div):
    """Holds the progress bars of all workers in an app so that they stack instead of covering each other."""


class BackgroundWorker(AbstractElement):
    """Defers event handler to a background task and automatically displays progress to the user."""

    def __init__(
        self, task: Callable, cancellable: bool = False, on_result: Optional[Callable] = None, **kwargs: Any
    ) -> None:
        """Constructor for BackgroundWorker.

        Calling the created object starts the task. Any arguments given to the call are passed on to the task, so
        `click=(worker, "[item.id]")` will run `task(item_id, progress=...)`.

        Parameters
        ----------
        task : Callable
            The function to run in the background. It must accept a `progress` keyword argument, which is a function
            that takes a message (str) and a value (int) to display to the user. You should call the `progress`
            function whenever you have meaningful updates on the background task to report to users. If the function
            raises an exception, its type and message are briefly shown to the user in a snackbar.
        cancellable : bool
            If True, a cancel button is shown alongside the progress. Cancellation takes effect the next time the task
            calls `progress`.
        on_result : Optional[Callable]
            Function (sync or async) called with the return value of the task once it succeeds. It is not called if the
            task fails or is cancelled. Unlike the task, it runs on the event loop, so it can safely update the state of
            your application but should not block.
        **kwargs
            Additional keyword arguments passed to the underlying VProgressLinear component. `v_if` and `v_model` are
            managed by this component and cannot be provided.

        Returns
        -------
        None
        """
        super().__init__("backgroundworker")
        self.state_name = f"nova__backgroundworker__{self._id}"

        app = get_app()
        if app is None:
            logger.warning(
                "BackgroundWorker could not find a ThemedApp with the default name, so progress and errors will not be "
                "shown."
            )

        self.create_vm(app, task, on_result)
        self.vm.state_bind.connect(self.state_name)

        if app is not None:
            self.create_ui(app, cancellable, **kwargs)

    def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.vm.run_task(*args, **kwargs)

    def create_ui(self, app: ThemedApp, cancellable: bool, **kwargs: Any) -> None:
        with app.layout.pre_content as pre_content:
            stack = next((child for child in pre_content.children if isinstance(child, _WorkerStack)), None)
            if stack is None:
                stack = _WorkerStack(classes="nova-background-workers")

            kwargs = {"height": 20, "striped": True, **kwargs}
            style = f"text-align: center; {kwargs.pop('style', '')}"
            with (
                stack,
                vuetify.VProgressLinear(
                    v_if=f"{self.state_name}.running",
                    v_model=f"{self.state_name}.value",
                    style=style,
                    **kwargs,
                ),
            ):
                html.Span(f"{{{{ {self.state_name}.message }}}}")
                if cancellable:
                    vuetify.VBtn(
                        "Cancel",
                        classes="ml-1",
                        disabled=(f"{self.state_name}.cancelling",),
                        variant="text",
                        click=self.vm.cancel_task,
                    )

            # Dismissal goes through the view model instead of v_model, as syncing the entire state from the client
            # could overwrite newer progress updates from the server.
            with vuetify.VSnackbar(
                f"{{{{ {self.state_name}.error_message }}}}",
                color="error",
                model_value=(f"{self.state_name}.error_visible",),
                timeout=10000,
                update_modelValue=self.vm.dismiss_error,
            ):
                with vuetify.Template(v_slot_actions=True):
                    vuetify.VBtn("Close", variant="text", click=self.vm.dismiss_error)

    def create_vm(self, app: Optional[ThemedApp], task: Callable, on_result: Optional[Callable]) -> None:
        server = app.server if app is not None else get_server(None, client_type="vue3")
        binding = TrameBinding(server.state)

        self.vm = BackgroundWorkerViewModel(task, binding, on_result)
