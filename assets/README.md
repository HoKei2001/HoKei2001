# HQ Lab visual system

Original SVG artwork for Qi He's GitHub profile. No remote fonts, scripts, tracking, or third-party image services.

- **Mark:** an H-shaped tail joins a squared Q body; the Q descender forms a lower fin. The small square in the counter is the eye.
- **Palette:** charcoal `#111614`, paper `#f3f6f2`, mint `#98f5c3`; light mode uses deeper green `#207c50` for contrast.
- **Banners and logo:** paired light/dark SVGs, selected through GitHub-supported `<picture>` markup.
- **Calendar:** generated from GitHub's contribution calendar API, with daily counts preserved in cell titles and a dated range. Colors represent GitHub's contribution levels, not invented activity. The fish is decorative and never erases cells.
- **Motion:** a slow CSS animation with a static `prefers-reduced-motion` fallback. Clients without SVG animation show the static mark.

## Refreshing the calendar

The `Refresh contribution fish` workflow runs weekly and can be dispatched manually. It uses the repository's built-in `GITHUB_TOKEN`, requests only `contents: write` for its update job, and commits only the two generated calendar SVGs. No personal access token is needed. Checkout is pinned to a full commit SHA; the generator uses Python's standard library only. API or validation failures leave the last successful images intact. Branch protection can block automated writes; the workflow does not bypass it.

Local regeneration:

```sh
GH_TOKEN="$(gh auth token)" python3 scripts/contribution_fish.py
```

Do not commit tokens or raw API responses. Public project descriptions in the profile were checked against their public README files and repository trees; exploration topics are interests, not claims of released products.
