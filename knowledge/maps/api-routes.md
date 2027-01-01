---
verified_at: 2027-01-01 · server 392d48b · android 28c7733 · desktop 623b076 · discord 154a2a7 · agent 6fb50d1
owns: kwhale-v3/server-rs/crates/kwhale-api/src/lib.rs, kwhale-android/api/openapi.yaml, KwhaleApi.kt
breaks_if: добавляется, удаляется или переименовывается HTTP-роут в Axum или метод в KwhaleApi
layer: public
doc_type: map
---

# Auto-Generated Map: HTTP Routes (Axum ↔ OpenAPI ↔ Android)

> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.

<!-- auto:start:api_routes -->
### Public Core API (`/v1`) (84 routes)

| Method | Path | Rust Handler | Location | Android `KwhaleApi` |
|---|---|---|---|---|
| `GET` | `/v1/health` | `routes::health::v1_health` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/health.rs:16` | `KwhaleApi.health` (:474) |
| `GET` | `/v1/config` | `routes::health::v1_config` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/health.rs:20` | `KwhaleApi.config` (:472) |
| `POST` | `/v1/auth/register` | `routes::auth::register` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:100` | `KwhaleApi.register` (:75) |
| `POST` | `/v1/auth/login` | `routes::auth::login` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:227` | `KwhaleApi.login` (:90) |
| `POST` | `/v1/auth/refresh` | `routes::auth::refresh` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:301` | — |
| `POST` | `/v1/auth/logout` | `routes::auth::logout` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:346` | `KwhaleApi.logout` (:103) |
| `GET` | `/v1/me` | `routes::auth::get_me` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:358` | `KwhaleApi.me` (:118) |
| `PATCH` | `/v1/me` | `routes::auth::patch_me` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:362` | `KwhaleApi.updateMe` (:120) |
| `PUT` | `/v1/me/password` | `routes::auth::change_my_password` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/auth.rs:416` | `KwhaleApi.changePassword` (:125) |
| `GET` | `/v1/tracks/{trackId}` | `routes::catalog::get_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:43` | `KwhaleApi.track` (:168) |
| `GET` | `/v1/tracks/{trackId}/info` | `routes::catalog::get_track_info` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:55` | `KwhaleApi.trackInfo` (:169) |
| `GET` | `/v1/tracks/{trackId}/stream-link` | `routes::catalog::get_track_stream_link` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:125` | `KwhaleApi.trackStreamLink` (:170) |
| `GET` | `/v1/tracks/{trackId}/stream` | `routes::stream::get_stream` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs:109` | — |
| `HEAD` | `/v1/tracks/{trackId}/stream` | `routes::stream::head_stream` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs:129` | — |
| `GET` | `/v1/tracks/{trackId}/stream/{quality}` | `routes::stream::get_stream_quality` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs:149` | — |
| `HEAD` | `/v1/tracks/{trackId}/stream/{quality}` | `routes::stream::head_stream_quality` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs:171` | — |
| `GET` | `/v1/tracks/{trackId}/download` | `routes::stream::download_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/stream.rs:248` | — |
| `GET` | `/v1/search` | `routes::search::search` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/search.rs:51` | `KwhaleApi.search` (:142) |
| `GET` | `/v1/search/suggestions` | `routes::search::suggestions` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/search.rs:415` | `KwhaleApi.suggestions` (:158) |
| `GET` | `/v1/search/history` | `routes::search::get_history` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/search.rs:463` | `KwhaleApi.searchHistory` (:161) |
| `DELETE` | `/v1/search/history` | `routes::search::clear_history` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/search.rs:480` | `KwhaleApi.clearSearchHistory` (:164) |
| `GET` | `/v1/tracks/{trackId}/lyrics` | `routes::catalog::get_lyrics` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:172` | `KwhaleApi.lyrics` (:378) |
| `GET` | `/v1/tracks/{trackId}/similar` | `routes::recommendations::similar_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:415` | `KwhaleApi.similarTracks` (:172) |
| `PUT` | `/v1/tracks/{trackId}/like` | `routes::catalog::like_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:258` | `KwhaleApi.like` (:336) |
| `DELETE` | `/v1/tracks/{trackId}/like` | `routes::catalog::unlike_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:273` | `KwhaleApi.unlike` (:337) |
| `PUT` | `/v1/tracks/{trackId}/dislike` | `routes::catalog::dislike_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:306` | `KwhaleApi.dislike` (:338) |
| `DELETE` | `/v1/tracks/{trackId}/dislike` | `routes::catalog::undislike_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:327` | `KwhaleApi.undislike` (:339) |
| `POST` | `/v1/tracks/{trackId}/censorship` | `routes::catalog::report_censorship` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:348` | `KwhaleApi.reportCensorship` (:342) |
| `DELETE` | `/v1/tracks/{trackId}/censorship` | `routes::catalog::cancel_censorship` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:558` | `KwhaleApi.cancelCensorshipReport` (:360) |
| `GET` | `/v1/albums/{albumId}` | `routes::catalog::get_album` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:642` | `KwhaleApi.album` (:174) |
| `GET` | `/v1/albums/{albumId}/tracks` | `routes::catalog::get_album_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:664` | `KwhaleApi.albumTracks` (:175) |
| `PUT` | `/v1/albums/{albumId}/like` | `routes::catalog::like_album` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:686` | `KwhaleApi.likeAlbum` (:305) |
| `DELETE` | `/v1/albums/{albumId}/like` | `routes::catalog::unlike_album` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:710` | `KwhaleApi.unlikeAlbum` (:306) |
| `PUT` | `/v1/albums/{albumId}/tracks/like` | `routes::catalog::like_album_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:724` | `KwhaleApi.likeAlbumTracks` (:313) |
| `GET` | `/v1/artists/{artistId}` | `routes::catalog::get_artist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:814` | `KwhaleApi.artist` (:181) |
| `GET` | `/v1/artists/{artistId}/albums` | `routes::catalog::get_artist_albums` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:860` | `KwhaleApi.artistAlbums` (:182) |
| `GET` | `/v1/artists/{artistId}/tracks` | `routes::catalog::get_artist_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:888` | `KwhaleApi.artistTracks` (:191) |
| `GET` | `/v1/artists/{artistId}/top-tracks` | `routes::catalog::get_artist_top_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:913` | `KwhaleApi.artistTopTracks` (:188) |
| `PUT` | `/v1/artists/{artistId}/like` | `routes::catalog::like_artist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:1001` | `KwhaleApi.likeArtist` (:309) |
| `DELETE` | `/v1/artists/{artistId}/like` | `routes::catalog::unlike_artist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:1026` | `KwhaleApi.unlikeArtist` (:310) |
| `POST` | `/v1/artists/{artistId}/sync` | `routes::catalog::sync_artist_now` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:1090` | `KwhaleApi.syncArtist` (:197) |
| `GET` | `/v1/artists/{artistId}/sync` | `routes::catalog::sync_artist_status` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/catalog.rs:1052` | `KwhaleApi.artistSyncStatus` (:200) |
| `GET` | `/v1/home` | `routes::library::home` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:45` | `KwhaleApi.home` (:135) |
| `GET` | `/v1/library/tracks` | `routes::library::library_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:96` | `KwhaleApi.libraryTracks` (:215) |
| `PUT` | `/v1/library/tracks/order` | `routes::library::reorder_library_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:185` | `KwhaleApi.reorderLibraryTracks` (:240) |
| `GET` | `/v1/library/revision` | `routes::library::library_revision` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:252` | `KwhaleApi.libraryRevision` (:237) |
| `GET` | `/v1/library/playlists` | `routes::library::library_playlists` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:378` | `KwhaleApi.libraryPlaylists` (:231) |
| `GET` | `/v1/library/albums` | `routes::library::library_albums` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:430` | `KwhaleApi.libraryAlbums` (:234) |
| `GET` | `/v1/history` | `routes::library::history` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:460` | `KwhaleApi.history` (:246) |
| `DELETE` | `/v1/history` | `routes::library::clear_history` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:522` | `KwhaleApi.clearHistory` (:249) |
| `POST` | `/v1/events` | `routes::library::send_events` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:535` | `KwhaleApi.sendEvents` (:464) |
| `GET` | `/v1/scoring/profiles/{label}` | `routes::library::get_scoring_profile` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:575` | — |
| `PUT` | `/v1/scoring/profiles/{label}` | `routes::library::put_scoring_profile` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/library.rs:599` | — |
| `GET` | `/v1/recommendations/top-artists` | `routes::recommendations::top_artists` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:78` | `KwhaleApi.topArtists` (:383) |
| `GET` | `/v1/recommendations/genres` | `routes::recommendations::genres` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:132` | `KwhaleApi.genres` (:386) |
| `POST` | `/v1/recommendations/shuffle` | `routes::recommendations::smart_shuffle` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:187` | `KwhaleApi.smartShuffle` (:399) |
| `GET` | `/v1/recommendations/onboarding` | `routes::recommendations::get_onboarding` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:222` | `KwhaleApi.onboarding` (:389) |
| `PUT` | `/v1/recommendations/onboarding` | `routes::recommendations::update_onboarding` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:282` | `KwhaleApi.updateOnboarding` (:392) |
| `GET` | `/v1/mixes` | `routes::recommendations::mixes` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:325` | `KwhaleApi.mixes` (:420) |
| `GET` | `/v1/mixes/{mixId}/tracks` | `routes::recommendations::mix_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:357` | `KwhaleApi.mixTracks` (:430) |
| `POST` | `/v1/mixes/prompt` | `routes::recommendations::prompt_mix` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/recommendations.rs:385` | `KwhaleApi.promptMix` (:437) |
| `GET` | `/v1/playlists` | `routes::playlists::list_playlists` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:133` | `KwhaleApi.playlists` (:205) |
| `POST` | `/v1/playlists` | `routes::playlists::create_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:216` | `KwhaleApi.createPlaylist` (:253) |
| `GET` | `/v1/playlists/{playlistId}` | `routes::playlists::get_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:254` | `KwhaleApi.playlist` (:203) |
| `PATCH` | `/v1/playlists/{playlistId}` | `routes::playlists::update_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:268` | `KwhaleApi.updatePlaylist` (:263) |
| `DELETE` | `/v1/playlists/{playlistId}` | `routes::playlists::delete_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:308` | `KwhaleApi.deletePlaylist` (:268) |
| `GET` | `/v1/playlists/{playlistId}/tracks` | `routes::playlists::get_playlist_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:328` | `KwhaleApi.playlistTracks` (:270) |
| `POST` | `/v1/playlists/{playlistId}/tracks` | `routes::playlists::add_playlist_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:364` | `KwhaleApi.addPlaylistTracks` (:276) |
| `DELETE` | `/v1/playlists/{playlistId}/tracks/{trackId}` | `routes::playlists::remove_playlist_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:455` | `KwhaleApi.removePlaylistTrack` (:293) |
| `PUT` | `/v1/playlists/{playlistId}/tracks/order` | `routes::playlists::reorder_playlist_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:486` | `KwhaleApi.reorderPlaylistTracks` (:296) |
| `PUT` | `/v1/playlists/{playlistId}/tracks/like` | `routes::playlists::like_playlist_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:681` | `KwhaleApi.likePlaylistTracks` (:322) |
| `PUT` | `/v1/playlists/{playlistId}/follow` | `routes::playlists::follow_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:548` | `KwhaleApi.followPlaylist` (:331) |
| `DELETE` | `/v1/playlists/{playlistId}/follow` | `routes::playlists::unfollow_playlist` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:569` | `KwhaleApi.unfollowPlaylist` (:332) |
| `POST` | `/v1/playlists/{playlistId}/cover` | `routes::playlists::upload_playlist_cover` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:583` | `KwhaleApi.uploadPlaylistCover` (:488) |
| `DELETE` | `/v1/playlists/{playlistId}/cover` | `routes::playlists::delete_playlist_cover` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/playlists.rs:661` | `KwhaleApi.deletePlaylistCover` (:497) |
| `POST` | `/v1/uploads/tracks` | `routes::uploads::upload_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/uploads.rs:46` | `KwhaleApi.uploadTrack` (:499) |
| `GET` | `/v1/uploads/enrichments` | `routes::uploads::list_enrichments` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/uploads.rs:186` | `KwhaleApi.enrichments` (:453) |
| `POST` | `/v1/uploads/enrichments/{proposalId}/confirm` | `routes::uploads::confirm_enrichment` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/uploads.rs:225` | `KwhaleApi.confirmEnrichment` (:456) |
| `POST` | `/v1/uploads/enrichments/{proposalId}/reject` | `routes::uploads::reject_enrichment` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/uploads.rs:317` | `KwhaleApi.rejectEnrichment` (:459) |
| `GET` | `/v1/images/{imageId}` | `routes::images::get_image` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/images.rs:39` | — |
| `POST` | `/v1/share` | `routes::share::create_share` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:617` | `KwhaleApi.createShare` (:478) |
| `GET` | `/v1/share/{shareId}` | `routes::share::get_share_details` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:650` | `KwhaleApi.shareDetails` (:485) |
| `GET` | `/v1/app-release/latest` | `routes::releases::latest` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/releases.rs:16` | `KwhaleApi.appReleaseLatest` (:366) |
| `GET` | `/v1/app-release/apk` | `routes::releases::apk` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/releases.rs:35` | — |

