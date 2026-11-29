"""VK Music parser: DevTools F12 dumps, Network al_audio/audio.get JSON, saved HTML, and optional API.

Supported inputs:
  * F12 console export JSON (`vk_f12_export.js`) -> no VK token required
  * Network `al_audio.php` / `audio.get` JSON response -> no VK token required
  * Saved VK HTML (`data-audio` attributes or `.audio_row` DOM) -> no VK token required
  * Local file path (`.json`, `.html`, `.htm`, `.txt`) pointing to any of the above
  * VK playlist URLs (`vk.com/music/album/...`, `vk.com/audio?z=audio_playlist...`)
    when `KWHALE_AGENT_VK_TOKEN` is configured.
"""

from __future__ import annotations

import html
import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx

from .base import ParsedPlaylist, ParseError, PlaylistParser, TrackRef
from .textlist import TextListParser

_API = "https://api.vk.ru/method/audio.get"
_V = "5.131"
_REF_RE = re.compile(
    r"(?:audio_playlist|album/)?(-?\d+)[_-](\d+)(?:(?:[_/]|%2F)([A-Za-z0-9]+))?"
)
_TAG_RE = re.compile(r"<[^>]+>")


def _clean_html_text(value: Any) -> str:
    if value is None:
        return ""
    stripped = _TAG_RE.sub(" ", str(value))
    return PlaylistParser.clean_title(html.unescape(stripped))


