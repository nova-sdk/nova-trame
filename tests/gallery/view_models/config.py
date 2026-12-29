"""View model for the config model."""

import sys
import time
from typing import Callable, Optional

from nova.mvvm.interface import BindingInterface

from ..models.config import Config, LocalStorageState


class ConfigVM:
    """View model for the config model."""

    def __init__(self, binding: BindingInterface) -> None:
        self.config = Config()
        self.local_storage_state = LocalStorageState()

        self.config_bind = binding.new_bind(self.config)
        self.local_storage_bind = binding.new_bind(self.local_storage_state)

    def append_to_autoscroll(self, value: str) -> None:
        self.config.autoscroll += value
        self.config_bind.update_in_view(self.config)

    def get_local_storage(self) -> str:
        return self.local_storage_state.value

    def open_persistent_dialog(self) -> None:
        self.config.open_dialog()
        self.config_bind.update_in_view(self.config)

    def run_worker(self, steps: int, progress: Callable[[str, int], None]) -> str:
        for step in range(1, steps + 1):
            progress(f"Step {step} of {steps}", int(100 * step / steps))
            time.sleep(0.5)

        return f"Completed {steps} steps"

    def run_failing_worker(self, progress: Callable[[str, int], None]) -> None:
        self.run_worker(2, progress)
        raise ValueError("This task always fails")

    def run_exiting_worker(self, progress: Callable[[str, int], None]) -> None:
        self.run_worker(2, progress)
        sys.exit(1)

    def set_worker_result(self, result: str) -> None:
        self.config.worker_result = result
        self.config_bind.update_in_view(self.config)

    def set_local_storage(self, value: Optional[str]) -> None:
        if value is not None:
            self.local_storage_state.value = value
            self.local_storage_bind.update_in_view(self.local_storage_state)