### Admin API (`/admin/api`) (55 routes)

| Method | Path | Rust Handler | Location | Android `KwhaleApi` |
|---|---|---|---|---|
| `GET` | `/admin/api/me` | `routes::admin_stage1::me` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:36` | — |
| `GET` | `/admin/api/status` | `routes::admin::status` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:648` | — |
| `GET` | `/admin/api/sources` | `routes::admin::list_sources` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:102` | — |
| `GET` | `/admin/api/sources/vk/extension.zip` | `routes::admin::download_vk_extension` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:134` | — |
| `GET` | `/admin/api/sources/vk/extension.xpi` | `routes::admin::download_vk_extension_xpi` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:146` | — |
| `POST` | `/admin/api/sources/{name}/connect` | `routes::admin::connect_source` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:158` | — |
| `POST` | `/admin/api/sources/{name}/check` | `routes::admin::check_source` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:249` | — |
| `POST` | `/admin/api/sources/{name}/enabled` | `routes::admin::set_source_enabled` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:290` | — |
| `DELETE` | `/admin/api/sources/{name}` | `routes::admin::disconnect_source` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:307` | — |
| `GET` | `/admin/api/metadata-priority` | `routes::admin::get_metadata_priority` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:321` | — |
| `PUT` | `/admin/api/metadata-priority` | `routes::admin::set_metadata_priority` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:328` | — |
| `GET` | `/admin/api/proxy` | `routes::admin::get_proxy` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:344` | — |
| `PUT` | `/admin/api/proxy` | `routes::admin::update_proxy` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:349` | — |
| `GET` | `/admin/api/invites` | `routes::admin_stage1::list_invites` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:45` | — |
| `POST` | `/admin/api/invites` | `routes::admin_stage1::create_invite` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:95` | — |
| `DELETE` | `/admin/api/invites/{inviteId}` | `routes::admin_stage1::revoke_invite` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:129` | — |
| `GET` | `/admin/api/users` | `routes::admin_stage1::list_users` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:146` | — |
| `POST` | `/admin/api/users/{userId}/password` | `routes::admin::reset_user_password` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:566` | — |
| `POST` | `/admin/api/users/{userId}/sessions/revoke` | `routes::admin::revoke_user_sessions` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:603` | — |
| `GET` | `/admin/api/quality/overview` | `routes::admin::quality_overview` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:828` | — |
| `GET` | `/admin/api/quality/tracks` | `routes::admin::quality_tracks` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:961` | — |
| `GET` | `/admin/api/quality/scan` | `routes::admin::quality_scan_status` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1108` | — |
| `POST` | `/admin/api/quality/rescan` | `routes::admin::quality_rescan` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1112` | — |
| `POST` | `/admin/api/quality/redownload` | `routes::admin::quality_redownload` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1207` | — |
| `POST` | `/admin/api/quality/reconcile` | `routes::admin::quality_reconcile` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1243` | — |
| `POST` | `/admin/api/quality/auto-upgrade` | `routes::admin::quality_auto_upgrade` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1292` | — |
| `POST` | `/admin/api/quality/delete` | `routes::admin::quality_delete` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1336` | — |
| `POST` | `/admin/api/quality/tracks/{trackId}/replace` | `routes::admin::quality_replace_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1407` | — |
| `GET` | `/admin/api/recommendations/overview` | `routes::admin::recommendations_overview` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1470` | — |
| `POST` | `/admin/api/recommendations/refresh` | `routes::admin::recommendations_refresh` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1478` | — |
| `POST` | `/admin/api/recommendations/weekly/run` | `routes::admin::recommendations_weekly_run` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1488` | — |
| `POST` | `/admin/api/recommendations/explain-prompt` | `routes::admin::recommendations_explain_prompt` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1500` | — |
| `GET` | `/admin/api/censorship` | `routes::admin::list_censorship_reports` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1548` | — |
| `POST` | `/admin/api/censorship/{reportId}/resolve` | `routes::admin::resolve_censorship_report` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1620` | — |
| `POST` | `/admin/api/censorship/{reportId}/replace` | `routes::admin::replace_censored_track` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1656` | — |
| `GET` | `/admin/api/replacements/jobs` | `routes::admin::list_replacement_jobs` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1773` | — |
| `GET` | `/admin/api/replacements/jobs/{jobId}` | `routes::admin::get_replacement_job_detail` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:1834` | — |
| `GET` | `/admin/api/replacements/jobs/{jobId}/image/{pairId}/{kind}` | `routes::admin::get_replacement_pair_image` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2015` | — |
| `POST` | `/admin/api/replacements/jobs/{jobId}/approve` | `routes::admin::approve_replacement_job` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2064` | — |
| `POST` | `/admin/api/replacements/jobs/{jobId}/reject` | `routes::admin::reject_replacement_job` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2139` | — |
| `POST` | `/admin/api/replacements/jobs/{jobId}/retry` | `routes::admin::retry_replacement_job` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2159` | — |
| `POST` | `/admin/api/replacements/versions/{versionId}/rollback` | `routes::admin::rollback_replacement_version` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2179` | — |
| `POST` | `/admin/api/soulseek/search` | `routes::admin::diag_soulseek_search` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2210` | — |
| `POST` | `/admin/api/soulseek/heal` | `routes::admin::heal_soulseek` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2240` | — |
| `GET` | `/admin/api/replacements/metrics` | `routes::admin::get_replacement_metrics` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:2271` | — |
| `GET` | `/admin/api/app-releases` | `routes::admin_stage1::list_app_releases` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:182` | — |
| `POST` | `/admin/api/app-releases` | `routes::admin_stage1::upload_app_release` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin_stage1.rs:204` | — |
| `GET` | `/admin/api/embeds/config` | `routes::embed::get_embed_config` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:896` | — |
| `GET` | `/admin/api/embeds/search` | `routes::embed::search_embed_entities` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:904` | — |
| `GET` | `/admin/api/embeds` | `routes::embed::list_embeds` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:928` | — |
| `POST` | `/admin/api/embeds` | `routes::embed::create_embed` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:939` | — |
| `GET` | `/admin/api/embeds/{widgetId}` | `routes::embed::get_embed` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:964` | — |
| `PATCH` | `/admin/api/embeds/{widgetId}` | `routes::embed::update_embed` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:976` | — |
| `DELETE` | `/admin/api/embeds/{widgetId}` | `routes::embed::delete_embed` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:1027` | — |
| `POST` | `/admin/api/embeds/{widgetId}/warm` | `routes::embed::warm_embed` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:1001` | — |

