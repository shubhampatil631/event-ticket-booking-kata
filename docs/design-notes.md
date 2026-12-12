# Frontend Design Notes

## Direction
A calm, high-contrast ticket box-office aesthetic built around a warm paper canvas (`#F8F7F4`), crisp white cards (`#FFFFFF`) with `1px` `#E6E2D8` borders, deep charcoal ink (`#18181B`), and a burnt-terracotta primary accent (`#C2410C`, hover `#9A3412`). No generic purple gradients or heavy drop shadows.

## Typography
- **Headings:** `Plus Jakarta Sans` (600/700) with tight tracking for event titles and section headers.
- **Body & Controls:** `Inter`, system-ui fallback, `14px–16px` base with clear `2px` focus rings (`focus-visible:ring-2 focus-visible:ring-[#C2410C]`).
- **Prices, Codes & Seat Counts:** `tabular-nums` monospace/numeric styling (`font-mono`) so prices and remaining seats stay scannable.

## Layout & States
- **Responsive grid:** `360px` single-column stack up to `3` columns on desktop (`max-w-6xl` container).
- **Semantic badges:** Forest green (`#15803D`) for healthy availability, amber (`#B45309`) for low stock (`<= 5` seats left), and muted stone/red for sold-out or past events.
- **Interactive states:** Loading skeletons matching card proportions, clear empty states with filter reset, and inline server/validation error banners.
