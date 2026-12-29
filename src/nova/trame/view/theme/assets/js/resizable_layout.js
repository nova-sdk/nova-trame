// Drag-to-resize support for HBoxLayout, VBoxLayout and GridLayout when they are created with resizable=True.
//
// The layouts only mark their root element with a class (nova-resizable plus nova-resizable-row/-column/-grid). All
// of the behaviour lives here in delegated, document-level pointer listeners so that we never insert DOM nodes into
// Vue-managed elements. Sizes are written as inline styles and only live in the browser.
class ResizableLayoutManager {
    constructor() {
        // Distance in pixels from a boundary at which the pointer can grab it.
        this.threshold = 6
        // Distance in pixels that the pointer has to move before a press becomes a drag instead of a click.
        this.dragThreshold = 3
        // Smallest size in pixels that a resize can shrink an item or track to.
        this.minSize = 32

        this.hover = null
        this.drag = null
        this.indicator = null

        document.addEventListener('pointermove', (event) => this.onPointerMove(event), true)
        document.addEventListener('pointerdown', (event) => this.onPointerDown(event), true)
        document.addEventListener('pointerup', (event) => this.onPointerUp(event), true)
        document.addEventListener('pointercancel', (event) => this.onPointerUp(event), true)
        document.documentElement.addEventListener('pointerleave', () => this.clearHover())
        window.addEventListener('blur', () => this.clearHover())
    }

    // Hit testing

    findHit(event) {
        // Walk outwards so that the innermost resizable layout under the pointer wins.
        let element = event.target instanceof Element ? event.target : null
        if (element && this.isOverScrollbar(element, event.clientX, event.clientY)) {
            return null
        }

        while (element) {
            if (element.classList.contains('nova-resizable')) {
                const hit = this.hitTest(element, event.clientX, event.clientY)
                if (hit) {
                    return hit
                }
            }
            element = element.parentElement
        }

        return null
    }

    isOverScrollbar(element, x, y) {
        // The browser reports the scrolling element itself as the target when the pointer is over its scrollbar.
        const style = window.getComputedStyle(element)
        if (![style.overflowX, style.overflowY].some((overflow) => overflow === 'auto' || overflow === 'scroll')) {
            return false
        }

        // Scrollbars sit between the client area and the border. Overlay scrollbars take up no space and so can't be
        // detected here.
        const rect = element.getBoundingClientRect()
        const left = rect.left + element.clientLeft
        const top = rect.top + element.clientTop
        const insideBorders =
            x >= rect.left + parseFloat(style.borderLeftWidth) &&
            x < rect.right - parseFloat(style.borderRightWidth) &&
            y >= rect.top + parseFloat(style.borderTopWidth) &&
            y < rect.bottom - parseFloat(style.borderBottomWidth)
        const insideClientArea =
            x >= left && x < left + element.clientWidth && y >= top && y < top + element.clientHeight

        return insideBorders && !insideClientArea
    }

    hitTest(container, x, y) {
        if (container.classList.contains('nova-resizable-row')) {
            return this.hitTestFlex(container, x, y, 'row')
        }
        if (container.classList.contains('nova-resizable-column')) {
            return this.hitTestFlex(container, x, y, 'column')
        }
        if (container.classList.contains('nova-resizable-grid')) {
            // The stylesheet overrides the grid's tracks on small screens, so a drag there would have no visible effect
            // and would save the collapsed sizes over the ones used on larger screens.
            if (window.getComputedStyle(container).getPropertyValue('--nova-grid-collapsed').trim() === '1') {
                return null
            }

            return this.hitTestGrid(container, x, y, 'column') || this.hitTestGrid(container, x, y, 'row')
        }

        return null
    }

    visibleChildren(container) {
        return Array.from(container.children).filter((child) => child.getClientRects().length > 0)
    }

    hitTestFlex(container, x, y, axis) {
        const horizontal = axis === 'row'
        const children = this.visibleChildren(container)

        for (let i = 0; i < children.length - 1; i++) {
            const a = children[i].getBoundingClientRect()
            const b = children[i + 1].getBoundingClientRect()
            const aEnd = horizontal ? a.right : a.bottom
            const bStart = horizontal ? b.left : b.top
            const along = horizontal ? x : y
            const crossStart = Math.min(horizontal ? a.top : a.left, horizontal ? b.top : b.left)
            const crossEnd = Math.max(horizontal ? a.bottom : a.right, horizontal ? b.bottom : b.right)
            const across = horizontal ? y : x

            if (
                along >= aEnd - this.threshold &&
                along <= Math.max(aEnd, bStart) + this.threshold &&
                across >= crossStart &&
                across <= crossEnd
            ) {
                return {
                    container,
                    mode: 'flex',
                    axis,
                    first: children[i],
                    second: children[i + 1],
                    position: (aEnd + Math.max(aEnd, bStart)) / 2,
                    crossStart,
                    crossEnd,
                }
            }
        }

        return null
    }

