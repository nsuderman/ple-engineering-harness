"""Image input for the model (T-019): image files, PDF pages and image results from app tools.

The `view_image` tool returns text to the conversation and queues the picture. The picture is
sent with the next model call only, as a short user message after the tool results, so the
history stays text and each picture costs context once. The model is told to note what it
needs from the picture, or view it again.

Decoding, PDF rendering, cropping and downscaling run here in the serve container (Pillow,
PyMuPDF), so they do not depend on what the task container has installed.
"""

from __future__ import annotations

import base64
import io
import os
import posixpath
from typing import Any

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff")
DEFAULT_MAX_SIDE = int(os.environ.get("IMAGE_MAX_SIDE", "1568"))
MAX_SIDE_CAP = 2048
MAX_BYTES_SENT = 1_500_000  # above this a PNG is re-encoded as JPEG
PDF_DPI = 150
MAX_PENDING = 4             # pictures queued for one model call


def vision_enabled(model_name: str) -> bool:
  """Whether the declared model takes image input. `HARNESS_VISION=0/1` overrides."""
  forced = os.environ.get("HARNESS_VISION", "").strip().lower()
  if forced in ("0", "false", "off", "no"):
    return False
  if forced in ("1", "true", "on", "yes"):
    return True
  return "gpt-oss" not in (model_name or "").lower()


def _parse_region(region: Any) -> tuple[float, float, float, float] | None:
  """Parses "x0,y0,x1,y1" as fractions of the width and height (0 to 1)."""
  if region in (None, "", []):
    return None
  vals = region if isinstance(region, (list, tuple)) else str(region).replace(" ", "").split(",")
  try:
    x0, y0, x1, y1 = (float(v) for v in vals)
  except (TypeError, ValueError):
    raise ValueError("region must be four fractions x0,y0,x1,y1 between 0 and 1,"
                     " for example 0,0,0.5,0.5 for the top-left quarter") from None
  x0, x1 = sorted((max(0.0, min(1.0, x0)), max(0.0, min(1.0, x1))))
  y0, y1 = sorted((max(0.0, min(1.0, y0)), max(0.0, min(1.0, y1))))
  if x1 - x0 < 0.02 or y1 - y0 < 0.02:
    raise ValueError("region is too small; give at least 2% of the width and height")
  return x0, y0, x1, y1


def _encode(img: Any) -> tuple[bytes, str]:
  """Encodes as PNG (best for line drawings), or JPEG when the PNG is too large."""
  buf = io.BytesIO()
  img.save(buf, "PNG", optimize=True)
  data = buf.getvalue()
  if len(data) <= MAX_BYTES_SENT:
    return data, "image/png"
  buf = io.BytesIO()
  img.convert("RGB").save(buf, "JPEG", quality=85)
  return buf.getvalue(), "image/jpeg"


def render(data: bytes, name: str, page: int | None = None, region: Any = None,
           max_side: int | None = None) -> dict[str, Any]:
  """Turns image or PDF bytes into a picture for the model.

  Args:
    data: the file's bytes.
    name: the file name (its extension picks the decoder).
    page: 1-based PDF page; ignored for images.
    region: optional crop "x0,y0,x1,y1" in fractions of the page or image.
    max_side: longest side of the result in pixels.

  Returns:
    {data_url, width, height, source_size, pages, note}.

  Raises:
    ValueError: the file cannot be shown (unknown type, bad page, bad region).
  """
  from PIL import Image  # pylint: disable=import-outside-toplevel

  side = max(256, min(int(max_side or DEFAULT_MAX_SIDE), MAX_SIDE_CAP))
  box = _parse_region(region)
  ext = posixpath.splitext(name.lower())[1]
  pages = None
  if ext == ".pdf" or data[:5] == b"%PDF-":
    import pymupdf  # pylint: disable=import-outside-toplevel

    doc = pymupdf.open(stream=data, filetype="pdf")
    try:
      pages = doc.page_count
      pno = int(page or 1)
      if not 1 <= pno <= pages:
        raise ValueError(f"page {pno} is out of range: the PDF has {pages} page(s)")
      pg = doc[pno - 1]
      rect = pg.rect
      clip = rect
      if box:
        clip = pymupdf.Rect(rect.x0 + box[0] * rect.width, rect.y0 + box[1] * rect.height,
                            rect.x0 + box[2] * rect.width, rect.y0 + box[3] * rect.height)
      # Render at a resolution that lands near `side` pixels, capped at PDF_DPI * 4.
      longest_pt = max(clip.width, clip.height) or 1.0
      dpi = max(36, min(int(side / longest_pt * 72), PDF_DPI * 4))
      pix = pg.get_pixmap(dpi=dpi, clip=clip)
      img = Image.open(io.BytesIO(pix.tobytes("png")))
      source_size = (int(rect.width), int(rect.height))
    finally:
      doc.close()
  elif ext in IMAGE_EXTS or ext == "":
    try:
      img = Image.open(io.BytesIO(data))
      img.load()
    except Exception as exc:  # pylint: disable=broad-except
      raise ValueError(f"cannot decode {name} as an image ({exc})") from None
    if getattr(img, "n_frames", 1) > 1:
      img.seek(0)
    source_size = img.size
    if box:
      w, h = img.size
      img = img.crop((int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)))
  else:
    raise ValueError(f"{name} is not an image or PDF; view_image reads"
                     f" {', '.join(IMAGE_EXTS)} and .pdf")
  if img.mode not in ("RGB", "L"):
    bg = Image.new("RGB", img.size, "white")
    rgba = img.convert("RGBA")
    bg.paste(rgba, mask=rgba.split()[-1])
    img = bg
  scaled = max(img.size) > side
  if scaled:
    img.thumbnail((side, side), Image.LANCZOS)
  raw, mime = _encode(img)
  note = ""
  if scaled or (box is None and max(source_size) > side * 1.5):
    note = (" Downscaled to fit; for fine print, view a region (for example region"
            " '0,0,0.5,0.5' is the top-left quarter).")
  return {
      "data_url": f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}",
      "width": img.size[0],
      "height": img.size[1],
      "source_size": source_size,
      "pages": pages,
      "note": note,
  }


def from_base64(b64: str, mime: str, max_side: int | None = None) -> dict[str, Any]:
  """Renders base64 image content (for example an app tool's image result)."""
  ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif",
         "image/webp": ".webp"}.get((mime or "").lower(), ".png")
  return render(base64.b64decode(b64), "app_image" + ext, max_side=max_side)


def user_message(pending: list[dict[str, Any]]) -> dict[str, Any]:
  """Builds the transient user message that carries queued pictures to the model."""
  content: list[dict[str, Any]] = [{
      "type": "text",
      "text": ("Pictures requested by your last tool call(s) follow. They are shown on this"
               " turn only: write down what you need from them now (in your notes or"
               " working files), or view them again later."),
  }]
  for item in pending[:MAX_PENDING]:
    content.append({"type": "text", "text": item["label"]})
    content.append({"type": "image_url", "image_url": {"url": item["data_url"]}})
  return {"role": "user", "content": content}
