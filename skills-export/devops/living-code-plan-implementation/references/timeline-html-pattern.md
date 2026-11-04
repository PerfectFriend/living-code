# Timeline HTML Export Pattern

## Core method signature

def export_timeline_html(self, filepath: str) -> None:

## Key structural rules

1. **Static CSS/JS strings**: Extract CSS and JS into separate triple-quoted string variables (`css = """..."""`, `js = """..."""`). Do NOT embed them in f-strings.
2. **f-string only for Python vars**: Use f-string only where Python variables need interpolation (`{len(rows)}`, `{self.state.cycle}`, `{css}`, `{js}`, `{tracks_html}`).
3. **JSON data attributes**: Serialize Python dicts to JSON with `str(dict).replace("'", '"')` for embedding in `data-info='{info_json}'` HTML attributes.
4. **Status color map**: Define `status_color = {"EVOLVED": "#10b981", "EVOLVING": "#f59e0b", "FROZEN": "#3b82f6", "BLOCKED": "#ef4444", "READY": "#6b7280"}` and use `.get(status, "#64748b")`.
5. **Current state marker**: Add ` current` CSS class and `◷` suffix to the current state's track segment.
6. **Hover tooltips**: Vanilla JS `mouseenter`/`mouseleave` on `.track-segment` elements, reading `el.dataset.info` via `JSON.parse()`.

## Test assertions

- HTML file exists after call
- Contains "Elemental Life 2 — Evolution Timeline"
- Contains "track-segment" class markers
- Contains current cycle text (e.g., "Текущий цикл: 6")
- Contains all status colors from legend
- Contains each expected cycle label (e.g., "Цикл 2.4", "Цикл 6.12")
- Contains "tooltip" for JS interactivity