# iPad Deck

Turn an old iPad into a control panel for your Windows PC. It was made for an iPad 2 on iOS 9, runs in Safari, and needs no jailbreak or App Store app.

![iPad Deck in landscape](docs/landscape.png)

## What it does

- **Open windows:** a scrollable row of everything open on the PC. Tap one to switch to it.
- **Shortcuts:** apps, folders and key combinations of your choice.
- **Mixer:** volume and mute for each app, plus YouTube Music's own volume.
- **YouTube Music:** pick songs and playlists, or search, from the iPad.
- **Equalizer:** switch between configurations saved in Peace, the interface for Equalizer APO.
- **Notifications:** unread numbers on app icons, a bell with the total, and a list. Tap one to open its app on the PC.
- **Player:** the current song and its position, with video in a card or full screen.
- **Top bar:** time, weather, scrolling news, and a pet that does tricks when you tap it.

It has landscape and portrait layouts, and changes on the PC show on the iPad right away.

| Notifications | Equalizer |
|---|---|
| ![Notification list](docs/notifications.png) | ![Equalizer card](docs/equalizer.png) |
| **Pets** | **Portrait** |
| ![Pet picker](docs/pets.png) | ![Portrait layout](docs/portrait.png) |

## What you need

- A Windows 10 or 11 PC with [Python 3.11 or newer](https://www.python.org/downloads/)
- An iPad on the same network
- Google Chrome, only for YouTube Music and video
- [Equalizer APO](https://sourceforge.net/projects/equalizerapo/) with [Peace](https://sourceforge.net/projects/peace-equalizer-apo-extension/), only for the equalizer

## Set up

1. Download this repository and unzip it somewhere permanent, such as Documents.
2. Run `Start Deck.bat`. The first start needs internet and takes a minute or two. If Windows asks, allow access on private networks.
3. Open `deck.log` in the same folder. It holds the address for your iPad, like `http://192.168.x.x:8765/xxxxxxxxxx/`.
4. Open that address in Safari on the iPad. To hide Safari's bars, tap Share, then Add to Home Screen.
5. For YouTube Music and video, run `Add to Chrome.bat` and follow the steps it shows.
6. Optional: run `Start with Windows.bat` to start the deck whenever you sign in. Run it again to turn that off.

The deck runs hidden in the background. `Stop Deck.bat` ends it.

### Keep the iPad awake

Set the iPad's Auto-Lock to 2 minutes, then tap the deck once after it loads. That tap starts a silent clip that keeps an iPad on iOS 5 to 9 awake while the PC is on. When the PC goes off the clip stops, so the iPad can lock. On a newer iPad, change Auto-Lock instead.

## Make it yours

Edit `deck.json`. The iPad picks up changes by itself.

### Shortcuts

Each button has a `label`, a picture and something to do:

```json
{"label": "Screenshot", "icon": "camera", "keys": "win+shift+s"}
{"label": "Downloads", "icon": "download", "open": "%USERPROFILE%\\Downloads"}
{"label": "Steam", "app": "Steam"}
```

| Key | Meaning |
|---|---|
| `icon` | One of `mic`, `headphones`, `camera`, `desktop`, `folder`, `chart`, `download`, `equalizer`, `lock`, `play`, `gamepad`, `speaker`, or an emoji |
| `keys` | Presses a key combination |
| `open` | Opens a file, folder, program or web address |
| `app` | Opens the Start menu or desktop shortcut with exactly this name, and uses its icon |
| `run` | Runs a command, written as a list: `["notepad.exe", "C:\\notes.txt"]` |

In a file path, write each `\` as `\\`.

### Weather

Weather is off until you add a place at the top of `deck.json`:

```json
"weather": {"latitude": 0.00, "longitude": 0.00},
```

### News

`topics` can be `World`, `Nation`, `Business`, `Technology`, `Entertainment`, `Sport`, `Science`, `Health`, or any words to search for. `region` is a two-letter country code.

### Notifications

The deck shows the notifications Windows keeps for its notification centre. An app's number clears when you open that app. **Clear all** clears the list on the iPad only.

To show app names without the message text, or to leave some apps out, add this to `deck.json`:

```json
"notifications": {"preview": false, "hide": ["App name"]},
```

## How it works

| File | What it does |
|---|---|
| `deck.py` | The server on the PC: volume, windows, key presses, music, notifications, news and weather |
| `page.html` | Everything the iPad shows |
| `deck.json` | Your settings |
| `video-extension/` | A Chrome add-on that links YouTube and YouTube Music pages to the deck |
| `art/` | The code that draws the pets and landscape, which needs `cairocffi` and `Pillow` |

After changing `deck.py`, run `Start Deck.bat` again. After changing the add-on, click its reload arrow in `chrome://extensions`.

Safari on iOS 9 is the limit for `page.html`: plain ES5 JavaScript only, with no `fetch`, CSS grid, flexbox `gap` or `var()`.

## Security

Anyone on your network who has the full address can control your PC. The address contains a random token kept in `deck-token.txt`.

- Use the deck only on a network you trust. It uses plain HTTP, so notification text and everything else crosses the network unencrypted.
- Don't share the address, and don't forward port 8765 to the internet.
- To get a new address, run `Stop Deck.bat`, delete `deck-token.txt` and start the deck again.

`deck-token.txt` and `deck.log` are listed in `.gitignore`, so git leaves them out.

## Troubleshooting

| Problem | Try |
|---|---|
| The iPad can't open the address | Check both are on the same network, and that Windows Firewall allows Python on private networks |
| The Music card says YouTube Music isn't open | Check the add-on is on in `chrome://extensions`, then reload the YouTube Music tab |
| The equalizer switches but the sound doesn't change | In Equalizer APO's Device Selector, tick the device you listen on, then restart the PC |
| No notification numbers | Check the app's notifications are on in Windows Settings > System > Notifications |
| Something else | Look in `deck.log`. It never holds the text of your notifications |

## Credits

Weather comes from [Open-Meteo](https://open-meteo.com/) and headlines from Google News. This project isn't connected with Apple, Google, YouTube, Equalizer APO or Peace.

## License

[MIT](LICENSE)
