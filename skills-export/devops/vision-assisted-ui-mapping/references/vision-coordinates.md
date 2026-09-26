# Tips for Getting Coordinates from Vision Model

When asking the vision model to identify UI elements for image mapping:

## Effective Prompts
- "Return bounding box coordinates (x1,y1,x2,y2) for each button in the left menu, starting from top to bottom."
- "For each clickable area, provide the top-left and bottom-right pixel coordinates."
- "Identify the dashboard button at the very top and give its coordinates."

## Coordinate Format
Always request coordinates in this order: x1,y1,x2,y2 where:
- x1 = left edge (pixels from left)
- y1 = top edge (pixels from top)  
- x2 = right edge (pixels from left)
- y2 = bottom edge (pixels from top)

## Verification
After receiving coordinates, verify by:
1. Checking that known dimensions match (e.g., if you know a button should be ~50px tall, verify y2-y1 ≈ 50)
2. Ensuring coordinates are within image bounds (0 to width, 0 to height)
3. Confirming ordering makes sense (x2 > x1, y2 > y1)

## Common Issues
- Model may return coordinates for the wrong element if description is ambiguous
- Coordinates may be off by a few pixels due to anti-aliasing or shadow effects
- Some models normalize coordinates to 0-1 range; always confirm pixel coordinates are expected

## Example Workflow
1. Ask: "Give me bounding boxes for all 8 menu buttons in the image, ordered top to bottom."
2. Receive: Button 1: 102,0,230,50; Button 2: 102,55,230,135; etc.
3. If unsure about one, ask for clarification on that specific element.