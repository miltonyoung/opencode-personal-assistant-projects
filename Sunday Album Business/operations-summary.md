# Sunday Album — Operations Summary

This document captures the business-relevant operational decisions for Sunday Album. Detailed technical workflow, scripts, and gear setup live in the sibling project `sunday-album-system/photo-routing-plan.md`.

---

## Service Model (Three Stages)

Sunday Album evolves from a lean, operator-assisted booth into a fully unattended kiosk. Each stage adds capability only after the previous stage is proven with paid events.

| Stage | Name | Experience | Operator Requirement | Investment Level |
|-------|------|------------|----------------------|------------------|
| **1** | Studio Pop-Up MVP | Hand trigger + tethered camera; gallery delivered within 24 hours | Operator on-site or nearby | Existing gear + small accessories |
| **2** | Instant View & Auto-Upload | Wireless tether + near-real-time gallery updates | Operator on-site for supervision | Wireless tethering + automation |
| **3** | Fully Unattended Kiosk | Self-service touchscreen, branded delivery, text/email | Remote monitoring only | Kiosk enclosure + booth software |

> **Decision gate:** Do not move to Stage 2 until 3+ paid Stage 1 events are completed successfully. Do not move to Stage 3 until 8–10+ events prove demand for unattended service.

---

## Staffing Roles

### Primary Operator (Milton Young / lead)
- Owns gear pack-out, load-in, setup, and teardown.
- Monitors tethered capture, exposure, and guest flow.
- Resets the booth, swaps batteries/memory, and troubleshoots on-site.
- Culls and edits images after the event and delivers the gallery.

### Setup / Teardown Assistant
- Arrives ~60–90 minutes before the event.
- Positions the monitor stand, camera arm, lighting, and backdrop.
- Tears down at event end.
- Covered by the **$100 setup fee** per event.

### On-Site Attendant (optional)
- Required when the venue or client wants a dedicated host at the booth.
- Billed at **$50/hour**.
- Helps guests with poses, keeps the trigger/area clean, and manages the line.

### Remote Support
- Uses Jump Desktop (or similar) to log into the booth Mac for troubleshooting.
- Requires reliable internet at the venue and pre-tested credentials.

---

## Pricing Add-Ons

Base pricing is documented in `legal-financial.md`. Operational add-ons include:

| Add-On | Price / Terms |
|--------|---------------|
| Extra hour | $150/hour |
| On-site attendant | $50/hour |
| Custom branded overlay | $100–$300 |
| Custom / branded backdrop | Cost + markup; sourced through a print vendor |
| Prints | Cost + markup |

### Backdrop Upsell
- Default Stage 1 backdrop is a neutral, portable fabric.
- Custom backdrops are positioned as an **upsell** for B2B brand activations, weddings, and themed events.
- Client provides artwork, or Sunday Album coordinates design for an additional fee.

---

## Liability, Cancellation, and Risk

### Insurance Requirements
- **General liability:** injury or property damage at an event.
- **Equipment / inland marine:** theft or damage to booth gear in transit or on-site.
- **Cyber liability:** data breach or privacy mishap.
- B2B clients and venues may require a certificate of insurance (COI) naming them as additional insured.

### Cancellation / Rescheduling (business policy)
- Deposit and final-payment schedule are defined in the B2C/B2B contract templates.
- Force-majeure and rescheduling clauses must be drafted by the attorney.
- Build a documented backup plan for common failures (see Risk Backups below).

### Guest Data & Privacy
- Phone/email data is collected only for gallery delivery.
- Delete personal data after a defined retention period (e.g., 30–90 days).
- B2B contracts must specify image ownership and usage rights.
- Confirm whether guest opt-in is required for marketing use of photos.

---

## Partnership Model

### Venue / Referral Partners
- Sunday Album is available to venue clients at standard rates.
- Partners receive a **10–15% referral fee** for booked events they refer.
- Referral fee paid within 14 days after the event is completed and paid in full.
- No free activations; any live experience is paid, contracted, or a clearly defined co-marketing exchange.

### Current Deployment: Skateland Chandler
- Operated by **Roller Skate Stories (RSS)** as a birthday-party add-on.
- **Host fee:** $150 per party.
- **Skateland commission:** $15 per booking (10%).
- **Remaining $135:** Split between RSS and the Sunday Album team.

---

## Risk Backups

| Failure | Backup Action |
|---------|---------------|
| Tethering drops | Switch to card backup; continue manual capture |
| Power outage | Battery-powered strobe; UPS for Mac and router |
| Internet fails | Queue uploads; deliver gallery within 24 hours |
| Camera fails | Secondary camera body if available |
| Software crash | Restart capture app remotely via Jump Desktop |

---

## Open Operational Questions

- Which gallery platform will be used for general events (Pixieset, Pic-Time, ShootProof, custom)?
- Is a second camera body available as a backup?
- What is the exact mobile hotspot / data plan for events?
- Do we need a UPS for the Mac and lighting trigger?
- Which backdrop vendor(s) should Sunday Album partner with?

---

## See Also

- `sunday-album-system/photo-routing-plan.md` — tethered capture, party routing, NAS delivery, and scripts
- `legal-financial.md` — pricing, insurance, contracts, and LLC planning
- `rollout-plan.md` — detailed stage-by-stage timeline and decision gates
