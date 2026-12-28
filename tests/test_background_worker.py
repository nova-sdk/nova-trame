"""Unit tests for BackgroundWorker."""

import asyncio
from collections.abc import Callable

from trame.app import get_server
from trame.widgets import vuetify3 as vuetify
from trame_server.core import Server

from nova.mvvm.trame_binding import TrameBinding
from nova.trame.view.components import BackgroundWorker
from nova.trame.view.theme import ThemedApp
from nova.trame.view_model.background_worker import BackgroundWorkerViewModel


def create_view_model(task: Callable, name: str) -> BackgroundWorkerViewModel:
    server = get_server("tests", client_type="vue3")
    vm = BackgroundWorkerViewModel(task, TrameBinding(server.state))
    vm.state_bind.connect(name)
    return vm


def run_to_completion(vm: BackgroundWorkerViewModel, cancel: bool = False) -> None:
    async def run() -> None:
        vm.run_task()
        assert vm.state.running
        assert not vm.state.error_visible
        if cancel:
            vm.cancel_task()

        while vm.state.running:
            await asyncio.sleep(0.05)

    asyncio.run(asyncio.wait_for(run(), timeout=5))


def test_background_worker_error() -> None:
    def task(progress: Callable) -> None:
        raise ValueError("something broke")

    vm = create_view_model(task, "worker_error")
    run_to_completion(vm)

    assert vm.state.error_visible
    assert vm.state.error_message == "ValueError: something broke"

    vm.dismiss_error()
    assert not vm.state.error_visible


def test_background_worker_error_without_message() -> None:
    def task(progress: Callable) -> None:
        raise RuntimeError()

    vm = create_view_model(task, "worker_error_without_message")
    run_to_completion(vm)

    assert vm.state.error_message == "RuntimeError"


def test_background_worker_rerun_clears_error() -> None:
    errors = [ValueError("first run")]

    def task(progress: Callable) -> None:
        if errors:
            raise errors.pop()

    vm = create_view_model(task, "worker_rerun")
    run_to_completion(vm)
    assert vm.state.error_visible

    run_to_completion(vm)
    assert not vm.state.error_visible


def test_background_worker_cancel_is_not_an_error() -> None:
    def task(progress: Callable) -> None:
        while True:
            progress("Working", 50)

    vm = create_view_model(task, "worker_cancel")
    run_to_completion(vm, cancel=True)

    assert not vm.state.error_visible


def test_background_worker_snackbar() -> None:
    class MyTrameApp(ThemedApp):
        def __init__(self, server: Server = None) -> None:
            server = get_server(None, client_type="vue3")
            super().__init__(server=server)
            self.create_ui()

        def create_ui(self) -> None:
            with super().create_ui() as layout:
                worker = BackgroundWorker(lambda progress: None)

                snackbar = layout.pre_content.children[-1]
                assert isinstance(snackbar, vuetify.VSnackbar)
                assert f':modelValue="{worker.state_name}.error_visible"' in snackbar.html
                assert "@update:modelValue=" in snackbar.html
                assert f"{worker.state_name}.error_message" in snackbar.html

    MyTrameApp()
