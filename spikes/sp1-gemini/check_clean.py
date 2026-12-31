import json, subprocess
from pathlib import Path
from PIL import Image
bad = 0; n = 0
for p in Path("/out/sp1/media").iterdir():
    n += 1
    if p.suffix == ".jpg": im = Image.open(p); dirty = bool(im.getexif()) or set(im.info) - {"jfif", "jfif_version", "jfif_unit", "jfif_density"}
    else:
        j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(p)], capture_output=True, text=True).stdout)
        tags = set(j["format"].get("tags", {})) | {k for s in j["streams"] for k in s.get("tags", {})}; dirty = tags - {"major_brand", "minor_version", "compatible_brands", "encoder", "language", "handler_name", "vendor_id"}
    if dirty: bad += 1; print(p.name, dirty)
print(n, "files checked;", bad, "still carry metadata")
if bad: raise SystemExit(1)
