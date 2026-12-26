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

## Install

You need a Windows 10 or 11 PC and an iPad on the same network.

1. Download `iPad-Deck-Setup` from the [latest release](https://github.com/tsh9l/ipad-deck/releases/latest) and run it. It installs for you only and doesn't need administrator rights.
2. Windows may say **Windows protected your PC**, because the installer isn't signed with a paid certificate. To go on, choose **More info**, then **Run anyway**. The release lists a SHA-256 checksum if you want to check your download first.
3. The deck starts and shows an address. If Windows asks about network access, allow private networks.
4. Open that address in Safari on the iPad. To hide Safari's bars, tap Share, then Add to Home Screen.

The deck runs hidden in the background. The Start menu has an **iPad Deck** folder:

| Shortcut | What it does |
|---|---|
| iPad Deck | Starts the deck, or restarts it |
| Show iPad address | Shows the address again |
| iPad Deck settings | Opens your settings file |
| Add iPad Deck to Chrome | Adds YouTube Music and video, which need Google Chrome |
| Stop iPad Deck | Stops the deck |

To update, run a newer installer. It keeps your settings. If the release notes mention the Chrome add-on, click its reload arrow in `chrome://extensions` afterwards.

The equalizer also needs [Equalizer APO](https://sourceforge.net/projects/equalizerapo/) with [Peace](https://sourceforge.net/projects/peace-equalizer-apo-extension/).

<details>
<summary>Run it from the source instead</summary>

1. Install [Python 3.11 or newer](https://www.python.org/downloads/).
2. Download this repository and unzip it somewhere permanent, such as Documents.
3. Run `Start Deck.bat`. The first start needs internet and takes a minute or two.
4. Open `deck.log` in the same folder to find the address for your iPad.
5. Optional: run `Add to Chrome.bat`, and `Start with Windows.bat`.

Settings are in `deck.json` in that folder, and `Stop Deck.bat` ends the deck. Don't run this and the installed version together: use one at a time.

</details>

### Keep the iPad awake

Set the iPad's Auto-Lock to 2 minutes, then tap the deck once after it loads. That tap starts a silent clip that keeps an iPad on iOS 5 to 9 awake while the PC is on. When the PC goes off the clip stops, so the iPad can lock. On a newer iPad, change Auto-Lock instead.

## Make it yours

Open **iPad Deck settings** from the Start menu, change the file and save it. The iPad picks up changes by itself.

The file is `deck.json`, in `%LOCALAPPDATA%\iPad Deck`.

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

The deck shows the notifications Windows keeps for its notification centre. An app's number clears when you open that app. It also counts the unread number that programs such as Discord put on their taskbar icon, and shows **New activity** when a program only flashes. **Clear all** clears the list on the iPad only.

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
| `packaging/` | The installer, and the test it has to pass before a release |
| `art/` | The code that draws the pets, landscape and icon, which needs `cairocffi` and `Pillow` |

GitHub builds the installer, tests it on a clean Windows PC and publishes it when you run the **Installer** workflow with a version number, or push a tag such as `v1.0.0`.

After changing `deck.py`, run `Start Deck.bat` again. After changing the add-on, click its reload arrow in `chrome://extensions`.

Safari on iOS 9 is the limit for `page.html`: plain ES5 JavaScript only, with no `fetch`, CSS grid, flexbox `gap` or `var()`.

## Security

Anyone on your network who has the full address can control your PC. The address contains a random token kept in `deck-token.txt`.

- Use the deck only on a network you trust. It uses plain HTTP, so notification text and everything else crosses the network unencrypted.
- Don't share the address, and don't forward port 8765 to the internet.
- To get a new address, stop the deck, delete `deck-token.txt` from `%LOCALAPPDATA%\iPad Deck` and start it again.

`deck-token.txt` and `deck.log` are listed in `.gitignore`, so git leaves them out.

## Troubleshooting

The log is `deck.log`, in `%LOCALAPPDATA%\iPad Deck`.

| Problem | Try |
|---|---|
| "Another copy of the deck is still running" | Stop the other one first. If it came from the source, run its `Stop Deck.bat` |
| The iPad can't open the address | Check both are on the same network, and that Windows Firewall allows Python on private networks |
| The Music card says YouTube Music isn't open | Check the add-on is on in `chrome://extensions`, then reload the YouTube Music tab |
| The equalizer switches but the sound doesn't change | In Equalizer APO's Device Selector, tick the device you listen on, then restart the PC |
| No notification numbers | Check the app's notifications are on in Windows Settings > System > Notifications |
| Something else | Look in `deck.log`. It never holds the text of your notifications |

## Credits

Weather comes from [Open-Meteo](https://open-meteo.com/) and headlines from Google News. This project isn't connected with Apple, Google, YouTube, Equalizer APO or Peace.

## License

[MIT](LICENSE)
