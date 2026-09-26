# Login Page Customization Guide

This document details how to customize the SuperGuard login page to match the onboarding background with semi-transparent overlay and hacker-style text.

## Background Image
- The background image is set via `<img id="bg-img" src="/onboarding-bg.jpg" ...>` in `src/pages/Login.tsx`.
- Ensure the image exists in `public/onboarding-bg.jpg` (or adjust path).
- Style uses `objectFit: 'cover'` to fill the viewport while maintaining aspect ratio.

## Grey Overlay
- A semi-transparent grey overlay is added behind the input fields to improve readability.
- Added as a div with style:
  ```jsx
  <div style={{ 
    position: 'absolute', 
    top: 0, 
    left: 0, 
    width: '100%', 
    height: '100%', 
    backgroundColor: 'rgba(0,0,0,0.5)' 
  }}></div>
  ```
- Placed immediately after the background image and before the input containers.

## Input Field Styling
- Username and password inputs are styled via CSS-in-JS in the `dangerouslySetInnerHTML` style block.
- Key properties:
  - `background: transparent !important;`
  - `border: none !important;`
  - `color: #00ff41 !important;` (hacker green)
  - `font-family: 'Courier New', monospace !important;`
  - `text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41 !important;`
  - `letter-spacing: 0.05em !important;`
  - Outline and box-shadow removed.
  - Placeholder text made transparent.
  - Autofill overrides to prevent yellow background in WebKit.

## Title and Subtitle
- **Title**: Set in `public/index.html` within the `<title>` tag. Changed from "SuperGuard Dashboard" to "Super Guardian AI".
- **Subtitle**: Currently not implemented in the login page. To add:
  1. Add a new div element in `Login.tsx` with absolute positioning (use GIMP coordinates if needed).
  2. Style similarly to inputs but adjust font size and color.
  3. Example subtitle text: "Autonomous AI Alarm System".

## Eye Toggle and Register Button
- The eye toggle (password visibility) and register button are positioned using absolute coordinates derived from GIMP mockup.
- Both have `background: transparent`, `border: none`, and custom `aria-label` for accessibility.

## Hacker Status Bar
- Fixed bottom bar shows status messages or lockout timers.
- Uses same green color and text-shadow as inputs.

## Verification
After making changes:
1. Restart the dashboard dev server (`npm run dev`).
2. Visit `http://localhost:3000/login`.
3. Confirm:
   - Background image covers screen.
   - Grey overlay is visible (adjust opacity if needed).
   - Inputs have hacker-green text with shadow.
   - Title in browser tab matches `index.html`.
   - No unintended white boxes or missing elements.

## Troubleshooting
- If overlay is not visible, check z-index: ensure it's above background image (z-index auto) but below input containers (z-index 10 in the skill).
- If inputs are not transparent, verify `!important` rules are present and not overridden.
- If background image does not load, check network tab and ensure file is in public/ folder.