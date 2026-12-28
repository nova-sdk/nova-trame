"""Module for BackgroundWorker's view definition."""

from collections.abc import Callable
from typing import Any

from trame.app import get_server
from trame.widgets import html
from trame.widgets import vuetify3 as vuetify
from trame_client.widgets.core import AbstractElement

from nova.mvvm.trame_binding import TrameBinding
from nova.trame import get_app
from nova.trame.view_model.background_worker import BackgroundWorkerViewModel


class BackgroundWorker(AbstractElement):
    """Defers event handler to a background task and automatically displays progress to the user."""

    def __init__(self, task: Callable, cancellable: bool = False, **kwargs: Any) -> None:
        """Constructor for BackgroundWorker.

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
        **kwargs
            Additional keyword arguments passed to the underlying VProgressLinear component.

        Returns
        -------
        None
        """
        super().__init__("backgroundworker")
        self.state_name = f"nova__backgroundworker__{self._id}"

        self.create_vm(task)
        self.vm.state_bind.connect(self.state_name)

        self.create_ui(cancellable, **kwargs)

    def __call__(self) -> None:
        self.vm.run_task()

    def create_ui(self, cancellable: bool, **kwargs: Any) -> None:
        app = get_app()
        if app is None:
            return

        with app.layout.pre_content:
            style = f"text-align: center; top: 64px; {kwargs.pop('style', '')}"
            with vuetify.VProgressLinear(
                v_if=f"{self.state_name}.running",
                v_model=f"{self.state_name}.value",
                absolute=True,
                height=20,
                striped=True,
                style=style,
                **kwargs,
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

    def create_vm(self, task: Callable) -> None:
        server = get_server(None, client_type="vue3")
        binding = TrameBinding(server.state)

        self.vm = BackgroundWorkerViewModel(task, binding)
