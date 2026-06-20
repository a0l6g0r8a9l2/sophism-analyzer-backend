import re

YT_SHORT_RE = re.compile(r"youtu\.be/([A-Za-z0-9_-]{11})(?=[^A-Za-z0-9_-]|$)")
YT_FULL_RE = re.compile(r"[?&]v=([A-Za-z0-9_-]{11})(?=[^A-Za-z0-9_-]|$)")
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def extract_video_id(url: str) -> str | None:
    if VIDEO_ID_RE.match(url.strip()):
        return url.strip()
    if m := YT_SHORT_RE.search(url):
        return m.group(1)
    if m := YT_FULL_RE.search(url):
        return m.group(1)
    return None
