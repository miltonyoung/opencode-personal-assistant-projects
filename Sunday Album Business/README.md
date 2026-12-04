# Sunday Album Business

Sunday Album is a tethered photo booth service. Guests at an event step into a booth, trigger a professional camera, and receive a private online gallery of their photos within 24–72 hours.

This folder contains the business planning, proposals, pricing, and operational documents for Sunday Album. Technical implementation lives in the sibling project `sunday-album-system`.

## What Sunday Album is

A premium-but-affordable photo activation for events. Unlike iPad-based selfie booths, Sunday Album uses a tethered camera, professional lighting, and a refined delivery workflow to give hosts studio-quality memories of their guests.

## Current deployment

The first deployment is at **Skateland Chandler**, operated by **Roller Skate Stories (RSS)** as a birthday-party add-on.

- **Partner proposal:** `Roller Skate Stories/proposals/skateland-sunday-album-proposal.md`
- **Slide deck:** `Roller Skate Stories/proposals/skateland-sunday-album-deck.html`
- **Next steps:** `Roller Skate Stories/admin/sunday-album-next-steps.md`
- **Check-in system brief:** `Roller Skate Stories/admin/sunday-album-checkin-system.md`

## Service package

| Package | Coverage | Host Fee | Deliverables |
|---|---|---|---|
| **Party Sunday Album** | Full party | **$150** | Unlimited guests photographed during the party; private online gallery; 24–72 hour delivery |

Includes:
- Booth equipment setup and breakdown
- On-site operator
- Professional camera, lighting, and handheld trigger
- Online gallery with downloadable images
- QR code card for guests to access the gallery

## Partnership model (Skateland Chandler)

- **Party host fee:** $150
- **Skateland commission:** $15 per booking (10%)
- **Remaining $135:** Split between RSS and the Sunday Album team

## High-level architecture

```
Proxmox CT 106: sunday-album-app
  ├── FastAPI backend
  └── Web UI (used from iPad at booth)
            │
            ▼
Proxmox CT 105: sundayalbum-db
  └── PostgreSQL (Tailscale)
            │
            ▼
Synology NAS: gringotts.tail006229.ts.net / sunday_album
  ├── booth/<booth_id>/active_party.txt       (per-booth signal file)
  └── events/<event-slug>/<party-id>/        (routed photos)
            │
            ▼
Booth Mac
  ├── Tethered camera → Capture One
  └── AppleScripts read /Volumes/sunday_album/booth/<booth_id>/active_party.txt
            │
            ▼
DSM File Station shared links → emailed to hosts
```

## Repository layout

```
Sunday Album Business/
├── README.md                              # this file
├── overview.md                          # high-level business snapshot
├── rollout-plan.md                      # 3-stage service evolution
├── operations-summary.md                # business-relevant operations
├── legal-financial.md                   # LLC, contracts, insurance, pricing
├── marketing-launch.md                  # positioning, launch, SEO, B2B outreach
├── next-steps.md                        # 30/60/90-day action plan
├── pricing.md                           # (future) detailed pricing and add-ons
├── operations-manual.md                 # (future) event-day runbook for operators
├── host-communication.md                # (future) email templates and gallery delivery
├── partnerships/                        # (future) proposals for other venues
└── supporting-research/
    └── glam-bot-marketing-analysis.md   # Glam Bot marketing research

sunday-album-system/                     # sibling technical project
├── photo-routing-plan.md                # tethered capture, routing, and scripts
├── db/                                  # database docs and schema
├── api/                                 # FastAPI + web UI
├── infrastructure/                      # Proxmox CT provisioning scripts
└── ...
```

## Relationship to GenIdem

Sunday Album is the continuation and rebranding of the service formerly known as **GenIdem Portrait Bar**. The historical GenIdem business plan, partnership structure, and rollout research have been archived to `opencode-personal-assistant-projects/GenIdem Business Plan/` and now point back to this active folder.

## Key business decisions

- MVP is a single-booth, operator-assisted service at Skateland Chandler.
- Multiple tether setups are planned within 6–12 months.
- Gallery delivery is currently DSM File Station shared-folder links (manual in Option 1).
- No instant on-site printing or payment/lead capture in the first stage.

## Status

- [x] Product name clarified (Sunday Album)
- [x] Skateland partnership proposal drafted and pitched (accepted)
- [x] Pricing and commission structure defined
- [x] Business/tech split agreed (`Sunday Album Business` vs. `sunday-album-system`)
- [x] Historical GenIdem business plan consolidated into this folder and archived
- [ ] Test shoot scheduled with Skateland
- [ ] Operator runbook finalized
- [ ] Host email templates created
- [ ] End-to-end dry run completed

## Next actions

1. Confirm test-shoot date with Skateland.
2. Schedule operator training / walkthrough.
3. Create host email template for gallery delivery.
4. Review and approve `sunday-album-system/photo-routing-plan.md` for technical feasibility.
5. Commit all business and technical docs after review.

## See also

- `sunday-album-system/photo-routing-plan.md` — technical workflow
- `sunday-album-system/db/README.md` — database design
- `sunday-album-system/api/README.md` — check-in API
- `Roller Skate Stories/proposals/skateland-sunday-album-proposal.md` — partner proposal
- `GenIdem Business Plan/README.md` — historical archive pointer
