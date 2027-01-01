// Reads YouTube Music pages with your own sign-in and hands the lists to the deck.
{
const text = t => ((t && t.runs) || []).map(r => r.text).join("");
const picture = t => {
  const all = t?.musicThumbnailRenderer?.thumbnail?.thumbnails || [];
  return all.length ? (all.find(p => p.width >= 100) || all[all.length - 1]).url : "";
};

// YouTube Music puts its lists into the page as text; this reads them back.
async function read(path) {
  const page = await (await fetch(path)).text(), found = {};
  const find = /initialData\.push\(\{path: '([^']*)', params: JSON\.parse\('(?:[^'\\]|\\.)*'\), data: '((?:[^'\\]|\\.)*)'\}\)/g;
  for (const [, name, data] of page.matchAll(find)) {
    const plain = data.replace(/\\(?:x([0-9a-fA-F]{2})|u([0-9a-fA-F]{4})|(.))/g, (_, x, u, c) =>
      c ? ({n: "\n", r: "\r", t: "\t"}[c] || c) : String.fromCharCode(parseInt(x || u, 16)));
    found[name.replace(/\\/g, "")] = JSON.parse(plain);
  }
  return found;
}

function item(x) {
  let n = x.musicTwoRowItemRenderer, go, out;
  if (n) {
    out = {title: text(n.title), sub: text(n.subtitle), pic: picture(n.thumbnailRenderer)};
    go = n.navigationEndpoint || {};
  } else if ((n = x.musicResponsiveListItemRenderer)) {
    const columns = (n.flexColumns || []).map(c => text(c.musicResponsiveListItemFlexColumnRenderer.text));
    out = {title: columns[0], sub: columns.slice(1).filter(Boolean).join(" \u2022 "), pic: picture(n.thumbnail)};
    go = n.navigationEndpoint || {};
    const play = n.overlay?.musicItemThumbnailOverlayRenderer?.content?.musicPlayButtonRenderer?.playNavigationEndpoint;
    if (!go.browseEndpoint && play) go = play;
  } else return null;
  const id = go.browseEndpoint?.browseId || "";
  if (go.watchEndpoint) Object.assign(out, {video: go.watchEndpoint.videoId, list: go.watchEndpoint.playlistId});
  else if (go.watchPlaylistEndpoint) Object.assign(out, {kind: "list", key: go.watchPlaylistEndpoint.playlistId});
  else if (id.startsWith("VL")) Object.assign(out, {kind: "list", key: id.slice(2)});
  else if (id.startsWith("MPRE")) Object.assign(out, {kind: "album", key: id});
  else if (id.startsWith("UC")) Object.assign(out, {kind: "artist", key: id});
  else return null;
  return out.title ? out : null;
}

function shelves(data) {
  const out = [], loose = [];
  const heading = (h, depth = 0) => {
    if (!h || typeof h !== "object" || depth > 3) return "";
    if (h.title?.runs) return text(h.title);
    for (const k in h) { const t = heading(h[k], depth + 1); if (t) return t; }
    return "";
  };
  (function walk(x) {
    if (!x || typeof x !== "object") return;
    for (const k in x) {
      const v = x[k];
      if (/^(music(Carousel|Playlist|Card)?ShelfRenderer|gridRenderer|itemSectionRenderer)$/.test(k)) {
        const items = (v.contents || v.items || []).map(item).filter(Boolean).slice(0, 100);
        if (k === "itemSectionRenderer" && items.length < 2) { loose.push(...items); if (!items.length) walk(v); }
        else if (items.length) out.push({title: k === "musicCarouselShelfRenderer" || k === "gridRenderer"
          ? heading(v.header) : text(v.title), wide: k === "musicCarouselShelfRenderer", items});
      } else walk(v);
    }
  })(data);
  if (loose.length) out.push({title: "", items: loose});
  return out;
}

function playlists(guide) {
  const items = [];
  (function walk(x) {
    if (!x || typeof x !== "object") return;
    for (const k in x) {
      if (k !== "guideEntryRenderer") { walk(x[k]); continue; }
      const id = x[k].navigationEndpoint?.browseEndpoint?.browseId || "";
      if (id.startsWith("VL")) items.push({title: text(x[k].formattedTitle), sub: text(x[k].formattedSubtitle),
        kind: "list", key: id.slice(2)});
    }
  })(guide);
  return items;
}

async function page(kind, key) {
  const id = encodeURIComponent(key);
  const path = {home: "/", lists: "/", search: "/search?q=" + id, list: "/playlist?list=" + id,
    album: "/browse/" + id, artist: "/channel/" + id}[kind];
  const found = await read(path);
  if (kind === "lists") return [{title: "", items: playlists(found["/guide"])}];
  return shelves(found["/browse"] || found["/search"]);
}

const session = crypto.randomUUID();
const send = message => new Promise(done => {
  // When the add-on is reloaded, this old copy never hears back. Notice, and make way.
  const watch = setInterval(() => { if (!chrome.runtime?.id) finish({off: true}); }, 1000);
  const finish = r => { clearInterval(watch); done(r); };
  try {
    chrome.runtime.sendMessage({session, ...message}, r => finish(chrome.runtime.lastError ? {off: true} : r || {}));
  } catch (e) { finish({off: true}); }
});

// Only one YouTube Music tab answers the deck. If it closes, the next one takes over.
navigator.locks.request("ipad-deck", async () => {
  let answer;
  document.addEventListener("ipad-deck-level", e => { if (chrome.runtime?.id) send({volume: JSON.parse(e.detail)}); });
  document.addEventListener("ipad-deck-cover", e => { if (chrome.runtime?.id) send({cover: JSON.parse(e.detail)}); });
  while (chrome.runtime?.id) {
    const job = await send({answer});
    answer = undefined;
    if (!chrome.runtime?.id) break;
    if (job.off) await new Promise(r => setTimeout(r, 3000));
    if (job.do === "page") {
      try { answer = {id: job.id, shelves: await page(job.kind, job.key)}; }
      catch (e) { answer = {id: job.id, error: "Couldn't read YouTube Music: " + e.message}; }
    }
    if (job.do === "volume")
      document.dispatchEvent(new CustomEvent("ipad-deck-sound", {detail: JSON.stringify({v: job.v, m: job.m})}));
    if (job.do === "play") {
      await send({answer: {id: job.id}, last: true});
      document.dispatchEvent(new CustomEvent("ipad-deck-play",
        {detail: JSON.stringify({video: job.video, list: job.list})}));
    }
  }
});
}
