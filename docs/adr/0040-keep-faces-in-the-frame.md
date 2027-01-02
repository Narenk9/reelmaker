# ADR-0040: The reel keeps faces in the frame
Status: Proposed (2027-01-02), waiting for the owner

## Context
The reel is upright, so a wide photo or video loses about two thirds of its width. M1 always kept the middle (ADR-0030), and smart crop was planned for M2. In the first reel of a real trip a face was half cut off. SP3 and SP4 had already tested a small face detector (YuNet) on wide shots.
## Decision
- **The worker looks for faces in every file that has to be cropped**, once: in a photo, and four times a second in a video. It runs on our own machine, with YuNet (MIT licence) through OpenCV 4 (Apache 2.0).
- It only finds *where* faces are. It doesn't recognise anyone (that is M2).
- For each shot, the code places the frame so that as many faces as possible are whole, large ones first, and in the middle.
- The frame stands still if that keeps the main face inside. Otherwise it moves evenly with the person, in a straight line. SP4's smoothed path is for M2.
- Without a face, the middle is shown as before.
- The EDL stores the frame of each slot (`crop`), so the same EDL always gives the same video. It isn't an edit op: it follows from the shot.
- The positions are stored with the project in `media_analyses` and go when the file is deleted.
## Consequences
- The worker needs OpenCV, and a model of 230 KB.
- Importing takes a little longer. Files from before are looked at when the next reel is made.
- The reel must be made again, or changed, to show it.
- Faces that are small, turned away or covered can be missed. Two people far apart can't both fit. Moving the frame by hand could come later.
