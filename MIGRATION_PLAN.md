# SentinelX Dashboard Migration Plan

## Compatibility Analysis

| Aspect | Template (ZIP) | Existing SentinelX | Decision |
|--------|---------------|-------------------|----------|
| **Framework** | React 19.2.6 | React 18.2 | Keep React 18 (backward-compatible) |
| **Build** | Vite 7.3.2 | Vite 5.0 | Keep Vite 5 (sufficient) |
| **Styling** | Tailwind 4.1 + `@tailwindcss/vite` | Tailwind 3.3 + PostCSS | Keep Tailwind 3 (port class patterns) |
| **Routing** | State-based (no router) | React Router v6 | **Preserve React Router** |
| **Icons** | lucide-react ^1.17 | lucide-react ^0.294 | Upgrade lucide-react |
| **Charts** | recharts ^3.8 | recharts ^2.10 | Upgrade recharts |
| **Auth** | None | JWT + useAuth hook | **Preserve fully** |
| **API Layer** | Mock data | axios + api.ts | **Preserve fully** |
| **RBAC** | None | Admin/analyst/viewer | **Preserve fully** |
| **Layout** | Sidebar + Topbar | Simple sidebar | **Replace with template** |
| **Pages** | 8 (state-switched) | 6 (router-based) | Merge into router |
| **File structure** | `src/pages/`, `src/components/`, `src/data/`, `src/utils/` | Same layout | Compatible |

## Migration Strategy

### What to PRESERVE (no changes):
- `src/main.tsx` — entry point
- `src/App.tsx` — routing structure (BrowserRouter, Routes, Route, ProtectedRoute, AdminRoute)
- `src/lib/api.ts` — full API layer (axios interceptors, authApi, scansApi, dashboardApi, reportsApi, adminApi)
- `src/lib/utils.ts` — cn(), formatDate(), formatScore(), color helpers
- `src/hooks/useAuth.tsx` — auth context, login/register/logout, JWT management
- `src/types/index.ts` — all TypeScript interfaces
- `src/pages/LoginPage.tsx` — login page
- `src/pages/RegisterPage.tsx` — registration page
- `src/pages/ScannerPage.tsx` — scan creation/polling workflow
- `src/pages/ScanDetailPage.tsx` — scan results detail
- `src/pages/ReportsPage.tsx` — report list/generation
- `src/pages/AdminPage.tsx` — admin user management

### What to REPLACE:
1. **`src/components/layout/Layout.tsx`** → Replace with template's Sidebar + Topbar design, adapted for React Router (NavLink instead of state-based active)
2. **`src/pages/DashboardPage.tsx`** → Rewrite with template's OverviewPage visual design, connected to real API
3. **`src/styles/globals.css`** → Add template's dark theme CSS variables and base styles
4. **`package.json`** → Update dependencies (lucide-react, recharts versions)
5. **`vite.config.ts`** → Add `@` alias (already exists in template, may need adjustment)

### What to ADD (new pages from template):
- None — template pages map to existing routes

### Page Mapping

| Route | Existing Page | Template Page | Action |
|-------|--------------|---------------|--------|
| `/dashboard` | DashboardPage | OverviewPage | Rewrite with template design |
| `/scanner` | ScannerPage | — | Preserve as-is |
| `/scans/:scanId` | ScanDetailPage | — | Preserve as-is |
| `/reports` | ReportsPage | ReportsPage | Update styling only |
| `/admin` | AdminPage | SettingsPage | Keep AdminPage, add Settings toggle |
| `/login` | LoginPage | — | Preserve as-is |
| `/register` | RegisterPage | — | Preserve as-is |

### Tailwind 3 → Template Color Mapping

Template uses custom colors. Since we're keeping Tailwind 3, we'll add these in `tailwind.config.js`:

```js
colors: {
  'surface-base': '#0B1220',
  'surface-card': '#111827',
  'surface-border': '#1F2937',
  'accent': '#10B981',
  'accent-light': '#34D399',
  'text-muted': '#9CA3AF',
  'text-dim': '#6B7280',
}
```

## Implementation Order

### Phase 1: Setup
1. Create backup branch (`git checkout -b backup-pre-dashboard-migration`)
2. Install/update dependencies (lucide-react, recharts)
3. Add template color scheme to tailwind.config.js
4. Update globals.css with template base styles

### Phase 2: Layout Replacement
5. Rewrite `Layout.tsx` with template's Sidebar + Topbar
   - Use `NavLink` instead of state-based `setActive`
   - Adapt user menu for existing auth (user.name, role badge, logout)
   - Adapt nav items for existing routes
   - Add search bar, notification bell, help icon

### Phase 3: Dashboard Rewrite
6. Rewrite `DashboardPage.tsx`:
   - Keep all API calls from existing version
   - Use template's visual design (gauge, strip, module bars, compliance, maturity, risks, trend, heatmap, recommendations)
   - Map template mock data shapes to real API response shapes
   - Connect overview stats, module scores, trends, heatmap from real API

### Phase 4: Page Styling Updates
7. Update `ScannerPage.tsx` — apply template dark theme styling
8. Update `ScanDetailPage.tsx` — apply template styling
9. Update `ReportsPage.tsx` — apply template styling
10. Update `AdminPage.tsx` — apply template styling

### Phase 5: Polish
11. Verify all routes work with new layout
12. Verify auth flow (login → dashboard, protected routes)
13. Verify all API integrations
14. Run build (`tsc && vite build`)

## Risk Assessment

| Risk | Impact | Mitigation |
|------|--------|------------|
| React 18 vs 19 incompatibility | Low | Template uses standard hooks/JSX — backward compatible |
| Tailwind 3 vs 4 class differences | Medium | Tailwind 4 changes some utilities; stick to core classes used in both |
| lucide-react icon name changes | Low | Both versions use same icon names — just verify imports |
| recharts API changes | Low | Template uses standard recharts components — compatible |
| Mock data patterns in templates | Low | Rewrite to use real API data instead of mock imports |

## Files Modified

```
Modified:
  frontend/package.json
  frontend/tailwind.config.js (or .ts)
  frontend/src/styles/globals.css
  frontend/src/components/layout/Layout.tsx
  frontend/src/pages/DashboardPage.tsx
  frontend/vite.config.ts (if needed)

Preserved (no changes):
  frontend/src/App.tsx
  frontend/src/main.tsx
  frontend/src/lib/api.ts
  frontend/src/lib/utils.ts
  frontend/src/hooks/useAuth.tsx
  frontend/src/types/index.ts
  frontend/src/pages/LoginPage.tsx
  frontend/src/pages/RegisterPage.tsx
  frontend/src/pages/ScannerPage.tsx
  frontend/src/pages/ScanDetailPage.tsx
  frontend/src/pages/ReportsPage.tsx
  frontend/src/pages/AdminPage.tsx
```
