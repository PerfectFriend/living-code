# CSS Flex Centering Guide

To center content both horizontally and vertically within a container using Flexbox:

## Basic Flex Centering

```css
.container {
    display: flex;
    align-items: center;    /* Vertical centering */
    justify-content: center; /* Horizontal centering */
}
```

## How It Works

- `display: flex` establishes a flex container
- `align-items: center` aligns flex items along the cross axis (vertical by default)
- `justify-content: center` aligns flex items along the main axis (horizontal by default)

## Alternative Approaches

### Using Margin Auto
```css
.container {
    display: flex;
}
.item {
    margin: auto; /* Centers item in both directions */
}
```

### Using Grid (Modern Alternative)
```css
.container {
    display: grid;
    place-items: center; /* Shorthand for align-items:center + justify-content:center */
}
```

## When to Use Which

- **Flexbox**: Good for one-dimensional layouts or when you need alignment control along one axis
- **Grid**: Excellent for two-dimensional layouts
- **Margin auto**: Simple solution when you only need to center a single item

## Common Issues

1. **Container needs dimensions**: For vertical centering to work, the container must have a defined height
2. **Flex items won't stretch**: By default, flex items are sized to their content; use `align-items: stretch` if needed
3. **Wrapping**: With `flex-wrap: wrap`, centering behavior changes per line

## In SuperGuard Context

In the SuperGuard dashboard, we use:
```css
.metric-panel {
    position: absolute;
    height: 62px;  /* Fixed height for vertical centering to work */
    background: #000011;
    color: #fff;
    font-family: monospace;
    font-size: 32.3px;
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: none;
}
```

The fixed height (62px) ensures vertical centering works reliably, and the flex properties center the content both horizontally and vertically within that fixed space.