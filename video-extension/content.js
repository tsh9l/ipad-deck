// Copies the playing video at small size, and only while the iPad is showing it.
{
const canvas = document.createElement("canvas"), ctx = canvas.getContext("2d", {alpha: false});
let want = false, busy = false, last = 0, width = 320, shown = -1;
const timer = setInterval(() => {
  const now = Date.now();
  if (busy || (!want && now - last < 1000)) return;
  const video = [...document.querySelectorAll("video")]
    .find(v => !v.paused && v.readyState >= 2 && v.videoWidth > 0);
  if (!video) return;
  const message = {ready: true};
  if (want) {
    if (video.currentTime === shown) return; // same picture as last time
    shown = video.currentTime;
    const scale = Math.min(1, width / video.videoWidth, width * 9 / 16 / video.videoHeight);
    canvas.width = Math.round(video.videoWidth * scale);
    canvas.height = Math.round(video.videoHeight * scale);
    try {
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      message.image = canvas.toDataURL("image/jpeg", 0.6).split(",")[1];
    } catch (e) { return; }
  }
  busy = true; last = now;
  try {
    chrome.runtime.sendMessage(message, r => {
      busy = false;
      want = !chrome.runtime.lastError && !!(r && r.want);
      width = (r && r.width) || 320;
    });
  } catch (e) { clearInterval(timer); } // the add-on was reloaded or removed
}, 40);
}
