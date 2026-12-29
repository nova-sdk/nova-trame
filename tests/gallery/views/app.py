"""Creates the UI for the widget gallery."""

import json
import logging
from asyncio import create_task
from pathlib import Path
from typing import Any, Optional

import blinker
import numpy as np
from altair import Chart, X, Y, selection_interval
from altair.datasets import data
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from trame.app import get_server
from trame.decorators import TrameApp
from trame.widgets import client, html
from trame.widgets import vuetify3 as vuetify
from trame_server.core import Server
from trame_server.state import State

from nova.common.job import ToolOutputs, WorkState
from nova.common.signals import Signal, ToolCommand, get_signal_id
from nova.mvvm.trame_binding import TrameBinding
from nova.trame import ThemedApp
from nova.trame.view.components import (
    BackgroundWorker,
    DataSelector,
    FileUpload,
    InputField,
    PersistentDialog,
    RemoteFileInput,
)
from nova.trame.view.components.execution_buttons import ExecutionButtons
from nova.trame.view.components.ornl import NeutronDataSelector
from nova.trame.view.components.progress_bar import ProgressBar
from nova.trame.view.components.tab_helper import TabHelper
from nova.trame.view.components.tool_outputs import ToolOutputWindows
from nova.trame.view.components.visualization import Interactive2DPlot, MatplotlibFigure
from nova.trame.view.layouts import GridLayout, HBoxLayout, VBoxLayout
from nova.trame.view.theme.theme import LocalStorageManager

from ..view_models.config import ConfigVM
from ..view_models.data_selector import DataSelectorVM
from ..view_models.file_upload import FileUploadVM
from ..view_models.neutron_data_selector import NeutronDataSelectorVM

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


class MplTest:
    """Creates a Matplotlib figure using both Trame options for Matplotlib integration."""

    def __init__(self) -> None:
        self.figure1 = Figure(layout="constrained")
        self.figure2 = Figure(layout="constrained")
        self.ax1 = self.figure1.add_subplot()
        self.ax2 = self.figure2.add_subplot()
        self.fig_type = ""

        self.create_ui()
        self.update()

    def create_ui(self) -> None:
        with GridLayout(columns=2, stretch=True):
            with HBoxLayout(stretch=True):
                self.webagg_view = MatplotlibFigure(self.figure1, webagg=True)
            with HBoxLayout(stretch=True, style="overflow: hidden !important"):
                self.svg_view = MatplotlibFigure(self.figure2)
        InputField(text="Change MPL Figure", type="button", click=self.update)

    def update(self) -> None:
        if self.fig_type == "sin":
            self.fig_type = "cos"
        else:
            self.fig_type = "sin"

        self.plot(self.ax1)
        self.plot(self.ax2)

        self.webagg_view.update(self.figure1)
        self.svg_view.update(self.figure2)

    def plot(self, ax: Axes) -> None:
        ax.clear()

        if self.fig_type == "sin":
            ax.set_title("sin")
            t = np.arange(0.0, 3.0, 0.01)
            s = np.sin(2 * np.pi * t)
        else:
            ax.set_title("cos")
            t = np.arange(0.0, 2.0, 0.01)
            s = np.cos(2 * np.pi * t)

        ax.plot(t, s)


class AlignmentTab:
    """Tab for testing element self-alignment."""

    def __init__(self, **kwargs: Any) -> None:
        self.create_ui(**kwargs)

    def create_ui(self, **kwargs: Any) -> None:
        with VBoxLayout(stretch=True, **kwargs):
            InputField(label="No Stretch", stretch=False)
            InputField(label="Stretch")
        with HBoxLayout(stretch=True, **kwargs):
            InputField(text="Top Left", type="button", valign="start")
            vuetify.VSpacer()
            InputField(text="Bottom Right", type="button", valign="end")
        with VBoxLayout(stretch=True, **kwargs):
            InputField(text="Top Left", halign="start", type="button")
            vuetify.VSpacer()
            InputField(text="Bottom Right", halign="end", type="button")


