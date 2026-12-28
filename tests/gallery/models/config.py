"""Pydantic model for testing validation."""

from typing import Dict, List, Union

from pydantic import BaseModel, Field, field_validator


class Config(BaseModel):
    """Pydantic model for testing validation."""

    autoscroll: str = Field(default="", title="Autoscroller")
    nested: Dict[str, str] = Field(default={"selected_file": ""})
    select1: List[str] = Field(default=["Option 1"], min_length=1, title="Select")
    select2: List[str] = Field(default=[], title="Select")
    selected_file: str = Field(default="", title="Selected File")
    selected_folder: str = Field(default="", title="Selected Folder")
    snackbar: bool = Field(default=True)
    active_tab: int = Field(default=0)
    dialog_open: bool = Field(default=False)
    debounce_rate: int = Field(default=1000, title="Debounce Rate")
    debounce: str = Field(
        default="",
        description="This field is debounced and will not update its state until you've stopped typing for 1 second.",
        title="Debounced Field",
    )
    radio_items: List[Dict[str, Union[str, int]]] = Field(
        default=[{"title": "Item 1", "value": 1}, {"title": "Item 2", "value": 2}]
    )
    required_test: str = Field(default="test", min_length=1, title="Required Field")
    throttle: str = Field(
        default="",
        description="This field is throttled and will only update its state every 1 second.",
        title="Throttled Field",
    )
    validation_test: List[List[int]] = Field(default=[[0], [0], [0]], title="Set Less Than 0 For Error")
    value: int = Field(default=0, description="This field is validated via Pydantic.", title="Pydantic Field")
    worker_result: str = Field(default="None")

    @field_validator("validation_test", mode="after")
    @classmethod
    def validate_ge_zero(cls, values: List[List[int]]) -> List[List[int]]:
        for i, value1 in enumerate(values):
            for j, value2 in enumerate(value1):
                if value2 < 0:
                    raise ValueError(f"Error at indices {i},{j}: {value2} is less than 0")

        return values

    @field_validator("debounce", mode="after")
    @classmethod
    def on_debounce(cls, text: str) -> str:
        if text:
            print(f"received debounced update: {text}")

        return text

    @field_validator("throttle", mode="after")
    @classmethod
    def on_throttle(cls, text: str) -> str:
        if text:
            print(f"received throttled update: {text}")

        return text

    def open_dialog(self) -> None:
        self.dialog_open = True


class LocalStorageState(BaseModel):
    """Separate Pydantic model to hold local storage state which can leak in unit tests."""

    value: str = Field(default="", title="Local Storage")
