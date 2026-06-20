import pytest

VALID_LINK = "https://youtu.be/dQw4w9WgXcQ"
VALID_VIDEO_ID = "dQw4w9WgXcQ"

SAMPLE_BODY = {
    "link": VALID_LINK,
    "fallacies": [
        {
            "timestamp": 120,
            "type": "Ad Hominem",
            "category": "Logical Fallacy",
            "quote": "Exact phrase from video",
            "label": "Short name",
            "brief": "1-sentence explanation",
            "severity": "medium",
        }
    ],
    "summary": "Overall assessment of the video.",
}


@pytest.mark.asyncio
async def test_post_without_token_returns_401(client):
    resp = await client.post("/api/v1/analyses", json=SAMPLE_BODY)
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_register_device_returns_token(client):
    resp = await client.post("/api/v1/devices/register")
    assert resp.status_code == 201
    data = resp.json()
    assert "token" in data
    assert len(data["token"]) > 10


@pytest.mark.asyncio
async def test_register_and_verify_token(client):
    resp = await client.post("/api/v1/devices/register")
    token = resp.json()["token"]

    resp2 = await client.post(
        "/api/v1/analyses",
        json=SAMPLE_BODY,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp2.status_code == 201


@pytest.mark.asyncio
async def test_idempotent_post(client):
    resp = await client.post("/api/v1/devices/register")
    token = resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp1 = await client.post("/api/v1/analyses", json=SAMPLE_BODY, headers=headers)
    assert resp1.status_code == 201
    assert resp1.json()["created"] is True

    resp2 = await client.post("/api/v1/analyses", json=SAMPLE_BODY, headers=headers)
    assert resp2.status_code == 200
    assert resp2.json()["created"] is False


@pytest.mark.asyncio
async def test_get_nonexistent_returns_404(client):
    resp = await client.get(
        "/api/v1/analyses", params={"url": "https://youtu.be/xxxxxxxxxxx"}
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_after_post(client):
    resp = await client.post("/api/v1/devices/register")
    token = resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    await client.post("/api/v1/analyses", json=SAMPLE_BODY, headers=headers)

    resp2 = await client.get("/api/v1/analyses", params={"url": VALID_LINK})
    assert resp2.status_code == 200
    data = resp2.json()
    assert data["video_id"] == VALID_VIDEO_ID
    assert data["summary"] == SAMPLE_BODY["summary"]
    assert len(data["fallacies"]) == 1


@pytest.mark.asyncio
async def test_get_by_video_id(client):
    resp = await client.post("/api/v1/devices/register")
    token = resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    await client.post("/api/v1/analyses", json=SAMPLE_BODY, headers=headers)

    resp2 = await client.get(f"/api/v1/analyses/{VALID_VIDEO_ID}")
    assert resp2.status_code == 200
    assert resp2.json()["video_id"] == VALID_VIDEO_ID


@pytest.mark.asyncio
async def test_get_invalid_url_returns_422(client):
    resp = await client.get("/api/v1/analyses", params={"url": "not-a-youtube-url"})
    assert resp.status_code == 422
