"""Unit tests for GridLayout, HBoxLayout, and VBoxLayout."""

from typing import Dict, Generator, List, Tuple, Type, Union

from pytest import approx, fixture, mark
from selenium.webdriver import ActionChains, Firefox
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from trame.widgets import html
from trame.widgets import vuetify3 as vuetify

from nova.trame.view.layouts import GridLayout, HBoxLayout, VBoxLayout

# Elements in the gallery's Resizable Layouts section.
HBOX = ["#resizable-hbox-1", "#resizable-hbox-2", "#resizable-hbox-3"]
HBOX_GAP = 8
WINDOW_WIDTH = 1400
GRID = [f"#resizable-grid-{index}" for index in range(1, 6)]


def get_rect(driver: Firefox, selector: str) -> Dict[str, float]:
    return driver.execute_script(
        "return document.querySelector(arguments[0]).getBoundingClientRect().toJSON();", selector
    )


def get_sizes(driver: Firefox, selectors: List[str], dimension: str = "width") -> List[float]:
    return [get_rect(driver, selector)[dimension] for selector in selectors]


def drag(driver: Firefox, x: float, y: float, dx: int = 0, dy: int = 0) -> None:
    """Press at a position in the viewport, move by an offset, and release. Without an offset this is a click."""
    actions = ActionChains(driver, duration=50)
    pointer = actions.w3c_actions.pointer_action
    pointer.move_to_location(int(x), int(y))
    pointer.pointer_down()
    if dx or dy:
        pointer.move_to_location(int(x + dx / 2), int(y + dy / 2))
        pointer.move_to_location(int(x + dx), int(y + dy))
    pointer.pointer_up()
    actions.perform()


def drag_right_edge(driver: Firefox, selector: str, dx: int) -> None:
    rect = get_rect(driver, selector)
    # Grab just past the edge since a scrollbar can occupy the space before it.
    drag(driver, rect["right"] + 2, rect["top"] + rect["height"] / 2, dx=dx)


def drag_bottom_edge(driver: Firefox, selector: str, dy: int) -> None:
    rect = get_rect(driver, selector)
    drag(driver, rect["left"] + rect["width"] / 2, rect["bottom"] + 2, dy=dy)


def scroll_to(driver: Firefox, selector: str) -> None:
    driver.execute_script("document.querySelector(arguments[0]).scrollIntoView({block: 'center'});", selector)


def set_window_width(driver: Firefox, width: int) -> None:
    driver.set_window_size(width, driver.get_window_size()["height"])
    WebDriverWait(driver, 10).until(lambda _: abs(driver.execute_script("return window.innerWidth;") - width) < 50)


def record_events(driver: Firefox, selector: str) -> None:
    """Record the mouse events received by an element and its descendants. Read them with get_events."""
    driver.execute_script(
        """
        window.nova_test_events = [];
        const events = window.nova_test_events;
        ['mousedown', 'mouseup', 'click'].forEach((type) => {
            document.querySelector(arguments[0]).addEventListener(type, (event) => {
                events.push(`${type} ${event.target.id}`);
            });
        });
        """,
        selector,
    )


def get_events(driver: Firefox) -> List[str]:
    return driver.execute_script("return window.nova_test_events;")


@fixture(autouse=True)
def reset_layouts(driver: Firefox) -> Generator[None, None, None]:
    """Use a desktop-sized window and undo any changes afterwards, since the whole session shares the browser."""
    driver.find_element(By.ID, "resizable-grid")
    window_size = driver.get_window_size()
    set_window_width(driver, WINDOW_WIDTH)
    driver.execute_script(
        """
        window.nova_test_styles = [...document.querySelectorAll('.nova-resizable, .nova-resizable > *')].map(
            (element) => [element, element.getAttribute('style') || '']
        );
        """
    )

    yield

    driver.set_window_size(window_size["width"], window_size["height"])
    driver.execute_script(
        "window.nova_test_styles.forEach(([element, style]) => { element.setAttribute('style', style); });"
    )


def test_grid() -> None:
    with GridLayout(columns=3, stretch=True):
        html.Div("Test 1")
        html.Div("Test 2", row_span=2, column_span=2)


def test_complex_layout() -> None:
    # [ setup complex layout example ]
    class LMRLayout:
        def __init__(self) -> None:
            with GridLayout(rows=1, columns=10, halign="center", valign="center"):
                self.left = html.Div(column_span=2)  # 20% width
                self.middle = html.Div(column_span=5)  # 50% width
                self.right = html.Div(column_span=3)  # 30% width

    my_layout = LMRLayout()
    with my_layout.left:
        vuetify.VBtn("Left Button")
    # [ setup complex layout example complete ]


def test_hbox() -> None:
    with HBoxLayout(stretch=True):
        html.Div("Test 1")
        html.Div("Test 2")


def test_vbox() -> None:
    with VBoxLayout(stretch=True):
        html.Div("Test 1")
        html.Div("Test 2")


