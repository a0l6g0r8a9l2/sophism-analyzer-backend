import pytest

from app.services.youtube import extract_video_id


@pytest.mark.parametrize(
    "url,expected",
    [
        ("https://youtu.be/3b9KS2aAEWs", "3b9KS2aAEWs"),
        ("https://youtu.be/3b9KS2aAEWs?si=80WXN-AE40Ixd8GI", "3b9KS2aAEWs"),
        ("http://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtube.com/watch?v=dQw4w9WgXcQ&t=42", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&feature=share", "dQw4w9WgXcQ"),
        ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("  dQw4w9WgXcQ  ", "dQw4w9WgXcQ"),
    ],
)
def test_extract_video_id_valid(url: str, expected: str) -> None:
    assert extract_video_id(url) == expected


@pytest.mark.parametrize(
    "url",
    [
        "https://youtube.com/",
        "https://vimeo.com/123456",
        "not a url at all",
        "https://youtu.be/short",
        "https://youtube.com/watch?v=toolongvideoidentifier",
        "",
    ],
)
def test_extract_video_id_invalid(url: str) -> None:
    assert extract_video_id(url) is None
