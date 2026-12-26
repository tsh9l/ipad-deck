// Pages can't talk to the deck directly, so messages go through here to this PC only.
chrome.runtime.onMessage.addListener((message, sender, answer) => {
  const path = message.session ? "music" : "video";
  fetch("http://127.0.0.1:8765/local/" + path, {method: "POST", body: JSON.stringify(message)})
    .then(r => r.json()).then(answer, () => answer({off: true}));
  return true;
});

// Start working in YouTube tabs that are already open, so they don't need a refresh.
chrome.runtime.onInstalled.addListener(async () => {
  for (const script of chrome.runtime.getManifest().content_scripts)
    for (const tab of await chrome.tabs.query({url: script.matches}))
      chrome.scripting.executeScript({target: {tabId: tab.id}, files: script.js, world: script.world || "ISOLATED"})
        .catch(() => {});
});
