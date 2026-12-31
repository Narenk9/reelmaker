# RESOURCES (verify licences and activity before depending)

## Music and editing references
- Beat This! (beats/downbeats, MIT): https://github.com/CPJKU/beat_this
- All-In-One music structure (**not used**: needs madmom, whose models are non-commercial, [ADR-0026](adr/0026-own-section-finder.md)): https://github.com/mir-aidj/all-in-one
- librosa: https://github.com/librosa/librosa
- PySceneDetect: https://github.com/Breakthrough/PySceneDetect
- CutClaw (agentic auto-editing, has paper; read its design first): https://github.com/GVCLab/CutClaw
- BeatSync-Engine: https://github.com/Merserk/BeatSync-Engine
- beat-synced-edit (librosa + PySceneDetect + Claude skill): https://github.com/ZiadAbdelkarim/beat-synced-edit
- AK-DREAM/DIRECT (Screenwriter/Director/Editor agents for mashups, MIT, small): https://github.com/AK-DREAM/DIRECT
- ViMax paper (agentic video generation; dependency graph, VLM QC): https://arxiv.org/abs/2606.07649
- OpenTimelineIO (optional interchange format for EDL export): https://github.com/AcademySoftwareFoundation/OpenTimelineIO

## Vision models (CPU)
- OpenCV Zoo: YuNet (MIT), SFace (Apache-2.0): https://github.com/opencv/opencv_zoo (see issue #336 re SFace data)
- SigLIP2 (Apache-2.0) via Hugging Face transformers / open_clip
- Depth Anything V2 (Small = Apache-2.0; larger variants may be non-commercial; verify)
- InsightFace: pretrained weights non-commercial, avoid: https://www.insightface.ai/solutions/face-recognition-licensing

## AI
- Gemini pricing: https://aistudio.google.com/docs/pricing · video understanding: https://aistudio.google.com/docs/video-understanding · deprecations: https://aistudio.google.com/docs/deprecations · terms: https://aistudio.google.com/docs/terms

## Infrastructure
- Supabase pricing/limits: https://supabase.com/pricing
- Cloudflare R2 pricing: https://developers.cloudflare.com/r2/pricing/
- Cloud Run pricing: https://cloud.google.com/run/pricing
- Modal pricing: https://modal.com/pricing
- Uppy (S3 multipart): https://uppy.io
- Google Picker API / Drive `drive.file` scope; Google Photos Picker API (Google developer docs)

## Music licensing
- YouTube Audio Library: https://support.google.com/youtube/answer/3376882
- Shorts length: https://support.google.com/youtube/answer/15424877 · Content ID & Shorts: https://support.google.com/youtube/answer/13486873
- Pixabay licence: https://pixabay.com/service/license-summary/ · Content ID claim help: https://pixabay.com/blog/posts/how-to-clear-a-youtube-content-id-claim-with-a-pix-190/
- Uppbeat terms: https://uppbeat.io/user-agreement

## Dev methodology and agent context
- Matt Pocock skills: https://github.com/mattpocock/skills
- Superpowers: https://github.com/obra/superpowers
- Graphify: https://github.com/Graphify-Labs/graphify
