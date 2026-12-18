"""Component for reducing boilerplate for defining tabbed views."""

from contextlib import nullcontext
from functools import partial
from typing import Any, Callable, List, Literal, NotRequired, Tuple, TypedDict, Union

from trame.widgets import client, html
from trame.widgets import vuetify3 as vuetify
from trame_client.widgets.core import AbstractElement

from nova.trame._internal.utils import get_state_name, get_state_param
from nova.trame.view.theme import get_app


class Tab(TypedDict):
    """Enforce input format for tabs."""

    name: str
    content: NotRequired[Union[str, Callable[[], AbstractElement]]]


class TabHelper(html.Div):
    """Component for defining tabbed views with reduced boilerplate."""

    def __init__(
        self,
        tab_list: List[Tab],
        v_model: Union[str, Tuple] = "",
        use_app_layout: bool = False,
        rendering_directive: Literal["v_if", "v_show"] = "v_if",
        **kwargs: Any,
    ) -> None:
        """Constructor for TabHelper.

        Parameters
        ----------
        tab_list : List[Tab]
            List of tabs to add to the user interface. The format of each tab is:

            .. code-block:: python

                {"name": "Your Tab Name", "content": tab_content_generator}

            Note that tab_content_generator should be a Python function (anonymous or named) for practical use. String
            support is mainly intended for test purposes.
        v_model : Union[str, Tuple], optional
            The v-model for this component. If unset, nova-trame will manage the state automatically, but you won't be
            able to programmatically control the field in your application.
        use_app_layout : bool, optional
            Whether or not these tabs are connected to the main application layout. This should be True for at most one
            TabHelper in your application. Multiple uses will produce unpredictable results in the user interface.
        rendering_directive : Literal["v_if", "v_show"], optional
            Which Vue directive to use for rendering. "v_if" causes a tab's content to be removed from the user
            interface when the tab isn't selected. "v_show" causes the tab's content to be present, but hidden, when the
            tab isn't selected. https://vuejs.org/guide/essentials/conditional.html#v-if-vs-v-show provides guidance if
            you are unsure.
        kwargs : Any, optional
            All additional keyword arguments will be passed to vuetify.VTabs.

        Returns
        -------
        None
        """
        app_reference = get_app()
        if not app_reference:
            return

        super().__init__()

        if not v_model:
            # Track the active tab in internal state if no v_model provided so conditional rendering still works.
            v_model = f"nova__tabhelper_{self._id}"
            app_reference.state[v_model] = 0

        self._field_name = get_state_param(app_reference.state, v_model)
        self._model_name = get_state_name(self._field_name)

        names = [tab["name"] for tab in tab_list]
        contents = [tab.get("content", html.Div) for tab in tab_list]

        with app_reference.layout.pre_content if use_app_layout else self:
            with client.DeepReactive(self._model_name) if "." in self._field_name else nullcontext():
                with vuetify.VTabs(v_model=self._field_name, **kwargs):
                    for index, name in enumerate(names):
                        vuetify.VTab(name, value=index)

        with app_reference.layout.content if use_app_layout else self:
            for index, content in enumerate(contents):
                if content is None or isinstance(content, str):
                    content = partial(html.Div, content)
                with html.Div(style="display: contents;", **{rendering_directive: f"{self._field_name} == {index}"}):
                    content()
