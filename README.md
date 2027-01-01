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
- **Top bar:** time, weather, scrolling news, and a pet that grows up, raises a family and does something different each day.

It has landscape and portrait layouts, and changes on the PC show on the iPad right away. One small world runs behind all of it, with the real weather, season and time of day.

| Notifications | Equalizer |
|---|---|
| ![Notification list](docs/notifications.png) | ![Equalizer card](docs/equalizer.png) |
| **Big view** | |
| ![The big view at sunset](docs/big.png) | The sky follows your real sunrise and sunset, and the moon its real phase. Tap the clock for the big view, and tap above the hills to go back. |
| **Lyrics and focus timer** | **PC card and game layout** |
| ![Lyrics in the big view](docs/lyrics.png) | ![The game layout beside the PC card](docs/game.png) |
| **The music stage: tap the cover** | |
| ![The music stage with a large cover, lyrics and one row of shortcuts](docs/stage.png) | |
| **Pets** | **Portrait** |
| ![Pet picker](docs/pets.png) | ![Portrait layout](docs/portrait.png) |

## Install

You need a Windows 10 or 11 PC and an iPad on the same network.

1. Download `iPad-Deck-Setup` from the [latest release](https://github.com/tsh9l/ipad-deck/releases/latest) and run it. It installs for you only and doesn't need administrator rights.
2. Windows may say **Windows protected your PC**, because the installer isn't signed with a paid certificate. To go on, choose **More info**, then **Run anyway**. The release lists a SHA-256 checksum if you want to check your download first.
3. The app opens and shows an address. If Windows asks about network access, allow private networks.
4. Open that address in Safari on the iPad and tap **Connect**. The PC asks whether to allow it: check the code matches, then choose **Yes**. You do this once for each device.
5. To hide Safari's bars, tap Share, then Add to Home Screen.

For YouTube Music and video, which need Google Chrome, open **Add iPad Deck to Chrome** in the Start menu.

When you close the window, it asks whether to hide in the tray or close fully. In the tray, the iPad keeps working. Click the icon near the clock to open the window again.

To update, run a newer installer. It keeps your settings. If the release notes mention the Chrome add-on, click its reload arrow in `chrome://extensions` afterwards.

The equalizer also needs [Equalizer APO](https://sourceforge.net/projects/equalizerapo/) with [Peace](https://sourceforge.net/projects/peace-equalizer-apo-extension/).

<details>
<summary>Run it from the source instead</summary>

1. Install [Python 3.11 or newer](https://www.python.org/downloads/).
2. Download this repository and unzip it somewhere permanent, such as Documents.
3. Run `Start Deck.bat`. The first start needs internet and takes a minute or two.
4. Optional: run `Add to Chrome.bat`.

Settings are in `deck.json` in that folder, and `Stop Deck.bat` ends the deck. Don't run this and the installed version together: use one at a time.

</details>

### Keep the iPad awake

Set the iPad's Auto-Lock to 2 minutes, then tap the deck once after it loads. That tap starts a silent clip that keeps an iPad on iOS 5 to 9 awake while the PC is on. When the PC goes off the clip stops, so the iPad can lock. On a newer iPad, change Auto-Lock instead.

## Make it yours

![The app on the PC](docs/app.png)

Open **iPad Deck** on the PC. Changes save by themselves and show on the iPad right away.

| Page | What you can change |
|---|---|
| Shortcuts | Up to 12 apps, websites, files, folders and key combinations, with their names, pictures and order |
| Look | Theme, layout, accent colour, background, night dimming, opening the big view when idle, 12 or 24 hour clock, and whether the pet, Music and Equalizer cards show |
| Weather and news | Your place, °C or °F, news topics and country |
| Notifications | Whether they show, whether the message text shows, and apps or windows to leave out |
| Games | Whether the deck changes when a game opens, and which other programs count as games |
| Devices | Which devices can control the PC |
| App | Starting with Windows, and what closing the window does |

![The eight themes](docs/themes.png)

### The pets

![A different scene each day](docs/days.png)

There are five: Mikan, Drizzle, Scoop, Dusk and Ink. Tap the paw on the iPad to choose who is out.

- **They grow** from little to grown to grand. Taps, music and time together all count.
- **They raise a family**, up to three young each. Drizzle's eggs hatch, Scoop's babies climb out of ice cream cones, Mikan and Dusk have a nest, and Ink's kittens turn up in a box.
- **They go on:** once a grand pet has three young, one of them can take over as the next generation.
- **Each day is different:** every weekday has its own scenery, way of walking and activity, and a few dates such as New Year's Eve are special.

An app's notification number clears when you open that app. The deck also counts the unread number that programs such as Discord put on their taskbar icon, and shows **New activity** when a program only flashes. **Clear all** clears the list on the iPad only.

Settings are kept in `deck.json`, in `%LOCALAPPDATA%\iPad Deck`. A shortcut there can also run a command, written as a list: `{"label": "Notes", "run": ["notepad.exe", "C:\\notes.txt"]}`.

## How it works

| File | What it does |
|---|---|
| `deck.py` | The server on the PC: volume, windows, key presses, music, notifications, news and weather |
| `page.html` | Everything the iPad shows |
| `settings.html` | The app window on the PC |
| `extras.py` | PC readings, the beat, lyrics and games |
| `connect.html` | What a new device sees first |
| `deck.json` | The settings a new install starts with |
| `video-extension/` | A Chrome add-on that links YouTube and YouTube Music pages to the deck |
| `packaging/` | The installer, and the test it has to pass before a release |
| `art/` | The code that draws the pets, landscape and icon, which needs `cairocffi`, `Pillow` and `imagequant` |

GitHub builds the installer, tests it on a clean Windows PC and publishes it when you run the **Installer** workflow with the version number set in `deck.py`, or push a tag such as `v1.1.0`.

After changing `deck.py`, run `Start Deck.bat` again. After changing the add-on, click its reload arrow in `chrome://extensions`.

Safari on iOS 9 is the limit for `page.html`: plain ES5 JavaScript only, with no `fetch`, CSS grid, flexbox `gap` or `var()`.

## Security

A new device can't do anything until someone at the PC allows it. An allowed device can control the PC, so only say yes to your own. Remove a device on the **Devices** page and it has to ask again.

- Lyrics come from [LRCLIB](https://lrclib.net), a free library. While a song plays, the PC sends it that song's title and artist. Turn this off under **Look**.
- The beat comes from how loud the PC is, never from the sound itself, and stays on the PC.
- When a game opens, the banner grows into a playground: your stats are islands the pet jumps between, and it reacts to your match.
- While a game is open, the switch in the corner of the deck goes between the game layout and your normal deck.
- In League of Legends, your score comes from the address the game offers on the PC for this. Nothing is sent to it.
- Use the deck only on a network you trust. It uses plain HTTP, so notification text and everything else crosses the network unencrypted, and someone who can listen in could copy a device's access.
- Don't forward port 8765 to the internet.
- The settings window works only on the PC itself.

`deck-devices.json`, `deck-token.txt` and `deck.log` are listed in `.gitignore`, so git leaves them out.

## Troubleshooting

The log is `deck.log`, in `%LOCALAPPDATA%\iPad Deck`.

| Problem | Try |
|---|---|
| "Another copy of the deck is still running" | Stop the other one first. If it came from the source, run its `Stop Deck.bat` |
| The iPad can't open the address | Check both are on the same network, and that Windows Firewall allows iPad Deck on private networks |
| The iPad shows only a white page | Your PC may have a new address, or was off when the shortcut opened. Check the address in the app. If it's the same, close the shortcut on the iPad and open it again. If it changed, open the new one in Safari and add it to the home screen again. Reserving the address for your PC in your router stops it changing |
| The deck looks stuck | Tap the refresh button beside the bell |
| The iPad says the PC said no | Wait a minute, tap **Connect** again and choose **Yes** on the PC |
| The app window opens in your browser | Install the [WebView2 runtime](https://developer.microsoft.com/microsoft-edge/webview2/) from Microsoft |
| The Music card says YouTube Music isn't open | Check the add-on is on in `chrome://extensions`, then reload the YouTube Music tab |
| The equalizer switches but the sound doesn't change | In Equalizer APO's Device Selector, tick the device you listen on, then restart the PC |
| No notification numbers | Check the app's notifications are on in Windows Settings > System > Notifications |
| Something else | Look in `deck.log`. It never holds the text of your notifications |

## Credits

Weather comes from [Open-Meteo](https://open-meteo.com/) and headlines from Google News. This project isn't connected with Apple, Google, YouTube, Equalizer APO or Peace.

## License

[MIT](LICENSE)
