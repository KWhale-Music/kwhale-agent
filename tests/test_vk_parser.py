"""Tests for VK F12/DOM/al_audio/API parsing and catalog order planning."""

from __future__ import annotations

import json

import httpx
import pytest

from kwhale_agent.importer import plan_order_sync
from kwhale_agent.playlists import fetch_playlist, get_parser
from kwhale_agent.playlists.base import ParseError
from kwhale_agent.playlists.vk import parse_vk_f12_payload


def test_parse_vk_f12_json_file_and_dedupe(tmp_path):
    payload = {
        "source": "vk_f12",
        "url": "https://vk.com/audios12345",
        "title": "Мои аудио",
        "tracks": [
            {
                "position": 0,
                "externalId": "123_10",
                "title": "Track &amp; One",
                "artist": "Artist A, Artist B",
                "durationSec": 215,
            },
            {
                "position": 1,
                "externalId": "123_10",
                "title": "Track &amp; One",
                "artist": "Artist A, Artist B",
                "durationSec": 215,
            },
            {
                "position": 2,
                "externalId": "123_11",
                "title": "Second Song",
                "artist": "Solo",
                "durationSec": "3:20",
            },
        ],
    }
    p = tmp_path / "vk_tracks.json"
    p.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    parsed = parse_vk_f12_payload(p)
    assert parsed.platform == "vk"
    assert parsed.title == "Мои аудио"
    assert parsed.track_count == 2
    assert parsed.tracks[0].title == "Track & One"
    assert parsed.tracks[0].artists == ["Artist A", "Artist B"]
    assert parsed.tracks[0].duration_sec == 215
    assert parsed.tracks[1].duration_sec == 200
    assert parsed.tracks[1].position == 1


def test_parse_vk_al_audio_network_and_html_formats():
    al_audio_raw = '<!--{"payload":[0,[{"list":[[100,-5,"","First Track","Performer X",180],[101,-5,"","Second Track","Performer Y",240]]}]]}'
    pl_net = parse_vk_f12_payload(al_audio_raw)
    assert pl_net.track_count == 2
    assert [t.title for t in pl_net.tracks] == ["First Track", "Second Track"]
    assert pl_net.tracks[0].external_id == "-5_100"
    assert pl_net.tracks[1].duration_sec == 240

    html_raw = """
    <div class="audio_row" data-audio="[201,10,&quot;&quot;,&quot;Old DOM &amp; Song&quot;,&quot;Artist Old&quot;,195]"></div>
    <div class="audio_row" data-full-id="10_202">
      <div class="audio_row__title_inner">Fallback Row</div>
      <div class="audio_row__performers">Band Z</div>
      <div class="audio_row__duration">4:05</div>
    </div>
    """
    pl_html = parse_vk_f12_payload(html_raw)
    # data-audio rows take precedence cleanly when present
    assert pl_html.track_count == 1
    assert pl_html.tracks[0].title == "Old DOM & Song"
    assert pl_html.tracks[0].duration_sec == 195

    dom_only_html = """
    <div class="audio_row" data-full-id="10_300">
      <div class="audio_row__title_inner">Modern Row</div>
      <div class="audio_row__performers">New Artist feat. Guest</div>
      <div class="audio_row__duration">2:30</div>
    </div>
    """
    pl_dom = parse_vk_f12_payload(dom_only_html)
    assert pl_dom.track_count == 1
    assert pl_dom.tracks[0].external_id == "10_300"
    assert pl_dom.tracks[0].artists == ["New Artist", "Guest"]
    assert pl_dom.tracks[0].duration_sec == 150


@pytest.mark.asyncio
async def test_vk_parser_supports_f12_payload_and_paginated_api_with_access_key(monkeypatch):
    inline_json = json.dumps(
        {
            "source": "vk_f12",
            "tracks": [{"title": "Local Exported", "artist": "Author", "durationSec": 123}],
        }
    )
    pl_local = await fetch_playlist("", inline_json)
    assert pl_local.platform == "vk"
    assert pl_local.tracks[0].title == "Local Exported"

    calls = []

    def fake_client(*a, **kw):
        class C:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *a):
                return None

            async def get(self, url, params=None, **kw):
                calls.append(dict(params or {}))
                offset = (params or {}).get("offset", 0)
                if offset == 0:
                    return httpx.Response(
                        200,
                        json={
                            "response": {
                                "count": 1001,
                                "items": [{"id": i, "artist": "Art", "title": f"S{i}", "duration": 90} for i in range(1000)],
                            }
                        },
                    )
                return httpx.Response(
                    200,
                    json={
                        "response": {
                            "count": 1001,
                            "items": [{"id": 1000, "artist": "Art", "title": "Last", "duration": 95}],
                        }
                    },
                )

        return C()

    monkeypatch.setattr(httpx, "AsyncClient", fake_client)
    monkeypatch.setenv("KWHALE_AGENT_VK_TOKEN", "tok-test")
    pl_api = await get_parser("vk").fetch_playlist(
        "https://vk.com/audio?z=audio_playlist123_456/hashXYZ"
    )
    assert pl_api.track_count == 1001
    assert calls[0]["access_key"] == "hashXYZ"
    assert calls[1]["offset"] == 1000


def test_parse_vk_f12_payload_rejects_empty():
    with pytest.raises(ParseError):
        parse_vk_f12_payload("{}")


def test_plan_order_sync_matches_in_exact_vk_order():
    vk_dump = parse_vk_f12_payload(
        json.dumps(
            {
                "source": "vk_f12",
                "tracks": [
                    {"title": "Song B (Remastered)", "artist": "Miles Quartet", "durationSec": 200},
                    {"title": "Missing Track", "artist": "Nobody", "durationSec": 180},
                    {"title": "Song A", "artist": "Alpha Band", "durationSec": 180},
                ],
            }
        )
    )
    kwhale_catalog = [
        {"id": "10", "title": "Song A", "artists": [{"name": "Alpha Band"}], "durationMs": 180_000},
        {"id": "20", "title": "Song B", "artists": [{"name": "Miles Quartet"}], "durationMs": 201_000},
        {"id": "30", "title": "Extra Tail Track", "artists": [{"name": "Other"}], "durationMs": 220_000},
    ]
    plan = plan_order_sync(vk_dump.tracks, kwhale_catalog)
    assert plan["orderedIds"] == ["20", "10"]
    assert plan["matchedCount"] == 2
    assert plan["unmatchedCount"] == 1
    assert plan["unmatched"][0]["title"] == "Missing Track"
