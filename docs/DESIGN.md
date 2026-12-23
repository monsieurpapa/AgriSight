# AgriSight: product design

Last reviewed 23 December 2026 against `main` at `3e01961`.

This page defines how AgriSight should behave and read: its screens, states, data display, language and accessibility. The visual specification (every colour, type size, spacing value and the decisions log) stays in [`agrisight/DESIGN.md`](../agrisight/DESIGN.md), and its tokens are implemented in [`App.css`](../agrisight/frontend/src/App.css). **If a visual value here differs from that file, that file wins.**

Items marked **Proposed** have not been confirmed by the product owner.

## 1. Design intent

AgriSight should feel like a precision instrument. Data is the content and the interface stays out of the way.

The user is a food-security analyst, often working late against a deadline, sometimes on a slow connection. The design answers three questions, in this order:

1. Where is the situation getting worse?
2. What is driving it?
3. How far can I trust this figure?

## 2. Principles

| Principle | In practice |
|---|---|
| Data before decoration | No decorative gradients, blobs, icon-in-circle grids or entrance animation |
| Trust is visible | Source, date, and simulated, estimated or missing status sit next to the figure |
| Colour has meaning | Phase colours mean phases and nothing else |
| Dark first | Dark is the default because maps and imagery read better on it. Light is a full alternative, not an afterthought |
| Works at the edge | Usable on a phone and on a poor connection |

## 3. Screens and navigation

The menu shows only what the signed-in role may use.

| Section | Screens |
|---|---|
| Public | Landing, Demo, Log in, Register, Privacy, Terms, Support, Report feedback |
| Overview | Dashboard, Map view |
| Monitoring | Regions, Satellite data, Vegetation indices, Analytics |
| Alerts & Reports | Stress events, Alerts, Reports, Conflict reports, Exports |
| Administration | Organizations, Users, API Keys, System settings, Performance |
| Account | Profile, Settings |

**Core journey:** Dashboard (which territory?) → Map (where and how bad?) → Analytics (what is driving it?) → Conflict report (evidence to share) → Feedback (was it right?).

**Layout.** Sidebar and main content on desktop; the sidebar becomes a drawer below the `md` breakpoint. Dashboard order is headline figures, then map and trends, then tables. Data pages align left.

## 4. Visual language in brief

| Element | Rule |
|---|---|
| Display type | Fraunces: titles, wordmark, headline values |
| Body type | DM Sans: everything people read |
| Data type | Geist Mono with tabular figures: NDVI, counts, scores, coordinates, timestamps |
| Fonts | Self-hosted. The security policy blocks font CDNs, and field connections are slow |
| Page and surface (dark) | `--bg` `#0D0F0E`, `--surface` `#161A17`, `--surface-high` `#1E2520` |
| Primary action, healthy vegetation | `--accent` `#4A7C59` |
| Conflict, warnings, stale data | `--warn` `#C97B38` |
| Errors, critical | `--crit` `#B84436` |
| Corners | 3, 5 or 8 px. Full rounding only for pill badges |
| Spacing | 8 px base |
| Motion | 50–350 ms, and only when it explains a change. Reduced-motion settings are respected |

Use tokens, never raw hex values, in components and charts. Tailwind's violet, Recharts' default purple, and Inter, Roboto, Arial and Open Sans are not allowed.

## 5. Risk phases

Analysts read these at a glance, so mistakes here have real consequences.

| Phase | Label | Token |
|---|---|---|
| 1 | Minimal | Not chosen yet; must differ clearly from Phase 2 |
| 2 | Stressed | `--ok` on `--ok-dim` |
| 3 | Crisis | `--warn` on `--warn-dim` |
| 4 | Emergency | `#E07A38` on `#6B2E10` |
| 5 | Catastrophe / Famine | `--catastrophe` on `--catastrophe-dim` (plum) |

- Always show the phase **number and label**. Colour alone is never enough.
- Phases 4 and 5 must never share a colour family.
- Plum is reserved for Phase 5.
- Call it "AgriSight Risk Phase". Never call it an IPC classification.
- "Insufficient data" is neutral grey and never looks like Phase 1.

