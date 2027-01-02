# ADR-0034: Google Photos files are copied while the page is open
Status: Proposed (2027-01-02), waiting for the owner

Refines [ADR-0005](0005-media-sources.md) and [ADR-0033](0033-drive-link-first.md).

## Context
Google gives out the chosen files only together with the user's short-lived access token. We promise never to store that token, but a job for the worker is a row in the database. Google also [doesn't say how big a file is](https://developers.google.com/photos/picker/reference/rest/v1/mediaItems).
## Decision
- The token stays in the page. The page talks to Google itself to open the chooser and to list what was chosen.
- For each file the page asks our web server to copy it. The token goes along in that one request, and is never stored or logged. The file goes from Google to private storage without passing through the phone.
- The web server asks only Google Photos' own file servers, also after a redirect.
- Two files are copied at a time. Choosing the same files again continues where it stopped.
## Consequences
- The page has to stay open until the copying is done. Drive links don't need that.
- Videos are Google's converted copies, and photos come without their location.
- One file has to copy within 5 minutes, the most our web host allows for a request. Bigger videos have to be uploaded from the device.
- The web server now handles whole files, a few MB at a time. Only the worker opens them.
- Until Google has checked the app, it shows a warning, and only test users that the owner has added can sign in.
