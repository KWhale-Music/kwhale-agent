---
verified_at: 2027-01-01 · server 6faaa28 · android 99b0a57 · desktop 623b076 · discord 154a2a7 · agent 7026275
owns: kwhale-v3/server-rs/crates/* (public crates + dsp)
breaks_if: добавляется или переименовывается Rust-крейт или бинарь в server-rs
layer: public
doc_type: map
---

# Auto-Generated Map: Rust Backend Crates (`kwhale-v3/server-rs`)

> Generated deterministically by `kwhale-dev rebuild-maps`. Do not edit inside `auto` markers.

<!-- auto:start:rust_crates -->
| Crate | Files | LOC | Key source files | Tests |
|---|---:|---:|---|---|
| `kwhale-api` | 27 | 15499 | `assets.rs`, `dto.rs`, `embed_service.rs`, `error.rs`, `extractors.rs`, `lib.rs`, `middleware.rs` (+20) | inline `#[cfg(test)]` |
| `kwhale-cli` | 14 | 7354 | `adopt.rs`, `compose.rs`, `config.rs`, `doctor.rs`, `dr.rs`, `extras.rs`, `init.rs` (+6) | `tests/cli_e2e.rs` |
| `kwhale-connectors` | 6 | 2635 | `dash.rs`, `external.rs`, `httpcore.rs`, `lib.rs`, `providers.rs`, `source_accounts.rs` | inline `#[cfg(test)]` |
| `kwhale-core` | 10 | 4449 | `auth.rs`, `config.rs`, `dedup.rs`, `genres.rs`, `identity.rs`, `lib.rs`, `normalize.rs` (+3) | inline `#[cfg(test)]` |
| `kwhale-db` | 4 | 674 | `lib.rs`, `pool.rs`, `schema.rs` | `tests/db_integration.rs` |
| `kwhale-media` | 16 | 9786 | `downloader.rs`, `fingerprint.rs`, `gc.rs`, `images.rs`, `lib.rs`, `library.rs`, `lossless.rs` (+8) | `tests/q9_and_gc_integration.rs` |
| `kwhale-rec` | 17 | 8748 | `analytics.rs`, `audio_embed.rs`, `candidates.rs`, `eval_rec.rs`, `features.rs`, `indexer.rs`, `lib.rs` (+10) | inline `#[cfg(test)]` |
| `kwhale-replacement` | 12 | 13531 | `connectors_v3.rs`, `engine_v3.rs`, `gigaam_ffi.rs`, `lib.rs`, `media_utils.rs`, `metadata_ref.rs`, `night.rs` (+4) | `tests/replacement_v3_integration.rs` |
| `kwhale-server` | 2 | 1109 | `main.rs`, `shadow_tee.rs` | inline `#[cfg(test)]` |
| `dsp` (sidecar) | 1 | 569 | `dsp/kwhale_dsp.py` (Essentia BPM/energy/valence) | — |
<!-- auto:end:rust_crates -->
