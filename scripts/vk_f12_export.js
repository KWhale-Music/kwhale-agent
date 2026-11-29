// KWhale VK Music F12 Exporter (vk.ru / vk.com — VKUI React + legacy DOM)
// Вставьте в консоль DevTools (F12 -> Console) в Chrome или Firefox на странице
// музыки/плейлиста ВК и нажмите Enter. Остановить досрочно: window.__vkStopScroll = true
(async () => {
  window.__vkStopScroll = false;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const ta = document.createElement('textarea');
  const decodeText = (s) => {
    if (!s) return '';
    ta.innerHTML = String(s).replace(/<[^>]*>/g, ' ');
    return ta.value.replace(/\s+/g, ' ').trim();
  };
  const parseDur = (raw) => {
    if (typeof raw === 'number' && Number.isFinite(raw)) return Math.max(0, Math.round(raw));
    const parts = String(raw || '').trim().split(':').map(Number);
    if (!parts.length || parts.some((n) => !Number.isFinite(n))) return 0;
    return parts.reduce((acc, n) => acc * 60 + n, 0);
  };

  const rowSelector = [
    '[data-testentitytag="audio"][data-audio-id]',
    '[data-audio-id]',
    '[data-audio]',
    '.audio_row',
    '[data-testid="AudioRow"]',
    '[class*="AudioRow__root"]',
  ].join(', ');

  const findScrollable = () => {
    const firstRow = document.querySelector(rowSelector);
    for (let p = firstRow?.parentElement; p && p !== document.body; p = p.parentElement) {
      const ov = getComputedStyle(p).overflowY;
      if ((ov === 'auto' || ov === 'scroll') && p.scrollHeight > p.clientHeight + 40) {
        return p;
      }
    }
    return document.scrollingElement || document.documentElement;
  };

  const readFiberTrack = (el) => {
    const rKey = Object.keys(el).find((k) => k.startsWith('__reactFiber'));
    if (!rKey) return null;
    let f = el[rKey];
    for (let i = 0; i < 16 && f; i += 1, f = f.return) {
      const tr = f.memoizedProps?.track || f.memoizedProps?.audio;
      if (tr && typeof tr === 'object' && (tr.title || tr.fullTitle)) {
        const titleBase = decodeText(tr.title || tr.fullTitle);
        const sub = decodeText(tr.subtitle);
        const title = sub && !titleBase.toLowerCase().includes(sub.toLowerCase())
          ? `${titleBase} (${sub})`
          : titleBase;
        const collectArtists = (arr) => (Array.isArray(arr) ? arr.map((a) => decodeText(a?.name || a)).filter(Boolean) : []);
        const artists = [
          ...collectArtists(tr.mainArtists || tr.main_artists),
          ...collectArtists(tr.featuredArtists || tr.featured_artists),
          ...collectArtists(tr.artists),
        ];
        const artistStr = artists.length
          ? [...new Set(artists)].join(', ')
          : decodeText(tr.performer || tr.artist || tr.artistName || '');
        const oid = tr.ownerId ?? tr.owner_id;
        const tid = tr.id ?? tr.audioId ?? tr.audio_id;
        const extId = oid != null && tid != null ? `${oid}_${tid}` : '';
        return {
          externalId: extId,
          title,
          artist: artistStr,
          durationSec: parseDur(tr.duration ?? tr.durationSec ?? 0),
        };
      }
    }
    return null;
  };

  const extractRow = (el) => {
    const rawAudio = el.getAttribute('data-audio');
    if (rawAudio) {
      try {
        const arr = JSON.parse(rawAudio);
        if (Array.isArray(arr) && arr.length >= 6) {
          const extId = arr[1] != null && arr[0] != null ? `${arr[1]}_${arr[0]}` : (el.getAttribute('data-full-id') || '');
          const title = decodeText(arr[3]);
          if (title) {
            return {
              externalId: extId,
              title,
              artist: decodeText(arr[4]) || 'Unknown',
              durationSec: parseDur(arr[5]),
            };
          }
        }
      } catch (_) {}
    }

    const fiber = readFiberTrack(el);
    let extId = el.getAttribute('data-audio-id') || el.getAttribute('data-full-id') || fiber?.externalId || '';
    const titleEl = el.querySelector('a[href^="/audio"], .audio_row__title_inner, [class*="AudioRow__title"]');
    let title = decodeText(titleEl?.textContent) || fiber?.title || '';

    let artist = '';
    const artistLinks = [...el.querySelectorAll('a[href^="/artist/"]')].map((a) => decodeText(a.textContent)).filter(Boolean);
    if (artistLinks.length) {
      artist = [...new Set(artistLinks)].join(', ');
    } else if (fiber?.artist) {
      artist = fiber.artist;
    } else {
      const legacyPerf = el.querySelector('.audio_row__performers, [class*="AudioRow__performer"]');
      if (legacyPerf) {
        artist = decodeText(legacyPerf.textContent);
      } else {
        let box = titleEl;
        while (box && box.parentElement && box.parentElement !== el && !box.nextElementSibling) {
          box = box.parentElement;
        }
        artist = decodeText(box?.nextElementSibling?.textContent);
      }
    }

    let durationSec = fiber?.durationSec || 0;
    if (!durationSec) {
      const durLeaf = [...el.querySelectorAll('span, div, time')].find(
        (n) => n.children.length === 0 && /^\d{1,2}:\d{2}(?::\d{2})?$/.test(n.textContent.trim()),
      );
      durationSec = parseDur(durLeaf?.textContent);
    }

    if (!title) return null;
    return {
      externalId: extId,
      title,
      artist: artist || 'Unknown',
      durationSec,
    };
  };

  const seen = new Set();
  const tracks = [];
  const collectVisible = () => {
    let added = 0;
    for (const el of document.querySelectorAll(rowSelector)) {
      const item = extractRow(el);
      if (!item) continue;
      const dedupKey = item.externalId || `${item.artist.toLowerCase()}::${item.title.toLowerCase()}::${item.durationSec}`;
      if (seen.has(dedupKey)) continue;
      seen.add(dedupKey);
      tracks.push({
        position: tracks.length,
        externalId: item.externalId,
        title: item.title,
        artist: item.artist,
        durationSec: item.durationSec,
      });
      added += 1;
    }
    return added;
  };

  const scroller = findScrollable();
  let lastLoggedHundred = 0;
  let idleBottomTicks = 0;
  scroller.scrollTo(0, 0);
  await sleep(250);

  while (!window.__vkStopScroll) {
    collectVisible();
    const hundred = Math.floor(tracks.length / 100);
    if (hundred > lastLoggedHundred) {
      lastLoggedHundred = hundred;
      console.log(`[VK Export] Собрано треков: ${tracks.length}...`);
    }

    const clientH = scroller.clientHeight || window.innerHeight || 800;
    const scrollH = scroller.scrollHeight;
    const atBottom = scroller.scrollTop + clientH >= scrollH - 40;
    if (!atBottom) {
      idleBottomTicks = 0;
      const step = Math.max(350, Math.floor(clientH * 0.72));
      scroller.scrollTo(0, Math.min(scrollH, scroller.scrollTop + step));
      await sleep(90);
    } else {
      await sleep(550);
      const newlyAdded = collectVisible();
      const grew = scroller.scrollHeight > scrollH + 20;
      if (newlyAdded > 0 || grew) {
        idleBottomTicks = 0;
      } else {
        idleBottomTicks += 1;
        if (idleBottomTicks >= 8) break;
      }
    }
  }
  collectVisible();

  const payload = {
    source: 'vk_f12',
    url: location.href,
    title: document.title,
    exportedAt: new Date().toISOString(),
    count: tracks.length,
    tracks,
  };
  const json = JSON.stringify(payload, null, 2);
  window.__vkTracks = tracks;
  window.__vkTracksJson = json;
  let copied = false;
  try {
    if (typeof copy === 'function') {
      copy(json);
      copied = true;
    }
  } catch (_) {}
  if (!copied) {
    try {
      await navigator.clipboard?.writeText(json);
      copied = true;
    } catch (_) {}
  }
  const blob = new Blob([json], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'vk_tracks.json';
  (document.body || document.documentElement).appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  console.log(
    `[VK Export] Готово: ${tracks.length} треков.` +
      (copied ? ' JSON скопирован в буфер.' : ' Для копирования в буфер выполните: copy(window.__vkTracksJson)'),
  );
  return tracks.length;
})();
