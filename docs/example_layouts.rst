===============
Example Layouts
===============

.. _example_layouts:

----------
GridLayout
----------
By default, each item in a GridLayout will take up one row and one column. This can be changed by setting the row_span and column_span properties of the item.

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: grid row and column span example
    :end-before: grid row and column span example end
    :dedent:

Result:

.. image:: assets/example_layouts/spans.png
    :width: 400
    :alt: GridLayout containings cells that span multiple rows and columns.

--------------------------
GridLayout with whitespace
--------------------------
Trying this with HBoxLayout or VBoxLayout will produce unpredictable behavior.

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: whitespace example
    :end-before: whitespace example end
    :dedent:

Result:

.. image:: assets/example_layouts/whitespace.png
    :width: 400
    :alt: GridLayout containing cells that alternate between cells containing whitespace and content.

--------------------------------
HBoxLayout containing VBoxLayout
--------------------------------

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: mixed boxes example 1
    :end-before: mixed boxes example 1 end
    :dedent:

Result:

.. image:: assets/example_layouts/hbox_vbox.png
    :width: 400
    :alt: HBoxLayout containing VBoxLayouts.

--------------------------------
VBoxLayout containing HBoxLayout
--------------------------------

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: mixed boxes example 2
    :end-before: mixed boxes example 2 end
    :dedent:

Result:

.. image:: assets/example_layouts/vbox_hbox.png
    :width: 400
    :alt: VBoxLayout containing HBoxLayouts.

--------------------------------
GridLayout containing BoxLayouts
--------------------------------

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: mixed boxes example 3
    :end-before: mixed boxes example 3 end
    :dedent:

Result:

.. image:: assets/example_layouts/grid_boxes.png
    :width: 400
    :alt: GridLayout containing BoxLayouts.

-----------------
Resizable layouts
-----------------
GridLayout, HBoxLayout, and VBoxLayout all accept a :code:`resizable` parameter. When it is set to :code:`True`, users can drag the boundaries between the children of the layout to resize them. Layouts are not resizable by default.

.. literalinclude:: ../tests/gallery/views/app.py
    :start-after: resizable layouts example
    :end-before: resizable layouts example end
    :dedent:

Result:

.. image:: assets/example_layouts/resizable.png
    :width: 400
    :alt: Resizable HBoxLayout containing a sidebar and content.

A few things to keep in mind when using this parameter:

* Your application must inherit from :class:`~nova.trame.ThemedApp`, which provides necessary styles and scripts.
* Sizes are only kept in the browser. They are not available to your Python code, and they are reset when the page is reloaded.
* In HBoxLayout and VBoxLayout, children with :code:`stretch=True` share the available space in proportion to the sizes chosen by the user. Other children, such as the sidebar above, keep the size chosen by the user unless there isn't enough space.
* In GridLayout, a boundary can't be dragged where an item spans across it. Grids also can't be resized on small screens (less than 960 pixels wide), where they collapse to a single column.
* Users can't shrink a child below 32 pixels.

:class:`~nova.trame.view.components.DataSelector` and :class:`~nova.trame.view.components.ornl.NeutronDataSelector` also accept this parameter, which allows users to resize the directory browser and the file list:

.. code-block:: python

    DataSelector(v_model="selected_files", directory="/path/to/data", resizable=True)
