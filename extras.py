"""What the PC knows for the deck's extras: PC readings, the beat of the music, lyrics and games."""
import ctypes, json, math, os, re, shutil, ssl, sys, threading, time, urllib.error, urllib.parse, urllib.request


# ------------------------------------------------------------- processor, graphics and memory
class Pdh:
    """Windows' own performance counters, the ones Task Manager shows for the graphics card."""

    class Value(ctypes.Structure):
        _fields_ = [("status", ctypes.c_ulong), ("pad", ctypes.c_ulong), ("double", ctypes.c_double)]

    class Item(ctypes.Structure):
        pass

    def __init__(self, *paths):
        self.Item._fields_ = [("name", ctypes.c_wchar_p), ("value", self.Value)]
        self.lib, self.query, self.counters = ctypes.WinDLL("pdh"), ctypes.c_void_p(), {}
        if self.lib.PdhOpenQueryW(None, 0, ctypes.byref(self.query)):
            raise OSError("no performance counters")
        for path in paths:
            counter = ctypes.c_void_p()
            if not self.lib.PdhAddEnglishCounterW(self.query, path, 0, ctypes.byref(counter)):
                self.counters[path] = counter
        self.lib.PdhCollectQueryData(self.query)

    def read(self):
        self.lib.PdhCollectQueryData(self.query)
        result = {}
        for path, counter in self.counters.items():
            size, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
            self.lib.PdhGetFormattedCounterArrayW(counter, 0x200, ctypes.byref(size), ctypes.byref(count), None)
            if not size.value:
                continue
            room = ctypes.create_string_buffer(size.value)
            if self.lib.PdhGetFormattedCounterArrayW(counter, 0x200, ctypes.byref(size), ctypes.byref(count), room):
                continue
            items = ctypes.cast(room, ctypes.POINTER(self.Item))
            result[path] = [(items[i].name, items[i].value.double) for i in range(count.value) if items[i].value.status in (0, 1)]
        return result


class Heat:
    """The graphics card's temperature, from the file its driver installs. NVIDIA and AMD both have one."""

    def __init__(self):
        self.read = lambda: None
        for name in ("nvidia", "amd"):
            try:
                read = getattr(self, name)()
                if read() is not None:
                    self.read = read
                    return
            except (OSError, AttributeError, ValueError):
                pass

    @staticmethod
    def sane(value):
        return int(value) if 5 < value < 125 else None

    def nvidia(self):
        lib, card = ctypes.WinDLL("nvml.dll"), ctypes.c_void_p()
        if lib.nvmlInit_v2() or lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(card)):
            raise OSError("no NVIDIA card")

        def read():
            value = ctypes.c_uint()
            return None if lib.nvmlDeviceGetTemperature(card, 0, ctypes.byref(value)) else self.sane(value.value)
        return read

    def amd(self):
        lib = ctypes.WinDLL("atiadlxx.dll")

        class Sensor(ctypes.Structure):
            _fields_ = [("supported", ctypes.c_int), ("value", ctypes.c_int)]

        class Sensors(ctypes.Structure):
            _fields_ = [("size", ctypes.c_int), ("sensors", Sensor * 256)]
        kept = []

        @ctypes.WINFUNCTYPE(ctypes.c_void_p, ctypes.c_int)
        def room(size):  # the driver asks for memory this way
            kept.append(ctypes.create_string_buffer(size))
            return ctypes.addressof(kept[-1])
        self.room = room  # must outlive the driver's use of it
        context, count = ctypes.c_void_p(), ctypes.c_int()
        if lib.ADL2_Main_Control_Create(room, 1, ctypes.byref(context)):
            raise OSError("no AMD card")
        lib.ADL2_Adapter_NumberOfAdapters_Get(context, ctypes.byref(count))

        def look(index):
            out = Sensors()
            if lib.ADL2_New_QueryPMLogData_Get(context, index, ctypes.byref(out)):
                return None
            edge = out.sensors[8]
            return self.sane(edge.value) if edge.supported else None
        found = next((i for i in range(min(count.value, 64)) if look(i) is not None), None)
        if found is None:
            raise OSError("no temperature")
        return lambda: look(found)