def test_style_attributes() -> None:
    # Test dict-typed style
    with GridLayout(style={"height": "40px"}):
        html.Div("Test", style={"height": "100%"})
    with HBoxLayout(style={"height": "40px"}):
        html.Div("Test", style={"height": "100%"})
    with VBoxLayout(style={"height": "40px"}):
        html.Div("Test", style={"height": "100%"})

    # Test string-typed style
    with GridLayout(style="height: 40px"):
        html.Div("Test", style="height: 40px")
    with HBoxLayout(style="height: 40px"):
        html.Div("Test", style="height: 40px")
    with VBoxLayout(style="height: 40px"):
        html.Div("Test", style="height: 40px")


def test_child_overrides_are_rendered() -> None:
    # trame-client v4 only makes a child's kwargs readable after it has been connected to its parent, so the
    # layouts apply halign/valign/stretch/row_span/column_span at render time. Assert on the rendered markup
    # to make sure those overrides still land on the child.
    with GridLayout(columns=3) as grid:
        html.Div("A", row_span=2, column_span=2, halign="center")
        html.Div("B", stretch=True)

    markup = grid.html
    assert "grid-row-end: span 2;" in markup
    assert "grid-column-end: span 2;" in markup
    assert "justify-self: center;" in markup
    assert "flex-1-1" in markup

    with HBoxLayout() as hbox:
        html.Div("C", classes="mine", valign="end", stretch=False)

    markup = hbox.html
    assert "align-self: end;" in markup
    # The child's own classes must be preserved alongside the ones the layout adds.
    assert 'class="mine flex-0-1"' in markup

    # Rendering again must not re-apply the styling.
    assert hbox.html == markup


def test_resizable() -> None:
    layouts: List[Tuple[Type[Union[GridLayout, HBoxLayout, VBoxLayout]], str]] = [
        (GridLayout, "nova-resizable nova-resizable-grid"),
        (HBoxLayout, "nova-resizable nova-resizable-row"),
        (VBoxLayout, "nova-resizable nova-resizable-column"),
    ]

    for layout, classes in layouts:
        assert "nova-resizable" not in layout().html
        assert classes in layout(resizable=True).html
        # v_show turns the classes into a JavaScript expression.
        assert classes in layout(resizable=True, v_show="test").html


