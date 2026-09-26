# Android WebView Quirks — Canvas, QR, Biometric, Storage

## Canvas in WebView
- `qrcode` library uses `<canvas>` → works in modern WebView (Chrome 70+)
- **Issue**: `toDataURL()` may return blank on older WebView
- **Fix**: Use `qr-code-styling` (SVG-based) or fallback to server-generated QR image

```ts
// qr-code-styling example (works better in WebView)
import QRCodeStyling from 'qr-code-styling';
const qr = new QRCodeStyling({
  width: 200, height: 200, data: address,
  type: 'svg', // SVG works everywhere
  backgroundOptions: { color: '#0d1117' },
  dotsOptions: { color: '#e6edf3', type: 'rounded' },
});
qr.append(document.getElementById('qr-container'));
```

## Biometric Auth in Capacitor
- `@aparajita/capacitor-biometric-auth` requires:
  1. Plugin installed: `npm i @aparajita/capacitor-biometric-auth`
  2. Registered in `MainActivity.java` (see capacitor-android-setup.md)
  3. Android permissions: `BIOMETRIC_STRONG`, `USE_BIOMETRIC`
  4. `minSdkVersion 24+`
- **Test**: `BiometricAuth.authenticate({ reason: 'Unlock wallet' })`

## Storage in WebView
| API | WebView Support | Notes |
|-----|----------------|-------|
| `localStorage` | ✅ Full | 5MB limit, persists |
| `sessionStorage` | ✅ Full | Tab-scoped |
| `indexedDB` | ✅ Full | Large storage, async |
| `FileSystem API` | ❌ Not supported | Use Capacitor Filesystem plugin |
| `FilePicker` | ⚠️ Limited | Use Capacitor FilePicker plugin |

## Permissions at Runtime (Android 13+)
```ts
// Request POST_NOTIFICATIONS
const perm = await LocalNotifications.requestPermissions();
// Request biometric
const bio = await BiometricAuth.isAvailable();
// Check camera
const cam = await Camera.checkPermissions();
```

## User Agent / WebView Version
```ts
// Detect WebView version
const ua = navigator.userAgent;
const chromeMatch = ua.match(/Chrome\/(\d+)/);
const webviewVersion = chromeMatch ? parseInt(chromeMatch[1]) : 0;
if (webviewVersion < 70) {
  // Legacy polyfills needed
}
```

## Debugging WebView
```bash
# Enable WebView debugging in app (debug build only)
adb shell setprop debug.chrome.webview 1
# Then chrome://inspect on desktop
```

## Common Crashes
| Crash | Cause | Fix |
|-------|-------|-----|
| `SecurityException: Permission denied` | Missing runtime permission | Request via Capacitor plugin |
| `NullPointerException: canvas` | WebView too old for canvas | Polyfill or use SVG QR |
| `TransactionTooLargeException` | localStorage > 1MB in IPC | Move large data to IndexedDB |