## 6. Showing data honestly

| Situation | What the user sees |
|---|---|
| Simulated | A demo banner on every signed-in page, `[Simulated]` on each record and a warning in each PDF |
| Missing | "N/A" or "Insufficient data", with the reason. Never zero |
| Estimated | "(est.)" next to the label |
| Stale | The date of the reading, in `--warn` once it is older than expected |
| Partial report | A warning block above the results naming the missing sources |

Every chart has a title, units, a time range and a source. NDVI is shown to two decimals and percentages to one. Dates in data are ISO (`2026-12-23`) and times are labelled UTC.

## 7. States every screen needs

| State | Rule |
|---|---|
| Loading | Keep the page frame in place; no shimmer effects |
| Empty | Say why it is empty and what to do next |
| Error | Say what failed in plain words, keep what the user typed and offer a retry |
| No permission | Say so, and link to somewhere the user can go |
| Offline | Say the connection is lost, and mark cached data with its date |
| Long task | Show progress and let the user leave. Reports take about 10–30 seconds |

## 8. Language

- Plain, short and calm. No alarmist wording: the data is serious enough.
- Say "territory" in the interface. "District" and "region" remain in some screens and in the code and should be aligned over time.
- Buttons name the action: "Generate report", not "Submit".
- Spell out NDVI, IPC and IDP the first time they appear on a screen.
- **Proposed:** move interface text into translation files so French can ship first, then Swahili. Allow about 30% more width for French.

## 9. Accessibility

**Proposed** target: WCAG 2.2 level AA.

- Text contrast of at least 4.5:1, or 3:1 for large text and interface parts.
- Everything works by keyboard, with a visible focus ring.
- Touch targets of at least 24 px, and 44 px for main actions on phones.
- Maps and charts have a table or text equivalent.
- Icons without text have a label for screen readers.

Measured contrast of current tokens:

| Pair | Ratio | Result |
|---|---|---|
| Text on surface, dark | 13.9 | Pass |
| Muted text on surface, dark | 5.1 | Pass |
| White on primary button, dark | 4.9 | Pass |
| Text on page, light | 14.3 | Pass |
| Muted text on raised surface, light | 3.9 | Fails for small text |
| Faint text on page, dark and light | 2.5 and 2.4 | Fails: decoration only, never information |
| Critical red as text on surface, dark | 3.3 | Fails for small text |
| Phase badges 2, 3, 4 and 5, dark | 3.0, 2.7, 3.5 and 3.3 | Fail for badge-size text |

**Proposed fix for the badges:** keep each phase background and use `--text` for the lettering, which passes on all four (7.1 or better). The phase hue stays, and so does the meaning.

## 10. Where the product does not match yet

| Gap | Where |
|---|---|
| Phase badges use Tailwind green, yellow, orange and red; Phase 5 is red, the same family as Phase 4 | `ReportGenerator.jsx` |
| The PDF uses its own phase colours, also with Phase 5 in red | `templates/conflict_reports/report.html` |
| Charts and map layers use raw hex values from Tailwind's palette | `Dashboard.jsx`, `Analytics.jsx`, `MapView.jsx`, `VegetationIndices.jsx`, `PublicDemo.jsx` |
| Loading state is a full-screen spinner | `App.jsx` |
| Installed-app theme colour is `#10b981`, not a token | `vite.config.js` |
| Interface is English only | whole frontend |

Phase colours come first: they are the only gap that could cause a misreading.

## 11. Checklist for a design change

- [ ] Uses tokens; no new raw colours
- [ ] Phase colours used only for phases, with number and label
- [ ] Loading, empty, error and no-permission states covered
- [ ] Source, date and data status visible
- [ ] Checked in dark and light, at 375 px and 1280 px wide
- [ ] Works by keyboard and passes contrast
- [ ] Any new visual decision added to the log in `agrisight/DESIGN.md`
