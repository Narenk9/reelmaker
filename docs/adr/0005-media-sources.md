# ADR-0005: Media sources: device, then Google Drive, then Google Photos
Status: Accepted (2026-12-30)

## Decision
A `MediaSource` interface. **Device upload** (resumable multipart to R2) first, then **Google Drive** via Picker + `drive.file`, then **Google Photos** via the Photos Picker API. The OAuth app stays in testing mode (≤ 100 users).
## Consequences
Avoids restricted scopes and security assessment. Server-side copy avoids large mobile uploads. iCloud users upload from device.