def test_resize_hbox(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-hbox")
    first, second, third = get_sizes(driver, HBOX)

    drag_right_edge(driver, HBOX[0], 100)
    assert get_sizes(driver, HBOX) == approx([first + 100, second - 100, third], abs=1)

    drag_right_edge(driver, HBOX[1], -50)
    assert get_sizes(driver, HBOX) == approx([first + 100, second - 150, third + 50], abs=1)


def test_resize_hbox_minimum_size(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-hbox")
    first, second, third = get_sizes(driver, HBOX)

    drag_right_edge(driver, HBOX[0], -int(first))
    assert get_sizes(driver, HBOX) == approx([32, first + second - 32, third], abs=1)


def test_resize_hbox_adapts_to_window(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-hbox")
    drag_right_edge(driver, HBOX[0], 100)
    drag_right_edge(driver, HBOX[1], -50)
    original = get_sizes(driver, HBOX)

    for width in [WINDOW_WIDTH - 300, WINDOW_WIDTH + 300]:
        set_window_width(driver, width)

        sizes = get_sizes(driver, HBOX)
        available = get_rect(driver, "#resizable-hbox")["width"] - 2 * HBOX_GAP
        assert sum(sizes) == approx(available, abs=1)
        assert sizes == approx([size * available / sum(original) for size in original], abs=1)


def test_resize_hbox_adapts_to_children(driver: Firefox) -> None:
    def toggle_middle() -> None:
        driver.execute_script("document.querySelector('#resizable-show-middle').click();")

    def is_middle_shown() -> bool:
        return driver.execute_script("return document.querySelector('#resizable-hbox-2') !== null;")

    scroll_to(driver, "#resizable-hbox")
    drag_right_edge(driver, HBOX[0], 100)
    drag_right_edge(driver, HBOX[1], -50)
    width = get_rect(driver, "#resizable-hbox")["width"]

    toggle_middle()
    try:
        WebDriverWait(driver, 10).until(lambda _: not is_middle_shown())
        assert sum(get_sizes(driver, [HBOX[0], HBOX[2]])) == approx(width - HBOX_GAP, abs=1)
    finally:
        toggle_middle()

    WebDriverWait(driver, 10).until(lambda _: is_middle_shown())
    assert sum(get_sizes(driver, HBOX)) == approx(width - 2 * HBOX_GAP, abs=1)


def test_resize_hbox_without_stretch(driver: Firefox) -> None:
    sidebar = ["#resizable-sidebar-1", "#resizable-sidebar-2"]
    scroll_to(driver, "#resizable-sidebar")

    drag_right_edge(driver, sidebar[0], 80)
    assert get_sizes(driver, sidebar)[0] == approx(280, abs=1)

    # Only the child that stretches should react to changes in the window size.
    set_window_width(driver, WINDOW_WIDTH - 300)
    sizes = get_sizes(driver, sidebar)
    assert sizes[0] == approx(280, abs=1)
    assert sum(sizes) == approx(get_rect(driver, "#resizable-sidebar")["width"], abs=1)


def test_resize_vbox(driver: Firefox) -> None:
    vbox = ["#resizable-vbox-1", "#resizable-vbox-2"]
    scroll_to(driver, "#resizable-vbox")
    height = get_rect(driver, "#resizable-vbox")["height"]

    drag_bottom_edge(driver, vbox[0], 30)
    assert get_sizes(driver, vbox, "height") == approx([110, 50], abs=1)
    # This layout gets its height from its children, so it must not collapse.
    assert get_rect(driver, "#resizable-vbox")["height"] == approx(height, abs=1)


def test_resize_grid(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-grid")
    widths = get_sizes(driver, GRID)
    height = get_rect(driver, GRID[0])["height"]

    drag_right_edge(driver, GRID[0], 60)
    resized = [widths[0] + 60, widths[1] - 60, *widths[2:]]
    assert get_sizes(driver, GRID) == approx(resized, abs=1)

    # The same boundary can't be grabbed where an item spans across it.
    first, spanning = get_rect(driver, GRID[0]), get_rect(driver, GRID[3])
    drag(driver, first["right"], spanning["top"] + spanning["height"] / 2, dx=60)
    assert get_sizes(driver, GRID) == approx(resized, abs=1)

    drag_bottom_edge(driver, GRID[1], 30)
    assert get_sizes(driver, [GRID[0], GRID[3]], "height") == approx([height + 30, height - 30], abs=1)


def test_resize_collapsed_grid(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-grid")
    drag_right_edge(driver, GRID[0], 60)
    drag_bottom_edge(driver, GRID[1], 30)
    widths, heights = get_sizes(driver, GRID), get_sizes(driver, GRID, "height")

    set_window_width(driver, 800)
    scroll_to(driver, "#resizable-grid")
    assert len({get_rect(driver, selector)["left"] for selector in GRID}) == 1
    collapsed_heights = get_sizes(driver, GRID, "height")
    drag_bottom_edge(driver, GRID[1], 15)
    assert get_sizes(driver, GRID, "height") == approx(collapsed_heights, abs=1)

    # Dragging while the grid is collapsed must not affect the sizes used on larger screens.
    set_window_width(driver, WINDOW_WIDTH)
    assert get_sizes(driver, GRID) == approx(widths, abs=1)
    assert get_sizes(driver, GRID, "height") == approx(heights, abs=1)


@mark.parametrize("offset, target", [(-4, "resizable-sidebar-1"), (4, "resizable-sidebar-2")])
def test_resize_allows_click_near_boundary(driver: Firefox, offset: int, target: str) -> None:
    scroll_to(driver, "#resizable-sidebar")
    record_events(driver, "#resizable-sidebar")
    # Make the elements focusable, since holding back the press would otherwise prevent the focus from moving.
    driver.execute_script("document.getElementById(arguments[0]).setAttribute('tabindex', '0');", target)
    rect = get_rect(driver, "#resizable-sidebar-1")

    drag(driver, rect["right"] + offset, rect["top"] + rect["height"] / 2)

    assert get_events(driver) == [f"mousedown {target}", f"mouseup {target}", f"click {target}"]
    assert driver.execute_script("return document.activeElement.id;") == target
    assert get_rect(driver, "#resizable-sidebar-1")["width"] == approx(rect["width"], abs=1)


def test_resize_does_not_click(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-sidebar")
    record_events(driver, "#resizable-sidebar")

    drag_right_edge(driver, "#resizable-sidebar-1", 50)

    assert get_rect(driver, "#resizable-sidebar-1")["width"] == approx(250, abs=1)
    assert get_events(driver) == []


def test_resize_ignores_scrollbar(driver: Firefox) -> None:
    scroll_to(driver, "#resizable-grid")
    scrollbar_width = driver.execute_script(
        "const item = document.querySelector(arguments[0]); return item.offsetWidth - item.clientWidth;", GRID[0]
    )
    assert scrollbar_width > 4
    rect = get_rect(driver, GRID[0])

    drag(driver, rect["right"] - 4, rect["top"] + rect["height"] / 2, dx=60)

    assert get_rect(driver, GRID[0])["width"] == approx(rect["width"], abs=1)


@mark.parametrize("index", [0, 1], ids=["DataSelector", "NeutronDataSelector"])
def test_resize_data_selectors(driver: Firefox, index: int) -> None:
    def get_panes() -> List[Dict[str, float]]:
        return driver.execute_script(
            """
            const grid = document.querySelectorAll('.nova-data-selector > .nova-resizable-grid')[arguments[0]];
            grid.scrollIntoView({block: 'center'});
            return [...grid.children].map((pane) => pane.getBoundingClientRect().toJSON());
            """,
            index,
        )

    directories, files = get_panes()

    drag(driver, files["left"] + 2, files["top"] + files["height"] / 2, dx=-100)

    assert [pane["width"] for pane in get_panes()] == approx([directories["width"] - 100, files["width"] + 100], abs=1)
