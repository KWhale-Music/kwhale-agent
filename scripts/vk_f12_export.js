// KWhale VK Music F12 Exporter
// Вставьте в консоль DevTools (F12 -> Console) на странице вашей музыки ВК
// (vk.com/audios... или открытый плейлист) и нажмите Enter.
(async () => {
  window.__vkStopScroll = false;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const ta = document.createElement('textarea');
  const decodeHtml = (s) => {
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
  const rowSelector = '[data-audio], .audio_row, [data-testid="AudioRow"], [class*="AudioRow__root"]';
  const findScrollable = () => {
    const modal = document.querySelector('.box_layout, .ui_scroll_outer, [role="dialog"] [style*="overflow"]');
    if (modal && modal.scrollHeight > modal.clientHeight + 40) return modal;
    return document.scrollingElement || document.documentElement;
  };

  let stableTicks = 0;
  let lastCount = -1;
  while (!window.__vkStopScroll && stableTicks < 5) {
    const count = document.querySelectorAll(rowSelector).length;
    if (count === lastCount) {
      stableTicks += 1;
    } else {
      stableTicks = 0;
      lastCount = count;
      if (count > 0 && count % 100 === 0) console.log(`[VK Export] Загружено строк: ${count}...`);
    }
    const scroller = findScrollable();
    scroller.scrollTo(0, scroller.scrollHeight);
    window.scrollTo(0, document.body.scrollHeight);
    await sleep(450);
  }

  const seen = new Set();
  const tracks = [];
  for (const el of document.querySelectorAll(rowSelector)) {
    let extId = el.getAttribute('data-full-id') || '';
    let title = '';
    let artist = '';
    let durationSec = 0;

    const rawAudio = el.getAttribute('data-audio');
    if (rawAudio) {
      try {
        const arr = JSON.parse(rawAudio);
        if (Array.isArray(arr) && arr.length >= 6) {
          const aid = arr[0];
          const oid = arr[1];
          if (!extId && aid != null && oid != null) extId = `${oid}_${aid}`;
          title = decodeHtml(arr[3]);
          artist = decodeHtml(arr[4]);
          durationSec = parseDur(arr[5]);
        }
      } catch (_) {}
    }

    if (!title) {
      title = decodeHtml(
        el.querySelector('.audio_row__title_inner, [class*="AudioRow__title"], [data-testid*="title"]')?.textContent,
      );
    }
    if (!artist) {
      artist = decodeHtml(
        el.querySelector('.audio_row__performers, [class*="AudioRow__performer"], [data-testid*="performer"]')?.textContent,
      );
    }
    if (!durationSec) {
      durationSec = parseDur(
        el.querySelector('.audio_row__duration, [class*="AudioRow__duration"]')?.textContent,
      );
    }
    if (!title) continue;
    const dedupKey = extId || `${artist.toLowerCase()}::${title.toLowerCase()}::${durationSec}`;
    if (seen.has(dedupKey)) continue;
    seen.add(dedupKey);
    tracks.push({
      position: tracks.length,
      externalId: extId,
      title,
      artist: artist || 'Unknown',
      durationSec,
    });
  }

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