class Stats(threading.Thread):
    """Readings for the PC card, taken only while an iPad has it open."""
    LOAD, MEMORY = r"\GPU Engine(*)\Utilization Percentage", r"\GPU Adapter Memory(*)\Dedicated Usage"

    def __init__(self):
        super().__init__(daemon=True)
        self.wanted, self.wake, self.now = 0, threading.Event(), None
        self.start()

    def get(self):
        self.wanted = time.time() + 10
        self.wake.set()
        for _ in range(40):  # the first reading takes a moment
            if self.now:
                break
            time.sleep(0.05)
        return self.now or {}

    def run(self):
        import psutil
        counters = heat = net = None
        while True:
            if time.time() > self.wanted:
                self.now, net = None, None
                self.wake.clear()
                self.wake.wait()
                psutil.cpu_percent(None)
                time.sleep(0.5)
            try:
                if heat is None:
                    heat = Heat()
                    try:
                        counters = Pdh(self.LOAD, self.MEMORY)
                        time.sleep(0.3)
                    except OSError:
                        counters = None
                memory, disk = psutil.virtual_memory(), shutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\")
                now = {"cpu": round(psutil.cpu_percent(None)), "mem": round(memory.percent),
                       "used": round((memory.total - memory.available) / 2 ** 30, 1), "total": round(memory.total / 2 ** 30),
                       "free": round(disk.free / 2 ** 30), "up": int(time.time() - psutil.boot_time()), "gpu": None, "heat": heat.read()}
                read = counters.read() if counters else {}
                if read.get(self.LOAD):
                    now["gpu"] = min(100, round(self.busiest(read[self.LOAD])))
                if read.get(self.MEMORY):
                    now["vram"] = round(max(v for _, v in read[self.MEMORY]) / 2 ** 30, 1)
                io, at = psutil.net_io_counters(), time.time()
                if net:
                    now["down"], now["sent"] = (max(0, int((a - b) / (at - net[2]))) for a, b in
                                                ((io.bytes_recv, net[0]), (io.bytes_sent, net[1])))
                net = (io.bytes_recv, io.bytes_sent, at)
                self.now = now
            except Exception as e:
                print("PC readings:", type(e).__name__, e)
                time.sleep(5)
            time.sleep(1.5)

    @staticmethod
    def busiest(engines):
        """Task Manager's figure: each engine adds up over programs, and the busiest one counts."""
        total = {}
        for name, value in engines:
            engine = re.sub(r"^pid_\d+_", "", name)
            total[engine] = total.get(engine, 0) + value
        return max(total.values(), default=0)


# ------------------------------------------------------------- the beat
def find_beat(level, rate):
    """Tempo and time since the last beat, from how loud the PC was over the last seconds.
    Returns (beats a minute, seconds since a beat, how sure from 0 to 1), or None."""
    n = len(level)
    if n < rate * 4 or max(level) < 0.004:
        return None
    rise, slow = [0.0] * n, level[0]
    for i in range(1, n):  # what starts suddenly, compared with how loud it has been
        rise[i] = max(0.0, level[i] - level[i - 1]) / (slow + 0.02)
        slow += (level[i] - slow) * 0.03
    mean = sum(rise) / n
    rise = [x - mean for x in rise]
    whole = sum(x * x for x in rise) or 1e-9

    def match(lag):
        whole_lag, part = int(lag), lag - int(lag)
        return sum(rise[i] * (rise[i - whole_lag] * (1 - part) + rise[i - whole_lag - 1] * part)
                   for i in range(whole_lag + 1, n)) / whole * n / (n - whole_lag)
    best = (0, 0)
    for half in range(int(rate * 120 / 185), int(rate * 120 / 62) + 1):
        lag = half / 2
        bpm = rate * 60 / lag
        likely = math.exp(-0.5 * (math.log(bpm / 115) / math.log(2) / 0.75) ** 2)  # most songs sit near 115
        best = max(best, ((match(lag) + 0.5 * match(lag * 2)) * likely, lag))
    if best[1] == 0:
        return None
    lag, soft = best[1], [(rise[i - 1] + 2 * rise[i] + rise[min(n - 1, i + 1)]) / 4 for i in range(n)]
    rise, whole = soft, sum(x * x for x in soft) or 1e-9
    for beats in (2, 4, 8):  # the further apart two beats are, the finer they measure the tempo
        if lag * beats > n * 0.6:
            break
        lag = max((match((lag + s / 5 / beats) * beats), lag + s / 5 / beats) for s in range(-4, 5))[1]
    phase = max((sum(rise[int(n - 1 - o - k * lag)] for k in range(int((n - 1 - o) / lag))), o) for o in range(int(lag)))[1]
    return rate * 60 / lag, phase / rate, max(0.0, min(1.0, match(lag)))


