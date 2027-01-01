# ADR-0030: The user's own song with two exports is the default
Status: Accepted (2027-01-01)

Supersedes the "library default" part of [ADR-0007](0007-music-modes.md). The three modes and the single pipeline stay.

## Context
The design made a royalty-free library the default. The owner listened to five candidate tracks and found none with the energy people expect from Instagram edits. People want songs by well-known artists. Those can't be licensed for the app, but Instagram and YouTube already offer them inside their own editors.
## Decision
- **Platform sync is the default mode and the first one built, in M1.** The user gives the app an audio file of the song and its title. The app cuts to it and exports **two videos**: one without audio for posting, and one with audio for checking the cut.
- A card says which song to add in Instagram or YouTube, and the exact start time.
- The app recommends posting the video without audio. The one with audio carries the copyright warning from MUSIC.md.
- The app never finds or downloads songs for the user. They confirm the right to use the file they add.
- The library moves to M4 and is optional. Tracks are added only if the owner likes them.
## Consequences
- M1 gains song upload, the second export and the start time card. It no longer needs a library track or its licence page.
- The user has to have the audio file, which streaming apps don't give. This is the main hurdle to watch with friends.
- The song inside Instagram may be a different version, such as an edit with another intro. The start time is then wrong, so the card asks the user to check it by ear.
- Tests use generated audio. Commercial songs are never committed.