class ComponentTab:
    """Tab for holding the component gallery."""

    def __init__(self, view_model: ConfigVM, local_storage: Optional[LocalStorageManager], **kwargs: Any) -> None:
        self.view_model = view_model
        self.local_storage = local_storage

        self.create_ui(**kwargs)

    def create_ui(self, **kwargs: Any) -> None:
        client.ClientTriggers(mounted=self.read_local_storage)

        with VBoxLayout(classes="pa-16", stretch=True, **kwargs):
            vuetify.VCardTitle("Layouts")
            html.P("GridLayout")
            # [ setup grid ]
            with GridLayout(classes="mb-4", columns=2, halign="center", valign="center"):
                InputField(v_for="(item, index) in ['a', 'b', 'c', 'd']", text=("`${item} - ${index}`",), type="button")
            # [ setup grid complete ]
            html.P("HBoxLayout")
            # [ setup hbox ]
            with HBoxLayout(classes="mb-4"):
                InputField(text="Button 1", type="button")
                InputField(text="Button 2", type="button")
                InputField(text="Button 3", type="button")
            # [ setup hbox complete ]
            html.P("VBoxLayout")
            # [ setup vbox ]
            with VBoxLayout(classes="mb-4"):
                InputField(text="Button 1", type="button")
                InputField(text="Button 2", type="button")
                InputField(text="Button 3", type="button")
            # [ setup vbox complete ]

            vuetify.VCardTitle("Advanced Layouts")
            with html.Div(classes="text-left"):
                # [ grid row and column span example ]
                html.P("Grid cells can span multiple rows and/or columns.", classes="text-center")
                with GridLayout(columns=3, height=400, halign="center", valign="center"):
                    # The classes parameter is used to highlight the different cells for demonstration purposes.
                    vuetify.VLabel("Item 1", classes="bg-primary h-100 w-100 justify-center")
                    vuetify.VLabel("Item 2", classes="bg-secondary h-100 w-100 justify-center")
                    vuetify.VLabel("Row Span", classes="bg-primary h-100 w-100 justify-center", row_span=2)
                    vuetify.VLabel("Column Span", classes="bg-error h-100 w-100 justify-center", column_span=2)
                    vuetify.VLabel(
                        "Row and Column Span",
                        classes="bg-secondary h-100 w-100 justify-center",
                        row_span=2,
                        column_span=3,
                    )
                # [ grid row and column span example end ]

                # [ whitespace example ]
                html.P("Grid cells can be left blank.", classes="text-center")
                with GridLayout(columns=3):
                    vuetify.VSheet()
                    InputField(label="Input 1")
                    vuetify.VSheet()
                    InputField(label="Input 2")
                    vuetify.VSheet()
                    InputField(label="Input 3")
                # [ whitespace example end ]

                # [ mixed boxes example 1 ]
                html.P(
                    "HBoxLayout can contain VBoxLayouts.",
                    classes="text-center",
                )
                with HBoxLayout():
                    with VBoxLayout(classes="bg-primary pa-2"):
                        vuetify.VLabel("VBoxLayout 1 - Item 1", classes="mb-4")
                        vuetify.VLabel("VBoxLayout 1 - Item 2")
                    with VBoxLayout(classes="bg-secondary pa-2", halign="center", width=600):
                        vuetify.VLabel("VBoxLayout 2 - Item 1", classes="mb-4")
                        vuetify.VLabel("VBoxLayout 2 - Item 2")
                # [ mixed boxes example 1 end ]

                # [ mixed boxes example 2 ]
                html.P(
                    "VBoxLayout can contain HBoxLayouts.",
                    classes="text-center",
                )
                with VBoxLayout():
                    with HBoxLayout(classes="bg-primary", halign="space-around"):
                        vuetify.VLabel("HBoxLayout 1 - Item 1")
                        vuetify.VLabel("HBoxLayout 1 - Item 2")
                        vuetify.VLabel("HBoxLayout 1 - Item 3")
                    with HBoxLayout(classes="bg-secondary", halign="space-around"):
                        vuetify.VLabel("HBoxLayout 2 - Item 1")
                        vuetify.VLabel("HBoxLayout 2 - Item 2")
                        vuetify.VLabel("HBoxLayout 2 - Item 3")
                # [ mixed boxes example 2 end ]

                # [ mixed boxes example 3 ]
                html.P("GridLayout can also contain HBoxLayouts and VBoxLayouts.", classes="text-center")
                with GridLayout(columns=10):
                    with HBoxLayout(classes="bg-primary", column_span=7, halign="space-around"):
                        vuetify.VLabel("HBoxLayout Item 1")
                        vuetify.VLabel("HBoxLayout Item 2")
                    with VBoxLayout(classes="bg-secondary", column_span=3, halign="center"):
                        vuetify.VLabel("VBoxLayout Item 1")
                        vuetify.VLabel("VBoxLayout Item 2")
                # [ mixed boxes example 3 end ]

            vuetify.VCardTitle("Resizable Layouts")
            with html.Div():
                html.P("Drag the boundaries between elements to resize them.")
                with HBoxLayout(id="resizable-hbox", classes="mb-4", gap=8, height=80, resizable=True):
                    html.Div("Left", id="resizable-hbox-1", classes="bg-primary", stretch=True)
                    html.Div(
                        "Middle",
                        v_if="resizable_show_middle",
                        id="resizable-hbox-2",
                        classes="bg-secondary",
                        stretch=True,
                    )
                    html.Div("Right", id="resizable-hbox-3", classes="bg-error", stretch=True)
                # [ resizable layouts example ]
                with HBoxLayout(id="resizable-sidebar", classes="mb-4", height=80, resizable=True):
                    html.Div("Sidebar", id="resizable-sidebar-1", classes="bg-primary", style="width: 200px;")
                    html.Div("Content", id="resizable-sidebar-2", classes="bg-secondary", stretch=True)
                # [ resizable layouts example end ]
                with VBoxLayout(id="resizable-vbox", classes="mb-4", resizable=True):
                    html.Div("Top", id="resizable-vbox-1", classes="bg-primary", stretch=True, style="height: 80px;")
                    html.Div(
                        "Bottom", id="resizable-vbox-2", classes="bg-secondary", stretch=True, style="height: 80px;"
                    )
                with GridLayout(
                    id="resizable-grid", classes="mb-4", columns=3, height=200, resizable=True, valign="stretch"
                ):
                    with html.Div(
                        id="resizable-grid-1",
                        classes="bg-primary",
                        style="height: 0; min-height: 100%; overflow-y: scroll;",
                    ):
                        html.Div("Scrollable", style="height: 500px;")
                    html.Div("Item 2", id="resizable-grid-2", classes="bg-secondary")
                    html.Div("Item 3", id="resizable-grid-3", classes="bg-error")
                    html.Div("Column Span", id="resizable-grid-4", classes="bg-error", column_span=2)
                    html.Div("Item 5", id="resizable-grid-5", classes="bg-primary")
                vuetify.VCheckbox(
                    v_model=("resizable_show_middle", True), id="resizable-show-middle", label="Show middle element"
                )

            vuetify.VCardTitle("Containment Components")
            with GridLayout(columns=3, halign="center", valign="center"):
                InputField(text="Elevated Button", type="button")
                InputField(icon="mdi-ab-testing", type="button")
                InputField(text="Text Button", type="button", variant="text")
                with vuetify.VBtnToggle():
                    InputField(text="Button 1", type="button")
                    InputField(text="Button 2", type="button")
                vuetify.VChip("Chip")
                with vuetify.VDialog(max_width=500):
                    with vuetify.Template(v_slot_activator="{ props }"):
                        InputField(v_bind="props", text="Open Dialog", type="button")
                    with vuetify.Template(v_slot_default=True):
                        with vuetify.VCard(prepend_icon="mdi-test-tube", title="Test Dialog"):
                            vuetify.VCardText("Hello World.")
                            with vuetify.VCardActions():
                                vuetify.VBtn("Action 1")
                                vuetify.VBtn("Action 2")
                with PersistentDialog(v_model="config.dialog_open", max_width=500):
                    vuetify.VCard(title="Dialog")
                InputField(text="Persistent Dialog", type="button", click=self.view_model.open_persistent_dialog)
                with html.Div():
                    html.Span("Divider")
                    vuetify.VDivider()
                with vuetify.VExpansionPanels():
                    vuetify.VExpansionPanel(text="Lorem Ipsum", title="Expansion Panel")
                with vuetify.VList():
                    vuetify.VListItem(subtitle="Lorem Ipsum", title="List Item 1")
                    vuetify.VListItem(subtitle="Lorem Ipsum", title="List Item 2")
                    with vuetify.VListItem(subtitle="Lorem Ipsum", title="List Item 3"):
                        # [ Vuetify class example start ]
                        InputField(text="Button", type="button", classes="pr-1 mt-2")
                        # [ Vuetify class example end ]
                with vuetify.VMenu():
                    with vuetify.Template(v_slot_activator="{ props }"):
                        InputField(v_bind="props", text="Open Menu", type="button")
                    with vuetify.VList():
                        vuetify.VListItem("Menu Item")
                with vuetify.VTooltip(text="Tooltip"):
                    with vuetify.Template(v_slot_activator="{ props }"):
                        InputField(v_bind="props", text="Tooltip", type="button")

            vuetify.VCardTitle("Navigation Components")
            with GridLayout(classes="mb-4", columns=2, valign="center"):
                TabHelper([{"name": "Tab 1"}, {"name": "Tab 2"}, {"name": "Tab 3"}])
                TabHelper([{"name": "Tab 1"}, {"name": "Tab 2"}], direction="vertical")

            vuetify.VCardTitle("Data Selection Widgets")
            with GridLayout(classes="mb-1", columns=2, valign="center"):
                InputField(v_model="ds_params.directory")
                InputField(v_model="ds_params.refresh_rate")
            # The flex-shrink statement forces this component to take a pixel height.
            # Better would be to refactor this gallery code fully to work properly as a full-page application,
            # but until that happens please ignore.
            with VBoxLayout(classes="border-md", height=400, style="flex-shrink: 0 !important"):
                DataSelector(
                    v_model="data_selector.selected_files",
                    chips=True,
                    directory=("ds_params.directory", "/"),
                    subdirectory=("ds_params.subdirectory",),
                    refresh_rate=("ds_params.refresh_rate", 15),
                    resizable=True,
                )
            with GridLayout(classes="mb-1", columns=4, valign="center"):
                InputField(v_model="nds_params.facility")
                InputField(v_model="nds_params.instrument")
                InputField(v_model="nds_params.experiment")
                InputField(v_model="nds_params.allow_custom_directories", type="checkbox")
            with VBoxLayout(classes="border-md", height=400, style="flex-shrink: 0 !important"):
                NeutronDataSelector(
                    v_model="nds_filesystem.selected_files",
                    clear_selection_on_experiment_change=False,
                    extensions=[".h5", ".nxs"],
                    facility=("nds_params.facility", "SNS"),
                    instrument=("nds_params.instrument", "TOPAZ"),
                    experiment=("nds_params.experiment", "IPTS-12132"),
                    show_experiment_filters=False,
                    show_selected_files=("false",),
                    allow_custom_directories=("nds_params.allow_custom_directories", True),
                    chips=True,
                    resizable=True,
                )
            with VBoxLayout(classes="border-md", height=400, style="flex-shrink: 0 !important"):
                try:

                    def handle_click(file_path: str) -> None:
                        print("User clicked action for", file_path)

                    NeutronDataSelector(
                        v_model="nds_oncat.selected_files",
                        data_source="oncat",
                        projection=["indexed.run_number", "metadata.entry.title"],
                        chips=True,
                        action=handle_click,
                    )
                except EnvironmentError:
                    # Unit tests will fail without this in the CI since ONCat vars won't be defined.
                    html.Span(
                        "You must define ONCAT_CLIENT_ID and ONCAT_CLIENT_SECRET in your environment in order "
                        "to test the ONCat backend for NeutronDataSelector."
                    )

            vuetify.VCardTitle("Form Inputs & Controls")
            with GridLayout(columns=3, valign="center"):
                FileUpload(
                    v_model="file_upload.file",
                    base_paths=("/HFIR", "/SNS"),
                    extensions="file_upload.extensions",
                    label="{{ file_upload.label }}",
                    # show_server_files=False,
                )
                with html.Div():
                    InputField(
                        v_model="config.autoscroll",
                        auto_grow=True,
                        classes="mb-2",
                        label="Autoscroll Text Area",
                        max_rows=5,
                        rows=1,
                        type="autoscroll",
                    )
                    InputField(text="Add Line to Autoscroller", type="button", click=self.append_to_autoscroll)
                InputField(type="checkbox", label="Checkbox")
                InputField(type="radio", label="Radio Buttons", inline=True, items=("config.radio_items",))
                InputField(type="file", label="File Upload")
                InputField(
                    type="select",
                    items="['Option 1', 'Option 2']",
                    label="Select",
                )
                InputField(type="slider", label="Slider")
                InputField(type="switch", label="Switch")
                # [ InputField kwargs example start ]
                InputField(type="textarea", auto_grow=True, label="Text Area")
                # [ InputField kwargs example end ]
                InputField(ref="pydantic-field", id="pydantic-field", v_model="config.value")
                InputField(v_model=("config.debounce_rate",))
                InputField(v_model=("config.debounce",), debounce=("config.debounce_rate",))
                InputField(v_model=("config.throttle",), throttle=1000)
                InputField(type="number", label="Number Input")
                RemoteFileInput(
                    v_model="config.selected_file",
                    base_paths=["/run"],
                    extensions=[".pid", ".lock"],
                    input_props={"label": "File Selector"},
                )
                RemoteFileInput(
                    v_model="config.selected_folder",
                    allow_files=False,
                    allow_folders=True,
                    base_paths=["/usr"],
                    input_props={"label": "Folder Selector"},
                )

            vuetify.VCardTitle("Validation")
            with vuetify.VForm():
                with GridLayout(classes="mb-4", columns=3, width=600, valign="center"):
                    InputField(v_model="config.validation_test[0][0]", id="validation-test", type="number")
                    InputField(v_model="config.validation_test[1][0]", type="number")
                    InputField(v_model="config.validation_test[2][0]", type="number")
                    InputField(v_model="config.required_test")
                    InputField(label="Optional Field")
                    InputField(
                        label="Text Only Optional Field",
                        rules=("[(value) => /[0-9]/.test(value) ? 'Field must not contain numbers' : true]",),
                    )
                    InputField(
                        ref="gallery_select",
                        v_model="config.select1",
                        type="select",
                        items="['Option 1', 'Option 2']",
                        label="Required Select",
                        multiple=True,
                    )
                    InputField(
                        v_model="config.select2",
                        type="select",
                        items="['Option 1', 'Option 2']",
                        label="Cross-validated Select",
                        multiple=True,
                    )

            vuetify.VCardTitle("Feedback Components")
            with GridLayout(columns=3, halign="center", valign="center"):
                vuetify.VAlert("Alert")
                with vuetify.VBadge():
                    vuetify.VIcon("mdi-ab-testing", size="x-large")
                vuetify.VProgressCircular(indeterminate=True)
                vuetify.VProgressLinear(indeterminate=True)
                with vuetify.VSnackbar(
                    "Snackbar",
                    v_model="snackbar",
                    timeout=-1,
                ):
                    with vuetify.Template(v_slot_actions=True):
                        InputField(text="Close", type="button", click="snackbar = false")
            html.P("BackgroundWorker (start several at once to see their progress stack)", classes="mt-4")
            with GridLayout(columns=4, halign="center", valign="center"):
                InputField(
                    id="worker-run",
                    text="Run Task",
                    type="button",
                    click=(
                        BackgroundWorker(self.view_model.run_worker, on_result=self.view_model.set_worker_result),
                        "[10]",
                    ),
                )
                InputField(
                    id="worker-cancellable",
                    text="Run Cancellable Task",
                    type="button",
                    click=(
                        BackgroundWorker(
                            self.view_model.run_worker,
                            cancellable=True,
                            on_result=self.view_model.set_worker_result,
                            color="primary",
                        ),
                        "[30]",
                    ),
                )
                InputField(
                    id="worker-fail",
                    text="Run Failing Task",
                    type="button",
                    click=BackgroundWorker(self.view_model.run_failing_worker),
                )
                InputField(
                    id="worker-exit",
                    text="Run Exiting Task",
                    type="button",
                    click=BackgroundWorker(self.view_model.run_exiting_worker),
                )
            html.P("Last result: {{ config.worker_result }}", id="worker-result")

            vuetify.VCardTitle("Visualization Components")
            self.plot = Interactive2DPlot(
                figure=self.create_test_2d_plot(),
                id="interactive-plot",
                __events=["pointerup"],
                pointerup=self.read_plot_signal,
            )
            html.P(f"Selected interval: {{{{ {self.plot.ref}['interval'] }}}}")

            vuetify.VCardTitle("Local Storage")
            with html.Div():
                InputField(
                    v_model="local_storage.value",
                    classes="mb-2 mt-0 mx-auto",
                    id="local-storage-input",
                    label="Local Storage Test",
                    width=400,
                )
                InputField(
                    classes="mr-2",
                    id="local-storage-set",
                    text="Save to LocalStorage",
                    type="button",
                    click=self.set_local_storage,
                )
                InputField(
                    id="local-storage-remove", text="Clear LocalStorage", type="button", click=self.remove_local_storage
                )

            ProgressBar("test")
            ToolOutputWindows("test")
            ExecutionButtons("test")
            ExecutionButtons("test_bindings", stop_btn=("true",), download_btn=False)

    def create_test_2d_plot(self) -> Chart:
        brush = selection_interval(encodings=["x"], name="interval", zoom=False)

        return (
            Chart(data.cars(), title="Interactive 2D Plot")
            .mark_circle()
            .encode(
                X("Horsepower", type="quantitative"),
                Y("Miles_per_Gallon", type="quantitative"),
                color="Origin:N",
            )
            .properties(height=400, width=1000)
            .add_params(brush)
        )

    def read_plot_signal(self) -> None:
        logger.info(f"Interval signal state: {self.plot.get_signal_state('interval')}")

    async def _read_local_storage(self) -> None:
        if self.local_storage:
            self.view_model.set_local_storage(await self.local_storage.get("local_storage_test"))

    def read_local_storage(self) -> None:
        create_task(self._read_local_storage())

    def remove_local_storage(self) -> None:
        if self.local_storage:
            self.local_storage.remove("local_storage_test")

    def set_local_storage(self) -> None:
        if self.local_storage:
            self.local_storage.set("local_storage_test", self.view_model.get_local_storage())

    def append_to_autoscroll(self) -> None:
        self.view_model.append_to_autoscroll("Line added by button\n")