class Beat(threading.Thread):
    """Listens to how loud the PC is, never to the sound itself, so the deck can move with the music."""
    RATE = 50

    def __init__(self, playing):
        super().__init__(daemon=True)
        self.playing, self.bpm, self.at, self.version, self.judged = playing, 0, 0, 0, 0
        self.start()

    def state(self):
        """For the page: the tempo, and milliseconds until the next beat."""
        if not self.bpm:
            return None
        gap = 60 / self.bpm
        return {"bpm": round(self.bpm, 1), "v": self.version, "in": int((gap - (time.time() - self.at) % gap) * 1000)}

    def hear(self, found, now):
        if not found or found[2] < 0.16:
            return
        bpm, ago, _ = found
        gap = 60 / bpm
        off = abs(((now - ago - self.at) / gap + 0.5) % 1 - 0.5) * gap if self.bpm else 1
        if not self.bpm or abs(bpm - self.bpm) > 1.2 or off > 0.07:  # small wobbles would only make it stutter
            self.bpm, self.at, self.version = bpm, now - ago, self.version + 1

    def run(self):
        level, meter, looked, next_at = [], None, 0, 0
        try:
            sys.coinit_flags = 0
            import comtypes
            from pycaw.api.endpointvolume import IAudioMeterInformation
            from pycaw.pycaw import AudioUtilities
            comtypes.CoInitializeEx(0)
        except Exception as e:
            print("The beat can't be heard:", type(e).__name__, e)
            return
        while True:
            if not self.playing():
                level, self.bpm = [], 0
                time.sleep(0.4)
                next_at = 0
                continue
            try:
                now = time.perf_counter()
                if meter is None or now - looked > 5:  # the output may have been switched
                    device = AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(0, 1)
                    meter = device.Activate(IAudioMeterInformation._iid_, comtypes.CLSCTX_ALL, None).QueryInterface(IAudioMeterInformation)
                    looked = now
                level.append(float(meter.GetPeakValue()))
                if len(level) > self.RATE * 8:
                    del level[0]
                if len(level) >= self.RATE * 4 and now - self.judged > 2:
                    self.judged = now
                    self.hear(find_beat(level, self.RATE), time.time())
            except Exception:
                meter = None
                time.sleep(1)
            next_at = max(next_at + 1 / self.RATE, time.perf_counter() - 0.05) if next_at else time.perf_counter() + 1 / self.RATE
            time.sleep(max(0, next_at - time.perf_counter()))


# ------------------------------------------------------------- lyrics
class Lyrics:
    """Lyrics from LRCLIB, a free and open library. Asked only when the big view shows a song."""
    EXTRA = re.compile(r"\s*[\(\[][^)\]]*\b(official|video|audio|lyrics?|visuali[sz]er|remaster\w*|m/?v|hd|hq|4k|live|feat\.?|ft\.?|with|prod\.?)\b[^)\]]*[\)\]]"
                       r"|\s+-\s+(official|remaster|live|radio edit|single version).*$|\s+(feat\.?|ft\.?)\s+.*$", re.I)

    def __init__(self, version):
        self.agent = "iPad Deck %s (https://github.com/tsh9l/ipad-deck)" % version
        self.known, self.lock, self.rest = {}, threading.Lock(), 0

    @classmethod
    def tidy(cls, title, artist):
        artist = re.sub(r"\s*-\s*topic$|vevo$", "", artist, flags=re.I).strip()
        title = cls.EXTRA.sub("", title).strip() or title
        if " - " in title and (not artist or title.split(" - ")[0].lower().replace(" ", "") == artist.lower().replace(" ", "")):
            artist, title = (x.strip() for x in title.split(" - ", 1))
        return title, re.split(r"\s*(?:,|&|\u2022| x )\s*", artist)[0]

    @staticmethod
    def lines(text):
        """[[seconds, words], ...] from "[mm:ss.xx] words"."""
        found = []
        for row in (text or "").splitlines():
            times = re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", row)
            words = re.sub(r"\[[^\]]*\]|<[\d:.]+>", "", row).strip()
            found += [[round(int(m) * 60 + float(s), 2), words[:200]] for m, s in times]
        found.sort(key=lambda x: x[0])
        return found[:400]

    def ask(self, path, **what):
        url = "https://lrclib.net/api/%s?%s" % (path, urllib.parse.urlencode(what))
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": self.agent}), timeout=10) as answer:
            return json.loads(answer.read(3000000))

    def choose(self, found, length):
        """The timed one whose length is closest. Another recording's timing would run out of step."""
        good = [f for f in found if f.get("syncedLyrics") and (not length or abs((f.get("duration") or 0) - length) <= 3)]
        return min(good, key=lambda f: abs((f.get("duration") or 0) - length), default=None)

    def get(self, title, artist, length):
        title, artist = self.tidy(title, artist or "")
        key = (title.lower(), artist.lower(), round(length or 0))
        with self.lock:  # one question at a time
            if key in self.known:
                return self.known[key]
            if time.time() < self.rest or not title or not artist:
                return []
            try:
                found = self.choose(self.ask("search", track_name=title, artist_name=artist), length)
                answer = self.lines(found["syncedLyrics"]) if found else []
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    self.rest = time.time() + max(60, int(e.headers.get("Retry-After") or 0))
                    return []
                answer = []
            except Exception as e:
                print("Lyrics:", type(e).__name__, e)
                self.rest = time.time() + 30
                return []
            if len(self.known) > 200:
                self.known.clear()
            self.known[key] = answer
            return answer