### Public Share Pages (`/share`) (11 routes)

| Method | Path | Rust Handler | Location | Android `KwhaleApi` |
|---|---|---|---|---|
| `GET` | `/share/` | `routes::share::share_landing` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:721` | — |
| `GET` | `/share/health` | `routes::share::share_health` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:739` | — |
| `GET` | `/share/static/{*asset_path}` | `routes::share::share_static_asset` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:669` | — |
| `GET` | `/share/s/{share_id}` | `routes::share::share_page` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:752` | — |
| `GET` | `/share/card/{card_file}` | `routes::share::share_card_image` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:883` | — |
| `GET` | `/share/cover/{share_id}` | `routes::share::share_cover_image` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:988` | — |
| `GET` | `/share/go/{share_id}/{platform}` | `routes::share::share_redirect` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:1076` | — |
| `GET` | `/share/healthz` | `routes::health::healthz` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/health.rs:12` | — |
| `GET` | `/share/admin` | `routes::admin::admin_page` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:39` | — |
| `POST` | `/share/ext/sources/{name}/connect` | `routes::admin::connect_source` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/admin.rs:158` | — |
| `GET` | `/share/share/` | `routes::share::share_landing` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/share.rs:721` | — |

### Public Embed Widgets (`/share/embed`) (3 routes)

| Method | Path | Rust Handler | Location | Android `KwhaleApi` |
|---|---|---|---|---|
| `GET` | `/share/embed/{widget_id}` | `routes::embed::render_embed_widget` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:572` | — |
| `GET` | `/share/embed/{widget_id}/open` | `routes::embed::open_widget_in_kwhale` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:728` | — |
| `GET` | `/share/embed/{widget_id}/stream/{track_id}` | `routes::embed::refresh_widget_track_stream` | `kwhale-v3/server-rs/crates/kwhale-api/src/routes/embed.rs:787` | — |
<!-- auto:end:api_routes -->
