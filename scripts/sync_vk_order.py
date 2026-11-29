#!/usr/bin/env python3
"""Sync track order in KWhale Favorites or a playlist from a VK F12 export.

Usage:
    python scripts/sync_vk_order.py --input ~/Downloads/vk_tracks.json --target favorites --dry-run
    python scripts/sync_vk_order.py --input ~/Downloads/vk_tracks.json --target favorites
    python scripts/sync_vk_order.py --input ~/Downloads/vk_tracks.json --target playlist --playlist-id 13
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kwhale_agent.bridge import KwhaleBridge
from kwhale_agent.importer import plan_order_sync
from kwhale_agent.playlists.vk import parse_vk_f12_payload


async def run_sync(
    *,
    input_path: Path,
    target: str,
    playlist_id: str | None,
    base_url: str,
    email: str,
    password: str,
    min_score: float,
    dry_run: bool,
    report_path: Path | None,
) -> dict:
    parsed = parse_vk_f12_payload(input_path)
    bridge = KwhaleBridge(base_url=base_url, email=email, password=password)
    try:
        await bridge.login()
        if target == "favorites":
            catalog_tracks = await bridge.list_all_library_tracks(sort="default")
        elif target == "playlist":
            if not playlist_id:
                raise ValueError("--playlist-id is required when --target=playlist")
            pl = await bridge.get_playlist(playlist_id, full_tracks=True)
            catalog_tracks = list(pl.get("tracks") or [])
        else:
            raise ValueError(f"Unsupported target: {target}")

        plan = plan_order_sync(parsed.tracks, catalog_tracks, min_score=min_score)
        apply_result: dict = {}
        if not dry_run and plan["orderedIds"]:
            if target == "favorites":
                apply_result = await bridge.reorder_library_tracks(plan["orderedIds"])
            else:
                assert playlist_id is not None
                apply_result = await bridge.reorder_tracks(playlist_id, plan["orderedIds"])

        summary = {
            "target": target,
            "playlistId": playlist_id,
            "dryRun": dry_run,
            "vkTracks": plan["sourceCount"],
            "kwhaleTracks": plan["catalogCount"],
            "matchedCount": plan["matchedCount"],
            "unmatchedCount": plan["unmatchedCount"],
            "applyResult": apply_result,
            "unmatchedSample": plan["unmatched"][:20],
        }
        if report_path is not None:
            report_path.write_text(
                json.dumps(
                    {
                        **summary,
                        "matched": plan["matched"],
                        "unmatched": plan["unmatched"],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        return summary
    finally:
        await bridge.aclose()


def main() -> int:
    ap = argparse.ArgumentParser(description="Apply VK F12 track order to KWhale favorites or playlist")
    ap.add_argument("--input", required=True, help="Path to vk_tracks.json, saved HTML, or tracklist file")
    ap.add_argument("--target", choices=("favorites", "playlist"), default="favorites")
    ap.add_argument("--playlist-id", default="", help="Playlist ID when --target=playlist")
    ap.add_argument(
        "--base-url",
        default=os.environ.get("KWHALE_BASE_URL", "https://music.dueattendant149.org/v1"),
    )
    ap.add_argument("--email", default=os.environ.get("KWHALE_EMAIL", ""))
    ap.add_argument("--password", default=os.environ.get("KWHALE_PASSWORD", ""))
    ap.add_argument("--min-score", type=float, default=68.0)
    ap.add_argument("--dry-run", action="store_true", help="Match and print report without mutating server order")
    ap.add_argument("--report", default="", help="Optional JSON output file for full matched/unmatched list")
    args = ap.parse_args()

    email = args.email.strip() or input("KWhale email: ").strip()
    password = args.password or getpass.getpass("KWhale password: ")
    report_path = Path(args.report).expanduser() if args.report else None

    result = asyncio.run(
        run_sync(
            input_path=Path(args.input).expanduser(),
            target=args.target,
            playlist_id=args.playlist_id or None,
            base_url=args.base_url,
            email=email,
            password=password,
            min_score=args.min_score,
            dry_run=args.dry_run,
            report_path=report_path,
        )
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