    parseTracks(value) {
        // Computed grid-template-* values resolve to a space-separated list of pixel sizes (e.g. "120px 240.5px").
        if (!value || value === 'none') {
            return []
        }

        return value
            .split(/\s+/)
            .map((track) => parseFloat(track))
            .filter((track) => !isNaN(track))
    }

    gridGeometry(container, axis) {
        const style = window.getComputedStyle(container)
        const rect = container.getBoundingClientRect()
        const horizontal = axis === 'column'

        const tracks = this.parseTracks(horizontal ? style.gridTemplateColumns : style.gridTemplateRows)
        const gap = parseFloat(horizontal ? style.columnGap : style.rowGap) || 0
        const origin = horizontal
            ? rect.left + container.clientLeft + parseFloat(style.paddingLeft) - container.scrollLeft
            : rect.top + container.clientTop + parseFloat(style.paddingTop) - container.scrollTop

        // boundaries[k] is the center of the gap between track k and track k + 1.
        const boundaries = []
        let offset = origin
        for (let k = 0; k < tracks.length - 1; k++) {
            offset += tracks[k]
            boundaries.push(offset + gap / 2)
            offset += gap
        }

        return { tracks, gap, boundaries, rect }
    }

    hitTestGrid(container, x, y, axis) {
        const horizontal = axis === 'column'
        const { tracks, gap, boundaries, rect } = this.gridGeometry(container, axis)
        const along = horizontal ? x : y
        const across = horizontal ? y : x

        if (across < (horizontal ? rect.top : rect.left) || across > (horizontal ? rect.bottom : rect.right)) {
            return null
        }

        for (let k = 0; k < boundaries.length; k++) {
            const boundary = boundaries[k]
            if (Math.abs(along - boundary) > this.threshold + gap / 2) {
                continue
            }

            // Only allow grabbing a boundary where it is actually an edge of the cell under the pointer, not where
            // it passes through the middle of an item that spans across it.
            const straddled = this.visibleChildren(container).some((child) => {
                const r = child.getBoundingClientRect()
                const start = horizontal ? r.left : r.top
                const end = horizontal ? r.right : r.bottom
                const crossStart = horizontal ? r.top : r.left
                const crossEnd = horizontal ? r.bottom : r.right

                return (
                    across >= crossStart &&
                    across <= crossEnd &&
                    start < boundary - this.threshold - gap / 2 &&
                    end > boundary + this.threshold + gap / 2
                )
            })
            if (straddled) {
                continue
            }

            return {
                container,
                mode: 'grid',
                axis,
                index: k,
                tracks,
                position: boundary,
                crossStart: horizontal ? rect.top : rect.left,
                crossEnd: horizontal ? rect.bottom : rect.right,
            }
        }

        return null
    }

    // Feedback

    isHorizontal(hit) {
        return (hit.mode === 'flex' && hit.axis === 'row') || (hit.mode === 'grid' && hit.axis === 'column')
    }

    showIndicator(hit, active) {
        if (!this.indicator) {
            this.indicator = document.createElement('div')
            this.indicator.className = 'nova-resize-indicator'
            // Append inside the Vuetify application, when present, so that theme CSS variables are available.
            const root = document.querySelector('.v-application') || document.body
            root.appendChild(this.indicator)
        }

        const horizontal = this.isHorizontal(hit)
        const size = 4
        const style = this.indicator.style
        if (horizontal) {
            style.left = `${hit.position - size / 2}px`
            style.top = `${hit.crossStart}px`
            style.width = `${size}px`
            style.height = `${hit.crossEnd - hit.crossStart}px`
        } else {
            style.left = `${hit.crossStart}px`
            style.top = `${hit.position - size / 2}px`
            style.width = `${hit.crossEnd - hit.crossStart}px`
            style.height = `${size}px`
        }

        this.indicator.classList.add('nova-resize-indicator--visible')
        this.indicator.classList.toggle('nova-resize-indicator--active', active)

        const root = document.documentElement
        root.classList.toggle('nova-resize-cursor-col', horizontal)
        root.classList.toggle('nova-resize-cursor-row', !horizontal)
    }

