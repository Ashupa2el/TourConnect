# India Tourism Explorer — Editorial UI refresh

This frontend refresh gives the existing Next.js + FastAPI project an editorial travel-journal visual language while preserving its existing React state, page navigation, API calls, filters, recommendation flow, itinerary builder and browser-backed wishlist.

## Design direction

- Display: Newsreader
- Interface: DM Sans
- Palette: warm paper `#F4F1E8`, surface `#FFFDF9`, ink `#25342D`, muted `#68746D`, terracotta `#96543B`, border `#DAD8CE`
- Deep forest navigation rail, restrained borders, flatter controls, asymmetric homepage, indexed experience list and a custom 404 page.
- Light and dark themes are both supported. Reduced-motion preferences are respected.

## Local run

Keep the FastAPI backend running, then in PowerShell:

```powershell
cd D:\Applications\India_Tourism_ML_Project\frontend
npm install
npm run build
npm run dev
```

Open `http://localhost:3000`. The local `.env.local` should contain:

```text
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

The `.env.local` file is intentionally not included in this source package. `.env.example` is included as a safe template.

## Files changed

- `app/globals.css` — complete design system, components, dark mode and responsive behaviour.
- `app/page.js` — editorial homepage/header markup and accessible active navigation; existing application logic and API calls retained.
- `app/not-found.js` — considered 404 page.

`components.jsx`, `lib/api.js`, package dependencies and the existing data/API contracts are unchanged.
