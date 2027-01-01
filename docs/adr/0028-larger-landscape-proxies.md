# ADR-0028: Larger working copies for landscape clips above 1080p
Status: Accepted (2027-01-01)

Refines [ADR-0012](0012-limits-and-speed.md).

## Context
A reel is 1080 × 1920. Cutting an upright 9:16 picture out of a landscape 1080p proxy leaves only 608 × 1080, which is then enlarged. In [SP4](../spikes/SP4.md) a crop from a 1080p proxy kept about 58% of the fine detail of the same crop from the 4K original. Rendering from originals was about 5 times slower.
## Decision
- The proxy of a **landscape** video is up to **1920 px tall**, which is exactly what a full-height 9:16 crop needs. It is never enlarged beyond the source.
- All other videos keep the 1080p proxy. Landscape clips of 1080p or less don't change.
- Exports still read proxies, never originals.
## Consequences
- A 4K landscape clip gets a proxy with about 3 times as many pixels, so it takes more storage and more time to make and cut. Only landscape clips above 1080p are affected.
- Copies sent to AI are made small separately, so AI cost doesn't change.
- M1 measures the added time and storage on the real worker. If export misses its 3 minute target, lower the height to 1440 px.