class FullScreenTab:
    """Tab showing MatplotlibFigure in our full-screen layout."""

    def __init__(self, **kwargs: Any) -> None:
        self.create_ui(**kwargs)

    def create_ui(self, **kwargs: Any) -> None:
        with VBoxLayout(stretch=True, **kwargs):
            MplTest()


@TrameApp()
class App(ThemedApp):
    """Root Trame class for defining the UI."""

    def __init__(self, server: Server = None) -> None:
        """Constructor for the App class."""
        try:
            with open(Path(__file__).parent / "vuetify_config.json", "r") as _file:
                vuetify_config = json.load(_file)
                logger.warning(
                    "WARN: Gallery loaded a local Vuetify config. This is only provided as an example and should not "
                    "be used in production."
                )
        except (FileNotFoundError, ValueError):
            vuetify_config = {}
        super().__init__(server=server, vuetify_config_overrides=vuetify_config)

        self.server = get_server(server, client_type="vue3")
        command_signal = blinker.signal(get_signal_id("test", Signal.TOOL_COMMAND))
        command_signal.connect(self._set_state)
        self.create_state()
        self.create_ui()

    @property
    def state(self) -> State:
        return self.server.state

    async def _set_state(self, _sender: Any, command: str) -> None:
        progress_signal = blinker.signal(get_signal_id("test", Signal.PROGRESS))
        outputs_signal = blinker.signal(get_signal_id("test", Signal.OUTPUTS))

        if command == ToolCommand.START:
            await progress_signal.send_async(
                "test_sender",
                state=WorkState.RUNNING,
                details={
                    "message": "",
                    "original_dict": {
                        "test": "longstring longstring longstring longstring longstring",
                        "test2": "value2",
                    },
                },
            )
            await outputs_signal.send_async(
                "test_sender", outputs=ToolOutputs(stdout="test_output", stderr="test_error")
            )
        else:
            await progress_signal.send_async("test_sender", state=WorkState.FINISHED, details={})

    def create_state(self) -> None:
        binding = TrameBinding(self.state)

        self.data_selector_vm = DataSelectorVM(binding)
        self.data_selector_vm.model_bind.connect("data_selector")
        self.data_selector_vm.parameter_bind.connect("ds_params")

        self.neutron_data_selector_vm = NeutronDataSelectorVM(binding)
        self.neutron_data_selector_vm.analysis_bind.connect("nds_filesystem")
        self.neutron_data_selector_vm.oncat_bind.connect("nds_oncat")
        self.neutron_data_selector_vm.parameter_bind.connect("nds_params")

        self.file_upload_vm = FileUploadVM(binding)
        self.file_upload_vm.model_bind.connect("file_upload")

        self.config_vm = ConfigVM(binding)
        self.config_vm.config_bind.connect("config")
        self.config_vm.local_storage_bind.connect("local_storage")

    def create_ui(self) -> None:
        self.state.trame__title = "Widget Gallery"
        with super().create_ui() as layout:
            layout.toolbar_title.set_text("Widget Gallery")

            # [slot child example]
            with layout.actions:
                InputField(text="Text Button", type="button")
            # [slot child example complete]

            TabHelper(
                [
                    {"name": "Components", "content": lambda: ComponentTab(self.config_vm, self.local_storage)},
                    {"name": "Full-screen Layout", "content": lambda: FullScreenTab()},
                    {"name": "Alignment Tests", "content": lambda: AlignmentTab()},
                ],
                v_model="config.active_tab",
                use_app_layout=True,
                classes="pl-6",
            )

            with layout.post_content:
                html.Div("Sticky Bottom Content", classes="text-center w-100")

            return layout