    hideIndicator() {
        if (this.indicator) {
            this.indicator.classList.remove('nova-resize-indicator--visible', 'nova-resize-indicator--active')
        }
        document.documentElement.classList.remove('nova-resize-cursor-col', 'nova-resize-cursor-row')
    }

    clearHover() {
        if (this.drag) {
            return
        }

        this.hover = null
        this.hideIndicator()
    }

    // Dragging

    onPointerMove(event) {
        if (this.drag) {
            this.updateDrag(event)
            return
        }

        if (event.buttons !== 0) {
            // Don't interfere with drags that started elsewhere (e.g. text selection).
            this.clearHover()
            return
        }

        this.hover = this.findHit(event)
        if (this.hover) {
            this.showIndicator(this.hover, false)
        } else {
            this.hideIndicator()
        }
    }

    onPointerDown(event) {
        if (event.button !== 0) {
            return
        }

        // Touch and pen don't hover, so test the pointer location again here.
        const hit = this.findHit(event)
        if (!hit) {
            return
        }

        // This holds back the mousedown event so that dragging doesn't also operate whatever is under the pointer. If the
        // press turns out to be a click, then onPointerUp sends it after all.
        event.preventDefault()
        event.stopPropagation()

        const horizontal = this.isHorizontal(hit)
        this.drag = {
            hit,
            moved: false,
            target: event.target,
            pointerId: event.pointerId,
            start: horizontal ? event.clientX : event.clientY,
            horizontal,
        }

        if (hit.mode === 'flex') {
            const a = hit.first.getBoundingClientRect()
            const b = hit.second.getBoundingClientRect()
            this.drag.firstSize = horizontal ? a.width : a.height
            this.drag.secondSize = horizontal ? b.width : b.height
            this.drag.items = this.measureFlexItems(hit.container, horizontal)
        }

        document.body.classList.add('nova-resizing')
        this.showIndicator(hit, true)
    }

    startDrag(drag) {
        drag.moved = true

        // Capturing redirects the click event to the container, so this has to wait until we know it isn't a click.
        try {
            drag.hit.container.setPointerCapture(drag.pointerId)
        } catch (e) {
            // Capture is a nicety; the document-level listeners still see the events without it.
        }
    }

    replayPress(target, event) {
        // Some components, such as Vuetify's selects, respond to mousedown instead of click.
        const send = (type) =>
            target.dispatchEvent(
                new MouseEvent(type, {
                    bubbles: true,
                    cancelable: true,
                    composed: true,
                    view: window,
                    detail: 1,
                    button: 0,
                    buttons: type === 'mousedown' ? 1 : 0,
                    clientX: event.clientX,
                    clientY: event.clientY,
                    screenX: event.screenX,
                    screenY: event.screenY,
                    altKey: event.altKey,
                    ctrlKey: event.ctrlKey,
                    metaKey: event.metaKey,
                    shiftKey: event.shiftKey,
                })
            )

        // Browsers don't move the focus for simulated events. As with a real press, a handler can prevent this.
        if (send('mousedown')) {
            const focusable = target.closest(
                'input, textarea, select, button, a[href], [tabindex], [contenteditable="true"]'
            )
            if (focusable) {
                focusable.focus({ preventScroll: true })
            } else if (document.activeElement) {
                document.activeElement.blur()
            }
        }
        send('mouseup')
    }

    suppressNextClick() {
        // Releasing a drag still produces a click, which would trigger any click handlers around the layout.
        const suppress = (event) => {
            event.preventDefault()
            event.stopPropagation()
        }
        window.addEventListener('click', suppress, { capture: true, once: true })
        setTimeout(() => window.removeEventListener('click', suppress, true), 0)
    }

    clampPair(first, second, delta) {
        const total = first + second
        const min = Math.min(this.minSize, total / 2)
        const newFirst = Math.min(Math.max(first + delta, min), total - min)

        return [newFirst, total - newFirst]
    }