def _parse_duration(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return max(0, round(value))
    raw = str(value).strip()
    if raw.isdigit():
        return int(raw)
    parts = raw.split(":")
    if 2 <= len(parts) <= 3 and all(p.isdigit() for p in parts):
        sec = 0
        for p in parts:
            sec = sec * 60 + int(p)
        return sec
    return 0


def _ref_from_dict(item: dict[str, Any], pos: int, fallback_owner: str = "") -> TrackRef | None:
    title = _clean_html_text(item.get("title") or "")
    if not title:
        return None
    raw_artists = item.get("artists")
    if isinstance(raw_artists, list):
        artists = [
            _clean_html_text(a.get("name") if isinstance(a, dict) else a)
            for a in raw_artists
        ]
        artists = [a for a in artists if a]
    else:
        artist_text = _clean_html_text(
            item.get("artist") or item.get("performer") or ""
        )
        artists = PlaylistParser.split_artists(artist_text)
    if not artists:
        artists = ["Unknown"]

    duration = _parse_duration(item.get("durationSec") or item.get("duration") or 0)
    ext_id = str(item.get("externalId") or "").strip()
    if not ext_id and item.get("id") is not None:
        owner = item.get("owner_id", fallback_owner)
        ext_id = f"{owner}_{item['id']}" if owner != "" else str(item["id"])

    return TrackRef(
        title=title,
        artists=artists,
        album=_clean_html_text(item.get("album") or ""),
        duration_sec=duration,
        external_id=ext_id,
        url=str(item.get("url") or ""),
        position=pos,
    )


def _ref_from_vk_tuple(row: list[Any], pos: int) -> TrackRef | None:
    # VK al_audio / data-audio tuple: [audio_id, owner_id, url, title, artist, duration, ...]
    if len(row) < 6:
        return None
    title = _clean_html_text(row[3])
    if not title:
        return None
    artist = _clean_html_text(row[4])
    artists = PlaylistParser.split_artists(artist) or ["Unknown"]
    ext_id = f"{row[1]}_{row[0]}" if row[0] is not None and row[1] is not None else ""
    return TrackRef(
        title=title,
        artists=artists,
        duration_sec=_parse_duration(row[5]),
        external_id=ext_id,
        url=str(row[2] or ""),
        position=pos,
    )


def _walk_al_audio_lists(node: Any) -> list[list[Any]]:
    found: list[list[Any]] = []
    if isinstance(node, dict):
        lst = node.get("list")
        if isinstance(lst, list) and lst and isinstance(lst[0], list):
            found.extend(lst)
        for v in node.values():
            found.extend(_walk_al_audio_lists(v))
    elif isinstance(node, list):
        for item in node:
            found.extend(_walk_al_audio_lists(item))
    return found


class _VkDomParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tuple_tracks: list[TrackRef] = []
        self.dom_tracks: list[TrackRef] = []
        self._in_row = False
        self._row_depth = 0
        self._cur_ext_id = ""
        self._cur_title: list[str] = []
        self._cur_artist: list[str] = []
        self._cur_dur: list[str] = []
        self._capture: str | None = None
        self._capture_depth = 0
        self._seen: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        raw_audio = attr_map.get("data-audio")
        if raw_audio:
            try:
                parsed = json.loads(html.unescape(raw_audio))
                if isinstance(parsed, list):
                    tr = _ref_from_vk_tuple(parsed, len(self.tuple_tracks))
                    if tr:
                        key = tr.external_id or tr.match_key
                        if key not in self._seen:
                            self._seen.add(key)
                            self.tuple_tracks.append(tr)
            except (json.JSONDecodeError, TypeError):
                pass

        cls = attr_map.get("class") or ""
        if not self._in_row and ("audio_row" in cls or attr_map.get("data-testid") == "AudioRow"):
            self._in_row = True
            self._row_depth = 1
            self._cur_ext_id = attr_map.get("data-full-id") or ""
            self._cur_title, self._cur_artist, self._cur_dur = [], [], []
            self._capture = None
            return

        if self._in_row:
            self._row_depth += 1
            if "title_inner" in cls or "AudioRow__title" in cls:
                self._capture, self._capture_depth = "title", self._row_depth
            elif "performer" in cls or "AudioRow__performer" in cls:
                self._capture, self._capture_depth = "artist", self._row_depth
            elif "duration" in cls or "AudioRow__duration" in cls:
                self._capture, self._capture_depth = "dur", self._row_depth

    def handle_data(self, data: str) -> None:
        if self._in_row and self._capture:
            if self._capture == "title":
                self._cur_title.append(data)
            elif self._capture == "artist":
                self._cur_artist.append(data)
            elif self._capture == "dur":
                self._cur_dur.append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self._in_row:
            return
        if self._capture and self._row_depth == self._capture_depth:
            self._capture = None
        self._row_depth -= 1
        if self._row_depth <= 0:
            self._in_row = False
            title = _clean_html_text("".join(self._cur_title))
            artist = _clean_html_text("".join(self._cur_artist))
            if title:
                tr = TrackRef(
                    title=title,
                    artists=PlaylistParser.split_artists(artist) or ["Unknown"],
                    duration_sec=_parse_duration("".join(self._cur_dur)),
                    external_id=self._cur_ext_id,
                    position=len(self.dom_tracks),
                )
                key = tr.external_id or tr.match_key
                if key not in self._seen:
                    self._seen.add(key)
                    self.dom_tracks.append(tr)


def _dedupe_tracks(tracks: list[TrackRef]) -> list[TrackRef]:
    seen: set[str] = set()
    out: list[TrackRef] = []
    for t in tracks:
        key = t.external_id or f"{t.match_key}::{t.duration_sec}"
        if key in seen:
            continue
        seen.add(key)
        t.position = len(out)
        out.append(t)
    return out


def parse_vk_f12_payload(
    raw_or_path: str | Path,
    *,
    title: str = "VK Export",
    url: str = "",
) -> ParsedPlaylist:
    """Parse a VK F12 JSON dump, al_audio/audio.get payload, saved HTML, or file."""
    source_path: Path | None = None
    if isinstance(raw_or_path, Path):
        source_path = raw_or_path
    elif isinstance(raw_or_path, str):
        candidate = raw_or_path.strip()
        if candidate and "\n" not in candidate and len(candidate) < 512:
            p = Path(candidate).expanduser()
            if p.is_file():
                source_path = p

    if source_path is not None:
        raw = source_path.read_text(encoding="utf-8-sig")
        if title == "VK Export":
            title = source_path.stem
    else:
        raw = str(raw_or_path or "")

    stripped = raw.strip()
    if stripped.startswith("<!--"):
        stripped = stripped[4:].lstrip()

    if stripped.startswith(("{", "[")):
        try:
            data = json.loads(stripped)
        except json.JSONDecodeError as e:
            raise ParseError(f"vk f12: invalid JSON ({e})") from e

        resolved_title = title
        resolved_url = url
        tracks: list[TrackRef] = []

        if isinstance(data, list):
            for idx, entry in enumerate(data):
                if isinstance(entry, dict):
                    tr = _ref_from_dict(entry, idx)
                elif isinstance(entry, list):
                    tr = _ref_from_vk_tuple(entry, idx)
                else:
                    tr = None
                if tr:
                    tracks.append(tr)
        elif isinstance(data, dict):
            resolved_title = str(data.get("title") or resolved_title)
            resolved_url = str(data.get("url") or resolved_url)
            if isinstance(data.get("tracks"), list):
                for idx, entry in enumerate(data["tracks"]):
                    if isinstance(entry, dict):
                        tr = _ref_from_dict(entry, idx)
                        if tr:
                            tracks.append(tr)
            elif isinstance(data.get("response"), dict) and isinstance(data["response"].get("items"), list):
                for idx, entry in enumerate(data["response"]["items"]):
                    if isinstance(entry, dict):
                        tr = _ref_from_dict(entry, idx)
                        if tr:
                            tracks.append(tr)
            else:
                for idx, row in enumerate(_walk_al_audio_lists(data)):
                    tr = _ref_from_vk_tuple(row, idx)
                    if tr:
                        tracks.append(tr)

        tracks = _dedupe_tracks(tracks)
        if not tracks:
            raise ParseError("vk f12: JSON payload contained no tracks")
        return ParsedPlaylist(
            platform="vk",
            ref=str(source_path or "vk_f12"),
            url=resolved_url,
            title=resolved_title,
            tracks=tracks,
        )

    if "data-audio" in stripped or "audio_row" in stripped or "AudioRow" in stripped:
        parser = _VkDomParser()
        parser.feed(stripped)
        tracks = _dedupe_tracks(parser.tuple_tracks or parser.dom_tracks)
        if not tracks:
            raise ParseError("vk f12: HTML contained no audio rows")
        return ParsedPlaylist(
            platform="vk",
            ref=str(source_path or "vk_html"),
            url=url,
            title=title,
            tracks=tracks,
        )

    # Plain copied 'Artist - Title' lines fallback
    text_parsed = TextListParser.parse_text(raw, title=title)
    if text_parsed.tracks:
        text_parsed.platform = "vk"
        return text_parsed

    raise ParseError("vk f12: unsupported or empty export payload")


def _extract_vk_playlist_ids(ref: str) -> tuple[str, str, str | None] | None:
    access_key: str | None = None
    if ref.startswith(("http://", "https://")):
        qs = parse_qs(urlparse(ref).query)
        if qs.get("access_key"):
            access_key = qs["access_key"][0]
        if qs.get("z"):
            ref = qs["z"][0]
    m = _REF_RE.search(ref)
    if not m:
        return None
    owner_id, playlist_id, hash_part = m.group(1), m.group(2), m.group(3)
    return owner_id, playlist_id, access_key or hash_part


class VkPlaylistParser(PlaylistParser):
    platform = "vk"
    aliases = ("вк", "vk-music", "vk-музыка", "вконтакте")
    url_hosts = ("vk.com", "m.vk.com", "vk.ru")
    needs_auth = True

    def can_parse(self, ref: str) -> bool:
        s = (ref or "").strip()
        if not s:
            return False
        if any(h in s for h in self.url_hosts) or _REF_RE.fullmatch(s):
            return True
        if s.startswith(("{", "[")) and ('"vk_f12"' in s or '"tracks"' in s or '"al_audio"' in s):
            return True
        if "data-audio=" in s or "audio_row" in s:
            return True
        if "\n" not in s and len(s) < 512:
            p = Path(s).expanduser()
            if p.is_file() and p.suffix.lower() in (".json", ".html", ".htm"):
                head = p.read_text(encoding="utf-8-sig", errors="ignore")[:2048]
                if any(tok in head for tok in ("vk_f12", "data-audio", "audio_row", "audio.get")):
                    return True
        return False

    async def fetch_playlist(self, ref: str) -> ParsedPlaylist:
        s = (ref or "").strip()
        # File or inline F12 / DOM / Network dump does not require a VK token.
        if (
            s.startswith(("{", "["))
            or "data-audio" in s
            or "audio_row" in s
            or ("\n" not in s and len(s) < 512 and Path(s).expanduser().is_file())
        ):
            return parse_vk_f12_payload(s)

        ids = _extract_vk_playlist_ids(ref)
        if not ids:
            raise ParseError(f"vk: cannot parse playlist ref {ref!r}")
        owner_id, playlist_id, access_key = ids

        token = os.environ.get("KWHALE_AGENT_VK_TOKEN") or os.environ.get("Kwhale_AGENT_VK_TOKEN") or ""
        if not token:
            raise ParseError(
                "vk: set KWHALE_AGENT_VK_TOKEN or export your playlist/library via F12 (vk_f12_export.js)"
            )

        all_items: list[dict[str, Any]] = []
        offset = 0
        page_size = 1000
        async with httpx.AsyncClient(timeout=30.0) as http:
            while True:
                params: dict[str, Any] = {
                    "owner_id": owner_id,
                    "playlist_id": playlist_id,
                    "offset": offset,
                    "count": page_size,
                    "access_token": token,
                    "v": _V,
                }
                if access_key:
                    params["access_key"] = access_key
                r = await http.get(_API, params=params)
                body = r.json() or {}
                if "error" in body:
                    raise ParseError(f"vk api error: {body['error'].get('error_msg')}")
                resp = body.get("response") or {}
                items = resp.get("items") or []
                if not items:
                    break
                all_items.extend(items)
                total = int(resp.get("count") or 0)
                offset += len(items)
                if len(items) < page_size or (total > 0 and offset >= total):
                    break

        tracks: list[TrackRef] = []
        for i, item in enumerate(all_items):
            if isinstance(item, dict):
                tr = _ref_from_dict(item, i, fallback_owner=owner_id)
                if tr:
                    tracks.append(tr)
        return ParsedPlaylist(
            platform=self.platform,
            ref=f"{owner_id}_{playlist_id}",
            url=f"https://vk.com/music/album/{owner_id}_{playlist_id}",
            title=f"VK playlist {playlist_id}",
            tracks=_dedupe_tracks(tracks),
        )
