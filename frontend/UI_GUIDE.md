# MetroOps UI guide

## Design tokens

Tokens are defined in `src/theme.css` and are the single source of truth for both themes.
The interface uses Inter for UI text and JetBrains Mono for codes and timestamps.

| Token | Light value | Purpose |
|---|---|---|
| `--primary` | `#102A43` | Metro navy and primary actions |
| `--primary-dark` | `#0B1F33` | Deep navigation surfaces |
| `--secondary` | `#E2E8F0` | Secondary controls and borders |
| `--surface` | `#F8FAFC` | Application surface |
| `--teal` | `#14B8A6` | Active route and primary accent |
| `--teal-action` | `#087C72` | Accessible teal action and text color |
| `--cyan` | `#22D3EE` | East/west route accent |
| `--resolved` | `#16A34A` | Resolved state |
| `--pending` | `#F59E0B` | Pending state |
| `--assigned` | `#F97316` | Assigned and in-progress state |
| `--critical` | `#DC2626` | Critical and emergency state |
| `--unassigned` | `#94A3B8` | Unassigned state |

Night Ops overrides surface, text, line, toolbar, input and plot tokens with `:root[data-theme="night"]`. The selected theme is persisted in local storage.
Compact density can be selected in Settings and is remembered locally.

## Shared components

`src/components/ui/index.jsx` exports `Button`, `Card`, `Input`, `Badge`, `StatusBadge`, `PriorityBadge`, `Skeleton`, `EmptyState`, `Modal`, `Drawer`, `Table`, and `ToastViewport`. Use shared components instead of one-off controls. Status and priority badges include text in addition to color.

## Interaction patterns

- Use `Button` variants: `primary`, `secondary`, `ghost`, `danger`, and `icon`.
- Use `Card` for content surfaces. Drawers and modals use `glass-surface`.
- All dialogs close by Escape or backdrop click and expose dialog semantics.
- Provide loading skeletons, a retry action on errors, and a useful empty state.
- Keep identifiers and timestamps in the mono font and preserve tabular numerals.
- Respect reduced-motion preferences; reserve critical pulse for emergency indicators.
