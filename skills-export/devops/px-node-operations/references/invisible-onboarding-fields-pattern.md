# Invisible Onboarding Fields Pattern — 2026-08-23

## Context
User demanded **zero visible UI elements** on the onboarding page. Background image already contains the designed interface — React only needs to overlay three **completely invisible** input areas mapped to specific positions on the background.

## Design Spec
- **Background**: Full-screen image (`onboarding-bg.jpg`) — contains all visual design (fields, labels, button shapes)
- **Three invisible objects** positioned precisely over background elements:
  1. **Username field** — invisible `<input type="text">` over username area
  2. **Password field** — invisible `<input type="password">` over password area  
  3. **Register button** — invisible clickable `<button>` over "Register by Invite" area
- **NO labels, NO borders, NO backgrounds, NO focus rings, NO placeholders**
- **Enter key on password** → triggers login
- **Click register button** → navigates to `/register` (invite registration)

## Implementation

### Onboarding.tsx
```tsx
const Onboarding = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(''); setIsLoading(true);
    try { await login(username, password); navigate('/dashboard'); }
    catch (err) { setError(err instanceof Error ? err.message : 'Login failed'); }
    finally { setIsLoading(false); }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !isLoading) handleLogin(e as unknown as React.FormEvent);
  };

  return (
    <div className="fixed inset-0">
      {/* FULL SCREEN BACKGROUND - NO OVERLAYS */}
      <img src="/onboarding-bg.jpg" alt="" className="w-full h-full object-cover fixed inset-0 -z-10" />

      {/* THREE INVISIBLE OBJECTS - MAPPED TO BACKGROUND UI */}
      <form onSubmit={handleLogin} className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-full max-w-md px-4 flex flex-col gap-3">
        {/* USERNAME - COMPLETELY INVISIBLE */}
        <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.1 }}>
          <Input
            id="username" type="text" value={username} onChange={e => setUsername(e.target.value)}
            onKeyDown={handleKeyDown} placeholder=""
            className="bg-transparent border-none text-white placeholder-transparent focus:outline-none focus:ring-0 rounded-none py-4 px-5 text-lg"
            autoComplete="username" disabled={isLoading} autoFocus spellCheck={false}
            style={{ background: 'transparent', border: 'none', boxShadow: 'none' }}
          />
        </motion.div>

        {/* PASSWORD - COMPLETELY INVISIBLE */}
        <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.2 }}>
          <Input
            id="password" type="password" value={password} onChange={e => setPassword(e.target.value)}
            onKeyDown={handleKeyDown} placeholder=""
            className="bg-transparent border-none text-white placeholder-transparent focus:outline-none focus:ring-0 rounded-none py-4 px-5 text-lg"
            autoComplete="current-password" disabled={isLoading} spellCheck={false}
            style={{ background: 'transparent', border: 'none', boxShadow: 'none' }}
          />
        </motion.div>

        {/* REGISTER BUTTON - COMPLETELY INVISIBLE, clickable area only */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, delay: 0.3 }}>
          <Button
            type="button" onClick={() => navigate('/register')}
            className="w-full py-4 bg-transparent border-none text-transparent hover:bg-transparent hover:text-transparent focus:outline-none focus:ring-0 rounded-none"
            disabled={isLoading}
            style={{ background: 'transparent', border: 'none', boxShadow: 'none', color: 'transparent' }}
          >
            Register
          </Button>
        </motion.div>

        {error && <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="text-red-300 text-sm text-center font-mono">{error}</motion.div>}
      </form>
    </div>
  );
};
```

## CSS Classes for Invisibility
```css
/* Applied via Tailwind classes + inline style */
.invisible-input {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  outline: none !important;
  border-radius: 0 !important;
  color: white;           /* text color when typing */
  caret-color: white;     /* cursor color */
}

.invisible-input::placeholder {
  color: transparent;     /* hide placeholder */
}

.invisible-input:focus {
  outline: none !important;
  box-shadow: none !important;
  ring: none !important;
}

.invisible-button {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: transparent !important;  /* hide button text */
}
```

## Positioning Strategy
The form container uses `fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2` for dead-center. Child elements stack vertically with `gap-3`. Adjust `top-1/2` or add `translate-y-[offset]` to align with background image's field positions.

## Key Principles
1. **Background owns all visuals** — React is purely functional overlay
2. **Zero Tailwind visual classes** on inputs — only layout/positioning
3. **Inline `style` override** ensures no component library defaults leak through
4. **`spellCheck={false}`** prevents browser spell-check UI
5. **`autoComplete`** for password manager compatibility
6. **Error toast only visible element** — appears only on failure

## Verification
```bash
# Check no visual styles in built JS
grep -r "bg-red\|border\|rounded\|shadow" dist/assets/Onboarding-*.js || echo "CLEAN"

# Test form submission
curl -X POST http://localhost:3001/api/v1/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}'
```

## Related
- `references/onboarding-login-redesign-2026-08-23.md` — Earlier version with visible red fields
- `references/docker-free-dashboard-deployment.md` — Local serve for rapid iteration