"""Trame implementation of the GridLayout class."""

from typing import Any, Optional, Union
from warnings import warn

from trame.widgets import html
from trame_client.widgets.core import AbstractElement

from nova.trame._internal.utils import get_widget_kwarg

from .utils import merge_styles


class GridLayout(html.Div):
    """Creates a grid with a specified number of columns."""

    def __init__(
        self,
        columns: int = 1,
        height: Optional[Union[int, str]] = None,
        width: Optional[Union[int, str]] = None,
        halign: Optional[str] = None,
        valign: Optional[str] = None,
        gap: Optional[Union[int, str]] = "0em",
        stretch: bool = False,
        resizable: bool = False,
        **kwargs: Any,
    ) -> None:
        """Constructor for GridLayout.

        Parameters
        ----------
        columns : int
            The number of columns in the grid.
        height : optional[int | str]
            The height of this grid. If an integer is provided, it is interpreted as pixels. If a string is provided,
            the string is treated as a CSS value.
        width : optional[int | str]
            The width of this grid. If an integer is provided, it is interpreted as pixels. If a string is provided,
            the string is treated as a CSS value.
        halign : optional[str]
            The horizontal alignment of items in the grid. See `MDN
            <https://developer.mozilla.org/en-US/docs/Web/CSS/justify-items>`__ for available options.
        valign : optional[str]
            The vertical alignment of items in the grid. See `MDN
            <https://developer.mozilla.org/en-US/docs/Web/CSS/align-items>`__ for available options. Note that this
            parameter is ignored when stretch=True.
        gap : optional[str]
            The gap to place between items (works both horizontally and vertically). Can be any CSS gap value (e.g.
            "4px" or "0.25em"). Defaults to no gap between items.
        stretch : optional[bool]
            If True, then this layout component will stretch to attempt to fill the space of it's parent container.
            Defaults to False.
        resizable : optional[bool]
            If True, then the user can drag the right or bottom edge of a cell to resize the column or row boundary at
            that edge. Sizes are kept in the browser only and reset when the page is reloaded. Grids can't be resized on
            small screens, where they collapse to a single column. Requires ThemedApp. Defaults to False.
        kwargs : Any
            Additional keyword arguments to pass to html.Div.

        Returns
        -------
        None

        Examples
        --------
        Basic usage:

        .. literalinclude:: ../tests/gallery/views/app.py
            :start-after: setup grid
            :end-before: setup grid complete
            :dedent:

        Building a custom left-middle-right layout:

        .. literalinclude:: ../tests/test_layouts.py
            :start-after: setup complex layout example
            :end-before: setup complex layout example complete
            :dedent:
        """
        self._unstyled_children: list[AbstractElement] = []

        classes = kwargs.pop("classes", [])
        if isinstance(classes, list):
            classes = " ".join(classes)

        if stretch:
            if valign:
                warn("Ignoring valign parameter to GridLayout since stretch=True.", stacklevel=1)
            valign = "stretch"
            classes += " flex-1-1 overflow-y-auto"
        else:
            classes += " flex-0-1"

        if resizable:
            classes += " nova-resizable nova-resizable-grid"

        v_show = kwargs.get("v_show", None)
        if v_show:
            classes = (f"{v_show} ? '{classes} d-grid' : '{classes}'",)
        else:
            classes += " d-grid"

        widget_style = self.get_root_styles(columns, height, width, halign, valign, gap)
        user_style = kwargs.pop("style", {})

        super().__init__(classes=classes, style=merge_styles(widget_style, user_style), **kwargs)

    def get_root_styles(
        self,
        columns: int,
        height: Optional[Union[int, str]],
        width: Optional[Union[int, str]],
        halign: Optional[str],
        valign: Optional[str],
        gap: Optional[Union[int, str]],
    ) -> dict[str, str]:
        height = f"{height}px" if isinstance(height, int) else height
        width = f"{width}px" if isinstance(width, int) else width
        gap = f"{gap}px" if isinstance(gap, int) else gap

        styles = {
            "grid-template-columns": f"repeat({columns}, 1fr)",
        }

        if height:
            styles["height"] = height
        if width:
            styles["width"] = width
        if halign:
            styles["justify-items"] = halign
        if valign:
            styles["align-items"] = valign
        if gap:
            styles["gap"] = gap

        return styles

    def get_row_style(self, row_span: int) -> str:
        return f"grid-row-end: span {row_span};"

    def get_column_style(self, column_span: int) -> str:
        return f"grid-column-end: span {column_span};"

    def add_child(self, child: Union[AbstractElement, str]) -> AbstractElement:
        """Add a child to the grid.

        Do not call this directly. Instead, use Trame's `with` syntax, which will call this method internally. This
        method is documented here as a reference for the span parameters.

        Parameters
        ----------
        child : `AbstractElement \
            <https://trame.readthedocs.io/en/latest/core.widget.html#trame_client.widgets.core.AbstractElement>`_ | str
            The child to add to the grid.
        row_span : int
            The number of rows this child should span.
        column_span : int
            The number of columns this child should span.

        Returns
        -------
        None

        Example
        -------
        .. literalinclude:: ../tests/gallery/views/app.py
            :start-after: grid row and column span example
            :end-before: grid row and column span example end
            :dedent:
        """
        if isinstance(child, str):
            child = html.Div(child)

        # trame-client v4 connects a widget to its parent before processing the widget's own kwargs, so the
        # per-child overrides below aren't readable yet. Defer the styling to render time, by which point
        # every child is fully constructed.
        self._unstyled_children.append(child)

        super().add_child(child)

    @property
    def html(self) -> str:
        self._style_children()

        return super().html

    def _style_children(self) -> None:
        while self._unstyled_children:
            child = self._unstyled_children.pop(0)

            if get_widget_kwarg(child, "style") is None:
                child.style = ""
            if get_widget_kwarg(child, "classes") is None:
                child.classes = ""

            row_span = get_widget_kwarg(child, "row_span", 1)
            column_span = get_widget_kwarg(child, "column_span", 1)

            child.style += f"; {self.get_row_style(row_span)} {self.get_column_style(column_span)}"
            child.classes += " d-grid-item"

            halign = get_widget_kwarg(child, "halign")
            if halign is not None:
                child.style += f" justify-self: {halign};"
            stretch = get_widget_kwarg(child, "stretch")
            if stretch is not None:
                if stretch:
                    child.classes += " flex-1-1"
                else:
                    child.classes += " flex-0-1"
            valign = get_widget_kwarg(child, "valign")
            if valign is not None:
                child.style += f" align-self: {valign};"