# ------------------------------------------------------------- games
class Games(threading.Thread):
    """Notices when a game is open, so the deck can switch to its game layout."""
    KNOWN = {"league of legends", "dota2", "cs2", "valorant-win64-shipping", "overwatch", "r5apex", "r5apex_dx12", "wow",
             "fortniteclient-win64-shipping", "rocketleague", "tslgame", "rainbowsix", "helldivers2", "marvel-win64-shipping",
             "pathofexile", "pathofexilesteam", "pathofexile_x64", "pathofexile_x64steam", "diablo iv", "blackdesert64",
             "ffxiv_dx11", "eldenring", "nightreign", "cyberpunk2077", "witcher3", "bg3", "bg3_dx11", "gta5", "gta5_enhanced", "rdr2",
             "genshinimpact", "starrail", "zenlesszonezero", "monsterhunterwilds", "terraria", "factorio", "hades2", "forzahorizon5",
             "fc26", "robloxplayerbeta", "deadlock", "project8"}

    def __init__(self, windows, config):
        super().__init__(daemon=True)
        self.windows, self.config, self.now = windows, config, None
        self.trust = ssl.create_default_context()  # Riot's local address has its own certificate
        self.trust.check_hostname, self.trust.verify_mode = False, ssl.CERT_NONE
        self.start()

    def run(self):
        seen, missed, said = {}, 0, None
        while True:
            try:
                setting = self.config().get("game") or {}
                mine = {str(n).lower() for n in setting.get("apps") or []}
                game = None if setting.get("on") is False else next(
                    (w for w in self.windows() if w["n"].lower() in self.KNOWN or w["name"].lower() in mine), None)
                if game:
                    missed = 0
                    since = seen.setdefault(game["id"], int(time.time()))
                    now = {"name": game["name"][:40], "id": game["id"], "since": since}
                    if game["n"] == "league of legends":
                        match = self.league()
                        if match and self.now and self.now["id"] == game["id"] and abs(match["since"] - self.now["since"]) < 3:
                            match["since"] = self.now["since"]  # rounding, not a new time
                        now.update(match or {k: v for k, v in (self.now or {}).items() if k in ("since", "match") and self.now["id"] == game["id"]})
                    self.now = now
                    say = (game["id"], "match" in now)
                    if say != said:  # for the log
                        said = say
                        print(time.strftime("%H:%M:%S"), "Game open:", now["name"], "with score" if say[1] else "without score")
                elif self.now:
                    missed += 1
                    if missed > 2:  # a game can lose its window for a moment while it changes mode
                        self.now, seen, said = None, {}, None
                        print(time.strftime("%H:%M:%S"), "Game closed")
            except Exception as e:
                print("Games:", type(e).__name__, e)
                time.sleep(10)
            time.sleep(1.5)

    def league(self):
        """Your own score, from the address the game offers on this PC for exactly this."""
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=self.trust)).open(
                    "https://127.0.0.1:2999/liveclientdata/allgamedata", timeout=1.5) as answer:
                return self.score(json.loads(answer.read(3000000)), time.time())
        except (OSError, ValueError, KeyError):  # still loading, or just over
            return None

    @staticmethod
    def score(data, now):
        me = data.get("activePlayer") or {}
        names = {me.get(k) for k in ("riotId", "summonerName")} - {None, ""}
        player = next((p for p in data.get("allPlayers") or [] if names & {p.get("riotId"), p.get("summonerName")}), None)
        since = int(now - float(data["gameData"]["gameTime"]))
        if not player:
            return {"since": since}
        s = player["scores"]
        return {"since": since, "match": {"champ": player.get("championName", ""), "k": s["kills"], "d": s["deaths"], "a": s["assists"],
                                          "cs": s["creepScore"], "level": player.get("level", 0),
                                          "back": math.ceil(player.get("respawnTimer") or 0) if player.get("isDead") else 0}}