    measureFlexItems(container, horizontal) {
        const sides = horizontal ? ['Left', 'Right'] : ['Top', 'Bottom']

        return this.visibleChildren(container).map((element) => {
            const rect = element.getBoundingClientRect()
            const style = window.getComputedStyle(element)

            return {
                element,
                size: horizontal ? rect.width : rect.height,
                // Padding and borders take up space before flex-grow is applied, so they can't be part of the weight.
                frame: sides.reduce(
                    (sum, side) =>
                        sum + parseFloat(style[`padding${side}`]) + parseFloat(style[`border${side}Width`]),
                    0
                ),
                grows: parseFloat(style.flexGrow) > 0,
            }
        })
    }

    resizeFlexItems(drag, first, second) {
        const { container, first: firstElement, second: secondElement } = drag.hit
        const items = drag.items.map((item) => {
            let size = item.size
            if (item.element === firstElement) {
                size = first
            } else if (item.element === secondElement) {
                size = second
            }

            return { ...item, size, weight: Math.max(size - item.frame, 1) }
        })
        // Scale the weights so that the smallest is 1. If they summed to less than 1 after a sibling is removed, then
        // the remaining items wouldn't fill the container.
        const minWeight = Math.min(...items.filter((item) => item.grows).map((item) => item.weight))

        const apply = () => {
            items.forEach(({ element, size, weight, grows }) => {
                // Items that stretch share the container proportionally so that they adapt when it is resized or when
                // siblings come and go. All of them need a weight, not just the pair being dragged. Items that don't
                // stretch keep the size they were given.
                const flex = grows
                    ? `${weight / minWeight} 1 ${drag.contentSized ? `${size}px` : '0px'}`
                    : `0 1 ${size}px`
                // Vuetify's flex utility classes use !important, so the inline sizes must as well.
                element.style.setProperty('flex', flex, 'important')
            })
        }
        const containerSize = () => {
            const rect = container.getBoundingClientRect()
            return drag.horizontal ? rect.width : rect.height
        }

        if (drag.contentSized === undefined) {
            // A container that is sized by its content would collapse if its items had no flex-basis.
            const before = containerSize()
            drag.contentSized = false
            apply()
            drag.contentSized = Math.abs(containerSize() - before) > 0.5
            if (!drag.contentSized) {
                return
            }
        }

        apply()
    }

    updateDrag(event) {
        const drag = this.drag
        const hit = drag.hit
        const delta = (drag.horizontal ? event.clientX : event.clientY) - drag.start

        if (!drag.moved) {
            if (Math.abs(delta) < this.dragThreshold) {
                return
            }
            this.startDrag(drag)
        }

        if (hit.mode === 'flex') {
            const [first, second] = this.clampPair(drag.firstSize, drag.secondSize, delta)
            this.resizeFlexItems(drag, first, second)

            const a = hit.first.getBoundingClientRect()
            const b = hit.second.getBoundingClientRect()
            const aEnd = drag.horizontal ? a.right : a.bottom
            const bStart = drag.horizontal ? b.left : b.top
            hit.position = (aEnd + Math.max(aEnd, bStart)) / 2
        } else {
            const tracks = hit.tracks.slice()
            const k = hit.index
            ;[tracks[k], tracks[k + 1]] = this.clampPair(hit.tracks[k], hit.tracks[k + 1], delta)

            if (hit.axis === 'column') {
                // Proportional fr values keep the grid responsive to changes in its width. minmax(0, ...) lets a
                // column shrink below the min-content size of its items.
                hit.container.style.gridTemplateColumns = tracks.map((t) => `minmax(0, ${t}fr)`).join(' ')
            } else {
                hit.container.style.gridTemplateRows = tracks.map((t) => `${t}px`).join(' ')
            }

            const geometry = this.gridGeometry(hit.container, hit.axis)
            hit.position = geometry.boundaries[k]
        }

        this.showIndicator(hit, true)
    }

    onPointerUp(event) {
        if (!this.drag || event.pointerId !== this.drag.pointerId) {
            return
        }

        const { hit, moved, target } = this.drag
        this.drag = null
        document.body.classList.remove('nova-resizing')
        this.hideIndicator()

        if (!moved) {
            if (event.type === 'pointerup') {
                this.replayPress(target, event)
            }
            return
        }

        try {
            hit.container.releasePointerCapture(event.pointerId)
        } catch (e) {
            // Already released.
        }
        if (event.type === 'pointerup') {
            this.suppressNextClick()
        }

        // Some embedded views (e.g. Plotly with autosize) only relayout on window resizes.
        window.dispatchEvent(new Event('resize'))
    }
}

if (!window.nova_resizer) {
    window.nova_resizer = new ResizableLayoutManager()
}
