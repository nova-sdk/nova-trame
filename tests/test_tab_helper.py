"""Unit tests for TabHelper."""

from trame.app import get_server
from trame.widgets import html
from trame.widgets import vuetify3 as vuetify
from trame_server.core import Server

from nova.trame.view.components import TabHelper
from nova.trame.view.theme import ThemedApp


def test_tab_helper() -> None:
    class MyTrameApp(ThemedApp):
        def __init__(self, server: Server = None) -> None:
            server = get_server(None, client_type="vue3")
            super().__init__(server=server)
            self.create_ui()

        def create_ui(self) -> None:
            with super().create_ui() as layout:
                with layout.content:
                    tab_helper = TabHelper(
                        [
                            {"name": "Tab 1", "content": lambda: html.Span("Tab 1 Content")},
                            {"name": "Tab 2", "content": "Tab 2 Content"},
                        ],
                        v_model="test",
                    )

                    assert len(tab_helper.children) == 3
                    assert isinstance(tab_helper.children[0], vuetify.VTabs)
                    assert [tab.children[0] for tab in tab_helper.children[0].children] == ["Tab 1", "Tab 2"]
                    assert isinstance(tab_helper.children[1].children[0], html.Span)
                    assert tab_helper.children[1].children[0].children[0] == "Tab 1 Content"
                    assert isinstance(tab_helper.children[2].children[0], html.Div)
                    assert tab_helper.children[2].children[0].children[0] == "Tab 2 Content"

    MyTrameApp()


def test_tab_helper_default_v_model() -> None:
    class MyTrameApp(ThemedApp):
        def __init__(self, server: Server = None) -> None:
            server = get_server(None, client_type="vue3")
            super().__init__(server=server)
            self.create_ui()

        def create_ui(self) -> None:
            with super().create_ui() as layout:
                with layout.content:
                    tab_helper = TabHelper([{"name": "Tab 1"}, {"name": "Tab 2"}])

                    assert self.state[tab_helper._model_name] == 0

    MyTrameApp()


def test_tab_helper_rendering_directives() -> None:
    class MyTrameApp(ThemedApp):
        def __init__(self, server: Server = None) -> None:
            server = get_server(None, client_type="vue3")
            super().__init__(server=server)
            self.create_ui()

        def create_ui(self) -> None:
            with super().create_ui() as layout:
                with layout.content:
                    tab_helper = TabHelper(
                        [{"name": "Tab 1", "content": "Tab 1 Content"}, {"name": "Tab 2", "content": "Tab 2 Content"}]
                    )

                    assert tab_helper.children[1].v_if is not None and tab_helper.children[1].v_show is None
                    assert tab_helper.children[2].v_if is not None and tab_helper.children[2].v_show is None

                    tab_helper = TabHelper(
                        [{"name": "Tab 1", "content": "Tab 1 Content"}, {"name": "Tab 2", "content": "Tab 2 Content"}],
                        rendering_directive="v_show",
                    )

                    assert tab_helper.children[1].v_if is None and tab_helper.children[1].v_show is not None
                    assert tab_helper.children[2].v_if is None and tab_helper.children[2].v_show is not None

    MyTrameApp()


def test_tab_helper_app_layout() -> None:
    class MyTrameApp(ThemedApp):
        def __init__(self, server: Server = None) -> None:
            server = get_server(None, client_type="vue3")
            super().__init__(server=server)
            self.create_ui()

        def create_ui(self) -> None:
            with super().create_ui() as layout:
                tab_helper = TabHelper([{"name": "Tab 1"}, {"name": "Tab 2"}], v_model="test", use_app_layout=True)

                assert len(tab_helper.children) == 0
                assert isinstance(layout.pre_content.children[-1], vuetify.VTabs)
                assert len(layout.content.children) == 2

    MyTrameApp()
