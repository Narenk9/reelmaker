# SP6 findings: uploads from a phone (2027-01-01)

**Outcome: resumable uploads work on Android Chrome. Every file arrived complete after an app switch, a screen lock and airplane mode, and no finished part was sent twice. Android pauses an upload soon after the page is left, so the app must not say "you can leave this page". iPhone is untested.**

## Method
- Uppy 6 (`@uppy/aws-s3`) in the browser, 8 MiB parts, 3 at a time, sent straight to the private R2 bucket with 15 minute signed links.
- The owner's Android phone on home Wi-Fi, Chrome 159. 20 files, 1.59 GB: 17 videos and 3 photos, the largest 372 MB (the plan asked for one over 500 MB).
- All three interruptions happened during one upload, each longer than planned.
- "Arrived complete" means the size and MD5 checksum in R2 match what the phone computed from its own file.
- All uploaded copies were deleted afterwards.

## Results
| Check | Result | Pass mark |
|---|---|---|
| Files with a matching checksum | 20 of 20 | all |
| Finished parts sent again | 0 of 198 | 0 |
| Automatic retries needed | 1 | none set |

| Situation | Length | Parts finished | Speed |
|---|---|---|---|
| Page open | 347s | 164 | about 32 Mbps |
| Another app in front | 120s | 1, after 4s | almost nothing |
| Screen locked | 200s | 6, the last after 28s | almost nothing |
| Airplane mode | 260s | 0 | none |

At that speed 1 GB takes about 4 minutes with the page open.

## Consequences
- **Upload screen wording changes** from "you can leave this page" to "Keep this page open while your files upload. If you leave, the upload pauses and continues when you come back." Leaving during analysis is still fine, because that runs on our servers.
- The page must restart failed files itself when the connection returns or the page is shown again. Airplane mode made two files fail outright, and the test page's own retry continued them.
- The bucket needs a CORS rule that exposes `ETag`. The test used a rule open to any site. Production allows only the app's own address.
- Ask the browser to keep the screen on during uploads (Screen Wake Lock). Not tested here.

## Not tested
- iPhone (none available). Safari may behave differently, so test on a borrowed one before friends are invited.
- The browser closing the page completely, or the user reloading it. The file choice is lost then, unless M1 adds recovery.
- Files over 500 MB, and mobile data.
