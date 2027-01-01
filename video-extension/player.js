// Runs inside the YouTube Music page itself, to start the song picked on the iPad.
if (window.ipadDeckPlay) document.removeEventListener("ipad-deck-play", window.ipadDeckPlay);
// Added before the page's own check, so our reload doesn't stop at "Leave site?".
window.addEventListener("beforeunload", b => { if (window.ipadDeckLeaving) b.stopImmediatePropagation(); });
window.ipadDeckPlay = e => {
  let {video, list} = JSON.parse(e.detail);
  if (!list) list = "RDAMVM" + video; // YouTube Music's own radio, so similar songs follow
  const app = document.querySelector("ytmusic-app");
  const now = () => document.querySelector("#movie_player")?.getVideoData?.().video_id;
  // Ask the page to change song by itself. This keeps the music page open.
  app?.dispatchEvent(new CustomEvent("yt-navigate", {bubbles: true, composed: true,
    detail: {endpoint: {watchEndpoint: {videoId: video, playlistId: list}}}}));
  clearTimeout(window.ipadDeckCheck);
  window.ipadDeckCheck = setTimeout(() => {
    if (now() === video) return;
    // That didn't work, so load the song's page instead.
    window.ipadDeckLeaving = true;
    location.href = "/watch?" + new URLSearchParams({v: video, list});
  }, 5000);
};
document.addEventListener("ipad-deck-play", window.ipadDeckPlay);

// YouTube Music's own volume slider. Moving that slider keeps the page and the deck in step.
if (window.ipadDeckSound) document.removeEventListener("ipad-deck-sound", window.ipadDeckSound);
window.ipadDeckSound = e => {
  const {v, m} = JSON.parse(e.detail), slider = document.querySelector("#volume-slider");
  const player = document.querySelector("#movie_player");
  if (m !== undefined && player?.isMuted?.() !== m)
    document.querySelector("ytmusic-player-bar yt-icon-button.volume, ytmusic-player-bar .volume")?.click();
  if (v !== undefined && slider) {
    slider.value = Math.round(v * 100);
    slider.dispatchEvent(new CustomEvent("change", {bubbles: true, composed: true}));
  }
};
document.addEventListener("ipad-deck-sound", window.ipadDeckSound);
clearInterval(window.ipadDeckWatch);
window.ipadDeckWatch = (() => {
  let level = 0, told = "", at = 0;
  return setInterval(() => {
    const slider = document.querySelector("#volume-slider"), player = document.querySelector("#movie_player");
    if (!slider || !player?.isMuted) return;
    const m = player.isMuted();
    if (!m) level = slider.value / 100;
    const now = JSON.stringify({v: level, m});
    if (now === told && Date.now() - at < 4000) return;
    told = now; at = Date.now();
    document.dispatchEvent(new CustomEvent("ipad-deck-level", {detail: now}));
  }, 400);
})();

// The large cover of the song that plays. Windows only passes on a small one.
clearInterval(window.ipadDeckCover);
window.ipadDeckCover = (() => {
  let told = "", at = 0;
  return setInterval(() => {
    const song = navigator.mediaSession?.metadata, pictures = [...(song?.artwork || [])];
    if (!song || !pictures.length) return;
    const wide = p => parseInt(p.sizes) || 0;
    const now = JSON.stringify({title: song.title, url: pictures.reduce((a, b) => wide(b) > wide(a) ? b : a).src});
    if (now === told && Date.now() - at < 10000) return;
    told = now; at = Date.now();
    document.dispatchEvent(new CustomEvent("ipad-deck-cover", {detail: now}));
  }, 500);
})();
