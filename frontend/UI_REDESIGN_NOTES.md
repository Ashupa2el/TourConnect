# UI redesign audit and direction

## Audit

1. Gradients were used on the logo, sidebar, homepage hero and destination banner, making the brand feel over-decorated.
2. Manrope and DM Sans appeared across nearly every heading and control, so the typographic hierarchy lacked contrast.
3. Repeated rounded cards, padding and shadows gave navigation, forms, result panels and informational content the same visual weight.
4. The three-card quick-action row and three-column experience grid read like a stock dashboard layout.
5. The product name appeared in both the sidebar and main masthead, duplicating the brand and consuming space.

## Direction

An editorial Indian travel journal with a practical discovery interface. Newsreader is used for display headings and place names; DM Sans remains the interface face. Warm paper, deep forest, ink, muted grey, one burnt-terracotta accent and fine borders form the palette. The homepage is asymmetrical and photography-led, experience choices are presented as an indexed list, and controls stay compact and functional. Dark mode uses the same contrast and hierarchy.

## Palette

| Token | Hex | Use |
|---|---|---|
| Background | `#F4F1E8` | Page canvas |
| Surface | `#FFFDF9` | Forms and result surfaces |
| Text | `#25342D` | Main text |
| Muted | `#68746D` | Supporting copy |
| Accent | `#96543B` | Focus, links and primary action |
| Border | `#DAD8CE` | Dividers and field edges |

## Files changed

- `app/globals.css`: replaced the visual system, including light/dark tokens, focus states, dropdown presentation, responsive breakpoints and reduced-motion rules.
- `app/page.js`: revised the page masthead and homepage composition; added `aria-current` to the active navigation item. Existing API calls, application state, recommendation and itinerary logic, saved wishlist and searchable controls remain in place.
- `app/not-found.js`: added a branded, accessible not-found page.

No new JavaScript dependencies were introduced. `components.jsx`, `lib/api.js`, `package.json` and `package-lock.json` are unchanged.
