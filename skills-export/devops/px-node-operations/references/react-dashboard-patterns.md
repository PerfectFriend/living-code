# React Dashboard Patterns (Vite + TypeScript + React Router)

## Critical Fix: White Screen Due to Named vs Default Exports

**Problem**: Vite + React Router with lazy loading (`React.lazy`) fails silently when page components use named exports (`export const Page = () => {`) instead of default exports (`export default function Page() {`).

**Symptom**: Blank white screen, no errors in console, Vite shows "SyntaxError: The requested module doesn't provide an export named: 'X'".

**Root Cause**: `React.lazy(() => import('./pages/Page'))` expects a `default` export. Named exports don't work.

**Solution**: All page components MUST use default export:
```tsx
// WRONG - breaks lazy loading
export const Dashboard = () => { ... }

// CORRECT - works with React.lazy
export default function Dashboard() { ... }
```

## App.tsx Pattern: Lazy Loading + Suspense

```tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Suspense, lazy } from 'react';
import { MainLayout } from './components/layout/MainLayout';

const Dashboard = lazy(() => import('./pages/Dashboard'));
const Oxrana = lazy(() => import('./pages/Oxrana'));
const Sites = lazy(() => import('./pages/Sites'));
// ... other pages

const PageLoading = () => (
  <div className="flex items-center justify-center h-64">
    <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary border-t-transparent" />
  </div>
);

function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<PageLoading />}>
        <Routes>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/oxrana" element={<Oxrana />} />
            <Route path="/sites" element={<Sites />} />
            {/* ... */}
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
```

## API Integration Pattern (hooks/useApiData.ts)

```tsx
export function useSites() {
  const [sites, setSites] = useState<Site[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSites = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.getSites();
      setSites(data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchSites(); }, [fetchSites]);

  return { sites, loading, error, refetch: fetchSites };
}
```

## Page Component Template (with i18n)

```tsx
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow, TableCaption } from '@/components/ui/table';
import { Plus, RefreshCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useSites } from '@/hooks/useApiData';

export default function Sites() {
  const { t } = useTranslation('sites');
  const { sites, loading, error, refetch } = useSites();

  if (loading) return <PageLoading />;
  
  if (error) return (
    <Card>
      <CardContent className="py-12 text-center">
        <p className="text-destructive">{t('errorLoading')}: {error}</p>
        <Button variant="outline" onClick={refetch} className="mt-4">
          <RefreshCw className="w-4 h-4 mr-2" /> {t('retry')}
        </Button>
      </CardContent>
    </Card>
  );

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-xl font-bold">{t('title')}</h2>
        <Button variant="outline" size="sm">
          <Plus className="w-4 h-4 mr-2" /> {t('addSite')}
        </Button>
      </div>
      <div className="overflow-x-auto">
        <Table>
          <TableCaption>{t('siteList')} ({sites.length} {t('total')})</TableCaption>
          <TableHeader>
            <TableRow>
              <TableHead>{t('name')}</TableHead>
              <TableHead>{t('location')}</TableHead>
              <TableHead>{t('cameras')}</TableHead>
              <TableHead>{t('status')}</TableHead>
              <TableHead>{t('actions')}</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sites.map((site) => (
              <TableRow key={site.id} className="hover:bg-accent">
                <TableCell className="font-medium">{site.name}</TableCell>
                <TableCell>{site.description || '—'}</TableCell>
                <TableCell>{site.camera_count}</TableCell>
                <TableCell>
                  <Badge variant={site.is_active ? 'secondary' : 'outline'}>
                    {site.is_active ? t('active') : t('inactive')}
                  </Badge>
                </TableCell>
                <TableCell className="flex space-x-2">
                  {/* action buttons */}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
```

## i18n Structure (src/locales/*.json)

Each locale file has sections per page + common:
```json
{
  "common": { "dashboard": "Дашборд", "oxrana": "ОХРАНА", ... },
  "sites": {
    "title": "Объекты",
    "siteList": "Список объектов",
    "addSite": "Добавить объект",
    "name": "Название",
    "location": "Расположение",
    "cameras": "Камеры",
    "status": "Статус",
    "active": "Активен",
    "inactive": "Неактивен",
    "errorLoading": "Ошибка загрузки",
    "retry": "Повторить",
    "total": "всего"
  },
  "dashboard": { ... },
  "oxrana": { ... },
  "cameras": { ... },
  "actuators": { ... },
  "detectors": { ... },
  "alarms": { ... },
  "notifiers": { ... },
  "system": { ... }
}
```

## Leaflet Map Integration (Oxrana.tsx)

```tsx
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

export const SiteMap = ({ sites, onSiteClick }) => {
  const mapRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const markersRef = useRef<L.Marker[]>([]);

  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return;
    const map = L.map(mapRef.current, { center: [0, 0], zoom: 2 });
    mapInstanceRef.current = map;
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap contributors'
    }).addTo(map);
    
    return () => { map.remove(); mapInstanceRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;
    
    markersRef.current.forEach(m => map.removeLayer(m));
    markersRef.current = [];
    
    const validSites = sites.filter(s => s.latitude != null && s.longitude != null);
    if (validSites.length > 0) {
      const bounds = L.latLngBounds(validSites.map(s => [s.latitude!, s.longitude!]));
      map.fitBounds(bounds, { padding: [50, 50] });
    }
    
    validSites.forEach(site => {
      const iconColor = site.active_alarms > 0 ? '#ef4444' : site.is_active ? '#22c55e' : '#6b7280';
      const icon = L.divIcon({ /* custom SVG marker */ });
      const marker = L.marker([site.latitude!, site.longitude!], { icon })
        .addTo(map)
        .bindPopup(/* HTML popup */);
      marker.on('click', () => onSiteClick?.(site));
      markersRef.current.push(marker);
    });
  }, [sites, onSiteClick]);

  return <div ref={mapRef} className="w-full h-[500px] rounded-lg border" />;
};
```

## Dark Theme CSS Variables (Required)

All components must use CSS variables from `index.css`:
```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84% 4.9%;
  --card: 0 0% 100%;
  --card-foreground: 222.2 84% 4.9%;
  --primary: 221.2 83.2% 53.3%;
  --primary-foreground: 210 40% 98%;
  --secondary: 210 40% 96.1%;
  --secondary-foreground: 222.2 47.4% 11.2%;
  --muted: 210 40% 96.1%;
  --muted-foreground: 215.4 16.3% 46.9%;
  --accent: 210 40% 96.1%;
  --accent-foreground: 222.2 47.4% 11.2%;
  --destructive: 0 84.2% 60.2%;
  --destructive-foreground: 210 40% 98%;
  --border: 214.3 31.8% 91.4%;
  --input: 214.3 31.8% 91.4%;
  --ring: 221.2 83.2% 53.3%;
  --radius: 0.5rem;
}
.dark {
  --background: 222.2 84% 4.9%;
  --foreground: 210 40% 98%;
  --card: 222.2 84% 4.9%;
  --card-foreground: 210 40% 98%;
  /* ... */
}
```

Components use: `bg-background`, `text-foreground`, `bg-card`, `border-border`, `bg-primary`, `text-primary-foreground`, `bg-destructive/10`, `border-destructive/20`, etc.

## Verification Checklist After Changes

1. `lsof -ti:5173 | xargs kill -9` — kill old dev server
2. `cd /home/thomas/SuperGuard/superguard-dashboard && pnpm dev` — restart
3. `sleep 8 && curl -s http://localhost:5173 | head -5` — verify HTML loads
4. Check dev server logs for "SyntaxError: ... doesn't provide an export named: 'default'"
5. Open in Firefox: http://localhost:5173