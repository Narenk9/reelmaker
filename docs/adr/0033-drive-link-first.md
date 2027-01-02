# ADR-0033: Import from a pasted Google Drive link, moved into M1
Status: Proposed (2027-01-02), waiting for the owner

Would refine [ADR-0005](0005-media-sources.md), which has Google Drive and then Google Photos in M5, both through Google's own file choosers.

## Context
The owner wants to paste a link to a Drive folder or a Google Photos album instead of uploading from the phone. Google's official pages, read on 2027-01-02, say:
- **Drive:** a folder shared with "Anyone with the link" can be [listed with an API key](https://developers.google.com/workspace/drive/api/guides/search-files), without the user signing in. They don't say whether an API key is enough to download the files.
- **Photos:** since 2025-03-31 apps can [only read albums they made themselves](https://developers.google.com/photos/support/updates). The remaining way is the Photos Picker, where the user signs in and chooses. It gives [videos as converted copies](https://developers.google.com/photos/picker/guides/media-items), not the originals.
## Decision
- **First, a pasted Drive link**, for folders shared with "Anyone with the link". The worker copies the files to private storage. The usual limits and checks apply.
- **Then Google Photos through the Photos Picker.** Album links are not read, because that would mean scraping a page Google doesn't offer to apps.
- The Drive file chooser (`drive.file`) for folders that aren't shared stays in M5.
- Before building, a small test confirms that an API key can download the files. If it can't, the Drive file chooser comes first instead.
## Consequences
- The user doesn't sign in to Drive, and there is no Google token to protect.
- While the folder is shared, anyone who gets its link can see the files. The app says so, and suggests turning sharing off after the import.
- The worker needs a Google API key that can only use the Drive API.
- The link is not stored after the import.
