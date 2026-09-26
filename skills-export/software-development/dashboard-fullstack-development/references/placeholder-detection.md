# Placeholder Detection Patterns

## Common Placeholder Patterns to Detect

### 1. Comment-Only Implementations
```javascript
async renderTransport() { 
  logger.debug('Render', 'Transport'); 
  /* implementation */  // PLACEHOLDER
}
```

### 2. Empty Bodies
```javascript
async useConfig(type, path) { 
  // PLACEHOLDER - empty body
}
```

### 3. Console.log Only
```javascript
async deleteConfig(type, path) { 
  console.log('Deleting config'); 
  // PLACEHOLDER - no actual API call
}
```

### 4. Missing Methods Entirely
```javascript
// renderOnion() doesn't exist at all
```

### 4. Invalid Escape Sequences (from Python f-strings)
```javascript
// In template literals - these are SYNTAX ERRORS
const html = `\${variable}`  // Should be ${variable}
const html = `\`text\``      // Should be `text`
```

## Automated Detection Script

```python
import re

def audit_javascript(filepath):
    with open(filepath, 'r') as f:
        content = f.read()
    
    fuckups = []
    
    # 1. Find all async render methods
    renders = re.findall(r'async render(\w+)\s*\(\)\s*\{([\s\S]*?)\}', content)
    for name, body in renders:
        body_clean = body.strip()
        if '/* implementation */' in body or '/* impl' in body or len(body_clean) < 50:
            fuckups.append(f"render{name}: PLACEHOLDER")
    
    # 2. Find config handlers
    handlers = ['useConfig', 'deleteConfig', 'scanConfigs', 'fetchSubs', 'wipeConfigs', 'resetConfigs', 'restartNode']
    for handler in handlers:
        match = re.search(rf'async {handler}\s*\([^)]*\)\s*\{{([\s\S]*?)\}}', content)
        if match:
            body = match.group(1).strip()
            if '/* implementation */' in body or '/* impl' in body or len(body) < 30:
                fuckups.append(f"{handler}: PLACEHOLDER")
        else:
            fuckups.append(f"{handler}: MISSING ENTIRELY")
    
    # 3. Check for invalid escapes
    if '\\${' in content:
        fuckups.append(f"INVALID ESCAPE: \\${{ found {content.count('\\${')} times}")
    if '\\`' in content:
        fuckups.append(f"INVALID ESCAPE: \\` found {content.count('\\`')} times")
    
    # 4. Check syntax balance
    for open_c, close_c, name in [('{', '}', 'braces'), ('(', ')', 'parens'), ('[', ']', 'brackets')]:
        if content.count(open_c) != content.count(close_c):
            fuckups.append(f"UNBALANCED {name}: {content.count(open_c)} open, {content.count(close_c)} close")
    
    if content.count('`') % 2 != 0:
        fuckups.append(f"UNBALANCED backticks: {content.count('`')} total")
    
    return fuckups

# Usage
fuckups = audit_javascript('main.js')
for f in fuckups:
    print(f"  FUCKUP: {f}")
print(f"\nTotal: {len(fuckups)} fuckups found")
```

## Pre-Deployment Checklist

Run this checklist BEFORE every deployment:

- [ ] Zero `/* implementation */` comments in method bodies
- [ ] Zero `/* impl */` comments in method bodies
- [ ] All expected render methods exist (count = 17 for PXNode)
- [ ] All config action handlers implemented (count = 7)
- [ ] Zero `\${` in served JavaScript
- [ ] Zero `\`` in served JavaScript
- [ ] Braces balanced
- [ ] Parentheses balanced
- [ ] Brackets balanced
- [ ] Backticks even count
- [ ] `initDashboard()` called at file end
- [ ] `window.dashboard` assigned
- [ ] Dashboard serves 200 with 16 data-page attributes
- [ ] All API endpoints return 200 with Bearer token
- [ ] F12 Console: ZERO errors

## Quick Browser Test

Open F12 Console after login and verify:
1. No red error messages
2. Logs like `[Dashboard][HH:MM:SS][INFO][Navigation] Loading page: dashboard`
3. Logs like `[Dashboard][HH:MM:SS][API] GET /api/health → 200 (12ms)`
4. Navigation clicks change page content
5. Protocol toggles work
6. Bridge control buttons work