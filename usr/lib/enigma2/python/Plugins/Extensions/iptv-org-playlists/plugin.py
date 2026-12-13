# for localized messages
from . import _, group_titles, __version__

from os import listdir, path as os_path, remove as os_remove, rename as os_rename
from re import compile as re_compile, sub as re_sub
from time import time
import pickle

from requests import get
from twisted.internet.threads import deferToThread

from enigma import eDVBDB, eTimer, getDesktop, eListboxPythonMultiContent, gFont, gRGB, RT_HALIGN_LEFT, RT_HALIGN_CENTER, RT_VALIGN_CENTER

from Components.ActionMap import ActionMap
from Components.config import config, ConfigSubsection, ConfigSelection, ConfigText, configfile
from Components.Label import Label
from Components.MenuList import MenuList
from Components.MultiContent import MultiContentEntryText
from Components.Sources.StaticText import StaticText
from Plugins.Plugin import PluginDescriptor
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen, ScreenSummary
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Tools.Directories import sanitizeFilename


LOG = "[iptv-org plugin]"

config.plugins.iptv_org = ConfigSubsection()
choices = {"genre": _("genre"), "language": _("language"), "country": _("country")}
config.plugins.iptv_org.current = ConfigSelection(choices=[(x[0], x[1]) for x in choices.items()], default=list(choices.keys())[0])
for choice in choices:
	setattr(config.plugins.iptv_org, choice, ConfigText("", False))
config.plugins.iptv_org.theme = ConfigSelection(choices=[("light", _("Light")), ("dark", _("Dark"))], default="light")

STREAM_SCHEMES = ("http://", "https://", "rtmp://", "rtmps://", "rtsp://", "rtp://", "udp://", "mms://")
GROUP_RE = re_compile(r'group-title="([^"]*)"')
BOUQUET_DIR = "/etc/enigma2"
BOUQUET_PREFIX = "userbouquet.iptv-org."
# Group titles that exist in more than one playlist (e.g. "Undefined" is both a genre and a language).
SHARED_GROUPS = ("Undefined",)


def groupTitle(group):
	return group_titles.get(group, group)


class Fetcher():
	def __init__(self):
		self.cachefile = "/tmp/iptv-org.v2.cache"  # v2: entries are (name, url, user_agent)
		self.playlists = {"country": "https://iptv-org.github.io/iptv/index.country.m3u", "genre": "https://iptv-org.github.io/iptv/index.category.m3u", "language": "https://iptv-org.github.io/iptv/index.language.m3u"}
		self.bouquetFilename = BOUQUET_PREFIX + "%s.%s.tv"
		self.bouquetName = _("iptv-org")
		self.playlists_processed = {key: {} for key in self.playlists.keys()}
		self.cache_updated = False
		if os_path.exists(self.cachefile):
			try:
				if os_path.getmtime(self.cachefile) < time() - 86400:  # older than one day: discard
					os_remove(self.cachefile)
				else:
					with open(self.cachefile, "rb") as cache_input:
						cached = pickle.load(cache_input)
					if isinstance(cached, dict):
						for key in self.playlists:
							if isinstance(cached.get(key), dict):
								self.playlists_processed[key] = cached[key]
			except Exception as e:
				print(LOG, "failed to open cache file", e)

	def download(self, category):
		link = self.playlists[category]
		# (connect timeout, read timeout): the country playlist is several MB, 2.5 s was not enough
		response = get(link, timeout=(10, 90), headers={"User-Agent": "Enigma2 iptv-org-playlists/" + __version__})
		response.raise_for_status()
		return response.content

	@staticmethod
	def parse(text):
		"""Parse an m3u playlist. Returns {group_title: [(channelname, url, user_agent), ...]}.
		A channel is kept once per group, so it can appear in several groups (e.g. News and General)."""
		result = {}
		seen = set()
		channelname = ""
		groups = []
		user_agent = ""
		for line in text.splitlines():
			line = line.strip()
			if not line:
				continue
			if line.startswith("#EXTINF:"):
				user_agent = ""
				# the name follows the first comma after the attributes (attribute values may contain commas)
				last_quote = line.rfind('"')
				comma = line.find(",", last_quote + 1 if last_quote >= 0 else 0)
				channelname = line[comma + 1:].strip() if comma >= 0 else ""
				match = GROUP_RE.search(line)
				groups = [g.strip() for g in match.group(1).split(";") if g.strip()] if match else []
			elif line.startswith("#EXTVLCOPT:"):
				key, _sep, value = line[11:].partition("=")
				if key.strip().lower() == "http-user-agent":
					user_agent = value.strip()
			elif line.startswith("#"):
				continue
			elif channelname and groups and line.lower().startswith(STREAM_SCHEMES):
				for group in groups:
					if (group, line) not in seen:
						seen.add((group, line))
						result.setdefault(group, []).append((channelname, line, user_agent))
				channelname = ""
				groups = []
				user_agent = ""
		return result

	def getPlaylist(self, category, force=False):
		"""Runs in a worker thread. Raises on network or parse errors."""
		if self.playlists_processed.get(category) and not force:
			return self.playlists_processed[category]
		content = self.download(category)
		parsed = self.parse(content.decode("utf-8", errors="ignore"))
		if not parsed:
			raise ValueError(_("The playlist is empty or could not be read"))
		self.playlists_processed[category] = parsed
		self.cache_updated = True
		return parsed

	@staticmethod
	def serviceRef(channelname, url, user_agent=""):
		if user_agent:
			url += "#User-Agent=" + user_agent
		return "4097:0:1:1:1:1:CCCC0000:0:0:0:%s:%s" % (url.replace(":", "%3a"), channelname.replace(":", " "))

	def bouquetFile(self, category, group_title):
		slug = re_sub(r"[^a-z0-9_-]+", "_", sanitizeFilename(group_title).strip().lower()).strip("_") or "group"
		return self.bouquetFilename % (category, slug)

	def createBouquets(self, category, enabled):
		"""Runs in the main thread (eDVBDB is not thread safe). Returns (bouquets, channels)."""
		current = self.playlists_processed[category]
		translated = list(group_titles.values())
		db = eDVBDB.getInstance()
		use_api = hasattr(db, "addOrUpdateBouquet")
		bouquets = channels = 0
		for group_title in sorted([k for k in current.keys() if k in enabled], key=lambda x: groupTitle(x).lower()):
			entries = current[group_title]
			if not entries:
				continue
			title = groupTitle(group_title)
			bouquet_list = ["1:64:0:0:0:0:0:0:0:0:%s" % title]
			for channelname, url, user_agent in sorted(entries, key=lambda e: e[0].lower()):
				bouquet_list.append(self.serviceRef(channelname, url, user_agent))
			needs_category = group_title in SHARED_GROUPS or translated.count(title) > 1
			name = self.bouquetName + (" - " + choices[category] if needs_category else "") + " - " + title
			filename = self.bouquetFile(category, group_title)
			if use_api:
				db.addOrUpdateBouquet(name, filename, bouquet_list, False)
			else:
				self.writeBouquet(name, filename, bouquet_list)
			bouquets += 1
			channels += len(entries)
		if not use_api:
			db.reloadBouquets()
		return bouquets, channels

	@staticmethod
	def writeBouquet(name, filename, services):
		"""Fallback for images without eDVBDB.addOrUpdateBouquet."""
		with open(os_path.join(BOUQUET_DIR, filename), "w", encoding="utf-8") as f:
			f.write("#NAME %s\n" % name)
			for service in services:
				if service.startswith("1:64:"):
					f.write("#SERVICE 1:64:0:0:0:0:0:0:0:0:\n#DESCRIPTION %s\n" % service[21:])
				else:
					ref, _sep, desc = service.rpartition(":")
					f.write("#SERVICE %s:\n#DESCRIPTION %s\n" % (ref, desc))
		index = os_path.join(BOUQUET_DIR, "bouquets.tv")
		line = '#SERVICE 1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "%s" ORDER BY bouquet\n' % filename
		with open(index, encoding="utf-8", errors="ignore") as f:
			lines = f.readlines()
		if not any('"%s"' % filename in x for x in lines):
			with open(index, "a", encoding="utf-8") as f:
				f.write(line)

	@staticmethod
	def removeAllBouquets():
		"""Remove every iptv-org bouquet (also the ones made by older versions). Returns how many."""
		index = os_path.join(BOUQUET_DIR, "bouquets.tv")
		removed = 0
		try:
			with open(index, encoding="utf-8", errors="ignore") as f:
				lines = f.readlines()
			kept = [x for x in lines if '"' + BOUQUET_PREFIX not in x]
			if len(kept) != len(lines):
				with open(index + ".tmp", "w", encoding="utf-8") as f:
					f.writelines(kept)
				os_rename(index + ".tmp", index)
		except OSError as e:
			print(LOG, "could not update bouquets.tv", e)
		for filename in listdir(BOUQUET_DIR):
			if filename.startswith(BOUQUET_PREFIX) and filename.endswith(".tv"):
				try:
					os_remove(os_path.join(BOUQUET_DIR, filename))
					removed += 1
				except OSError as e:
					print(LOG, "could not remove", filename, e)
		eDVBDB.getInstance().reloadBouquets()
		return removed

	def cleanup(self):
		if self.cache_updated:
			try:
				with open(self.cachefile, "wb") as cache_output:
					pickle.dump(self.playlists_processed, cache_output, pickle.HIGHEST_PROTOCOL)
			except Exception as e:
				print(LOG, "failed to write cache file", e)


# ---------------------------------------------------------------- look & feel
# Card layout inspired by the iptv-org website. Designed for 1920x1080 and scaled to the current desktop.
# A skin can override it with a screen named "IPTVOrgPlaylists" (widgets: see SKIN_FHD).
THEMES = {
	"light": {
		"BG": 0xf6f8fa, "HEADER": 0xffffff, "CARD": 0xffffff, "CARD_SEL": 0xeef5ff, "BORDER": 0xd0d7de,
		"TEXT": 0x1f2328, "MUTED": 0x656d76, "PILL": 0xeff1f3, "PILL_TEXT": 0x1f2328, "ACCENT": 0x0969da,
		"ON": 0x1a7f37, "ON_TEXT": 0xffffff, "WARN": 0x9a6700,
	},
	"dark": {
		"BG": 0x0d1117, "HEADER": 0x161b22, "CARD": 0x161b22, "CARD_SEL": 0x1c2a3d, "BORDER": 0x30363d,
		"TEXT": 0xe6edf3, "MUTED": 0x8b949e, "PILL": 0x21262d, "PILL_TEXT": 0xc9d1d9, "ACCENT": 0x2f81f7,
		"ON": 0x238636, "ON_TEXT": 0xffffff, "WARN": 0xd29922,
	},
}
BADGE_COLORS = (0x0969da, 0x8250df, 0xbf3989, 0xcf222e, 0xbc4c00, 0x1a7f37, 0x1b7c83, 0x6e7781, 0x4d2d8f, 0x953800)
BUTTON_COLORS = {"RED": 0xe53935, "GREEN": 0x43a047, "YELLOW": 0xfdd835, "BLUE": 0x1e88e5}

PLUGIN_DIR = os_path.dirname(os_path.abspath(__file__)) if "__file__" in globals() else "/usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists"

SKIN_FHD = """
<screen name="IPTVOrgPlaylists" position="0,0" size="1920,1080" flags="wfNoBorder" backgroundColor="{BG}">
	<eLabel position="0,0" size="1920,100" backgroundColor="{HEADER}" zPosition="-2" />
	<eLabel position="0,100" size="1920,2" backgroundColor="{BORDER}" />
	<ePixmap pixmap="{LOGO}" position="60,22" size="56,56" alphatest="blend" scale="1" />
	<widget source="Title" render="Label" position="132,22" size="1000,56" font="Regular;34" valign="center" foregroundColor="{TEXT}" backgroundColor="{HEADER}" transparent="1" />
	<widget source="category" render="Label" position="1560,28" size="300,44" font="Regular;24" halign="center" valign="center" foregroundColor="#00ffffff" backgroundColor="{ACCENT}" />

	<eLabel position="60,124" size="1800,68" backgroundColor="{BORDER}" zPosition="-2" />
	<eLabel position="62,126" size="1796,64" backgroundColor="{CARD}" zPosition="-1" />
	<widget source="search" render="Label" position="90,126" size="1560,64" font="Regular;26" valign="center" foregroundColor="{TEXT}" backgroundColor="{CARD}" transparent="1" />
	<widget source="key_text" render="Label" position="1720,138" size="120,40" font="Regular;20" halign="center" valign="center" foregroundColor="{PILL_TEXT}" backgroundColor="{PILL}" />
	<widget source="found" render="Label" position="64,202" size="900,36" font="Regular;22" valign="center" foregroundColor="{MUTED}" backgroundColor="{BG}" transparent="1" />
	<widget source="selected" render="Label" position="960,202" size="896,36" font="Regular;22" halign="right" valign="center" foregroundColor="{MUTED}" backgroundColor="{BG}" transparent="1" />

	<widget name="config" position="60,244" size="1120,672" itemHeight="96" scrollbarMode="showOnDemand" enableWrapAround="1" foregroundColor="{TEXT}" backgroundColor="{BG}" foregroundColorSelected="{TEXT}" backgroundColorSelected="{BG}" transparent="0" />

	<eLabel position="1210,250" size="650,660" backgroundColor="{BORDER}" zPosition="-2" />
	<eLabel position="1212,252" size="646,656" backgroundColor="{CARD}" zPosition="-1" />
	<widget name="badge" position="1240,280" size="76,76" font="Regular;30" halign="center" valign="center" foregroundColor="#00ffffff" backgroundColor="{ACCENT}" />
	<widget source="info_title" render="Label" position="1336,276" size="500,44" font="Regular;32" valign="center" foregroundColor="{TEXT}" backgroundColor="{CARD}" transparent="1" />
	<widget source="info_sub" render="Label" position="1336,320" size="500,36" font="Regular;22" valign="center" foregroundColor="{MUTED}" backgroundColor="{CARD}" transparent="1" />
	<eLabel position="1240,380" size="590,2" backgroundColor="{BORDER}" />
	<widget source="info" render="Label" position="1240,396" size="590,440" font="Regular;24" foregroundColor="{TEXT}" backgroundColor="{CARD}" transparent="1" />
	<widget source="status" render="Label" position="1240,840" size="590,56" font="Regular;21" valign="bottom" foregroundColor="{WARN}" backgroundColor="{CARD}" transparent="1" />

	<eLabel position="0,950" size="1920,130" backgroundColor="{HEADER}" zPosition="-2" />
	<eLabel position="0,950" size="1920,2" backgroundColor="{BORDER}" />
	<eLabel position="60,990" size="10,44" backgroundColor="{RED}" />
	<widget source="key_red" render="Label" position="84,990" size="340,44" font="Regular;26" valign="center" foregroundColor="{TEXT}" backgroundColor="{HEADER}" transparent="1" />
	<eLabel position="440,990" size="10,44" backgroundColor="{GREEN}" />
	<widget source="key_green" render="Label" position="464,990" size="340,44" font="Regular;26" valign="center" foregroundColor="{TEXT}" backgroundColor="{HEADER}" transparent="1" />
	<eLabel position="820,990" size="10,44" backgroundColor="{YELLOW}" />
	<widget source="key_yellow" render="Label" position="844,990" size="340,44" font="Regular;26" valign="center" foregroundColor="{TEXT}" backgroundColor="{HEADER}" transparent="1" />
	<eLabel position="1200,990" size="10,44" backgroundColor="{BLUE}" />
	<widget source="key_blue" render="Label" position="1224,990" size="340,44" font="Regular;26" valign="center" foregroundColor="{TEXT}" backgroundColor="{HEADER}" transparent="1" />
	<widget source="key_menu" render="Label" position="1740,992" size="120,40" font="Regular;20" halign="center" valign="center" foregroundColor="{PILL_TEXT}" backgroundColor="{PILL}" />
</screen>"""

_SCALE_RE = re_compile(r'(position|size)="(\d+),(\d+)"|(font="Regular;)(\d+)"|(itemHeight=")(\d+)"')


def scaleFactor():
	try:
		return getDesktop(0).size().width() / 1920.0
	except Exception:
		return 1.0


def themeColors():
	return THEMES.get(config.plugins.iptv_org.theme.value, THEMES["light"])


def buildSkin(factor=None):
	factor = scaleFactor() if factor is None else factor
	values = {k: "#00%06x" % v for k, v in list(themeColors().items()) + list(BUTTON_COLORS.items())}
	values["LOGO"] = os_path.join(PLUGIN_DIR, "logo.png")
	skin = SKIN_FHD
	for key, value in values.items():
		skin = skin.replace("{%s}" % key, value)
	if abs(factor - 1.0) < 0.01:
		return skin

	def scale(m):
		if m.group(1):
			return '%s="%d,%d"' % (m.group(1), round(int(m.group(2)) * factor), round(int(m.group(3)) * factor))
		if m.group(4):
			return '%s%d"' % (m.group(4), round(int(m.group(5)) * factor))
		return '%s%d"' % (m.group(6), round(int(m.group(7)) * factor))
	return _SCALE_RE.sub(scale, skin)


def initials(title):
	words = [w for w in re_sub(r"[^\w\s]", " ", title).split() if w]
	if not words:
		return "?"
	if len(words) == 1:
		return words[0][:2].upper()
	return (words[0][0] + words[1][0]).upper()


def badgeColor(group):
	return BADGE_COLORS[sum(ord(c) for c in group) % len(BADGE_COLORS)]


def thousands(n):
	return "{:,}".format(n).replace(",", ".")


class CardList(MenuList):
	"""One card per group: coloured badge, title, subtitle, channel-count pill and ON/OFF pill."""
	def __init__(self, factor):
		MenuList.__init__(self, [], enableWrapAround=True, content=eListboxPythonMultiContent)
		self.f = factor
		self.l.setFont(0, gFont("Regular", self.s(30)))
		self.l.setFont(1, gFont("Regular", self.s(26)))
		self.l.setFont(2, gFont("Regular", self.s(22)))
		self.l.setItemHeight(self.s(96))
		self.width = self.s(1120) - self.s(20)  # leave room for the scrollbar

	def s(self, value):
		return int(round(value * self.f))

	def entry(self, group, count, selected):
		c = themeColors()
		s = self.s
		w = self.width
		title = groupTitle(group)
		subtitle = _("%s channels") % thousands(count)
		if title != group:
			subtitle = group + "  ·  " + subtitle
		on_text, on_back, on_fore = (_("ON"), c["ON"], c["ON_TEXT"]) if selected else (_("OFF"), c["PILL"], c["MUTED"])
		return [
			(title, group, selected, count),
			# card: border + body (the border turns blue on the highlighted card)
			MultiContentEntryText(pos=(0, s(6)), size=(w, s(84)), text="", backcolor=c["BORDER"], backcolor_sel=c["ACCENT"]),
			MultiContentEntryText(pos=(s(2), s(8)), size=(w - s(4), s(80)), text="", backcolor=c["CARD"], backcolor_sel=c["CARD_SEL"]),
			MultiContentEntryText(pos=(s(24), s(17)), size=(s(62), s(62)), font=1, flags=RT_HALIGN_CENTER | RT_VALIGN_CENTER, text=initials(title), color=0xffffff, color_sel=0xffffff, backcolor=badgeColor(group), backcolor_sel=badgeColor(group)),
			MultiContentEntryText(pos=(s(108), s(12)), size=(w - s(108) - s(330), s(44)), font=0, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=title, color=c["TEXT"], color_sel=c["TEXT"]),
			MultiContentEntryText(pos=(s(108), s(54)), size=(w - s(108) - s(330), s(30)), font=2, flags=RT_HALIGN_LEFT | RT_VALIGN_CENTER, text=subtitle, color=c["MUTED"], color_sel=c["MUTED"]),
			MultiContentEntryText(pos=(w - s(310), s(29)), size=(s(160), s(38)), font=2, flags=RT_HALIGN_CENTER | RT_VALIGN_CENTER, text=thousands(count) + " ch", color=c["PILL_TEXT"], color_sel=c["PILL_TEXT"], backcolor=c["PILL"], backcolor_sel=c["PILL"]),
			MultiContentEntryText(pos=(w - s(130), s(29)), size=(s(100), s(38)), font=2, flags=RT_HALIGN_CENTER | RT_VALIGN_CENTER, text=on_text, color=on_fore, color_sel=on_fore, backcolor=on_back, backcolor_sel=on_back),
		]


class PluginSetup(Screen):
	def __init__(self, session):
		self.factor = scaleFactor()
		self.skin = buildSkin(self.factor)
		Screen.__init__(self, session)
		self.skinName = ["IPTVOrgPlaylists"]
		self.options = []      # groups shown (after the search filter)
		self.selected = set()  # groups ticked in the current category
		self.enabled = []
		self.filter = ""
		self.busy = False
		self.closing = False
		self.fetcher = Fetcher()
		self.keyBlueText = _("Change category")
		self["config"] = CardList(self.factor)
		self["key_red"] = StaticText(_("Cancel"))
		self["key_green"] = StaticText(_("Create bouquets"))
		self["key_yellow"] = StaticText(_("Toggle all"))
		self["key_blue"] = StaticText(self.keyBlueText)
		self["key_menu"] = StaticText(_("MENU"))
		self["key_text"] = StaticText(_("TEXT"))
		for name in ("category", "search", "found", "selected", "info_title", "info_sub", "info", "status", "description"):
			self[name] = StaticText("")
		self["badge"] = Label("")
		self["actions"] = ActionMap(["SetupActions", "ColorActions", "MenuActions", "VirtualKeyboardActions"], {
			"ok": self.keyToggle,
			"save": self.keyCreate,
			"green": self.keyCreate,
			"cancel": self.keyCancel,
			"red": self.keyCancel,
			"yellow": self.keyToggleAll,
			"blue": self.keyCategory,
			"menu": self.keyMenu,
			"showVirtualKeyboard": self.keySearch,
		}, -2)
		self.setScreenTitle()
		self["config"].onSelectionChanged.append(self.updateInfo)
		self.onClose.append(self.__onClose)
		self.onLayoutFinish.append(self.loadPlaylist)

	# ---------------------------------------------------------- helpers
	def category(self):
		return config.plugins.iptv_org.current.value

	def setScreenTitle(self):
		self.setTitle(_("iptv-org playlists"))
		self["category"].text = choices.get(self.category(), self.category()).upper()

	def setStatus(self, text):
		self["status"].text = text
		self["description"].text = text

	def groups(self):
		return self.fetcher.playlists_processed.get(self.category(), {})

	def buildCards(self, keep_index=False):
		groups = self.groups()
		index = self["config"].getSelectedIndex() if keep_index else 0
		needle = self.filter.lower()
		self.options = [g for g in sorted(groups.keys(), key=lambda x: groupTitle(x).lower()) if not needle or needle in groupTitle(g).lower() or needle in g.lower()]
		self["config"].setList([self["config"].entry(g, len(groups[g]), g in self.selected) for g in self.options])
		if self.options:
			self["config"].moveToIndex(min(index, len(self.options) - 1))
		self.updateHeader()
		self.updateInfo()

	def updateHeader(self):
		groups = self.groups()
		total = sum(len(v) for v in groups.values())
		self["search"].text = (_("Search") + ": " + self.filter) if self.filter else _("Press TEXT to search a group")
		if self.filter:
			self["found"].text = _("Found %d of %d group(s)") % (len(self.options), len(groups))
		else:
			self["found"].text = _("Found %d group(s) · %s channel(s)") % (len(groups), thousands(total))
		channels = sum(len(groups.get(g, [])) for g in self.selected)
		self["selected"].text = _("Selected: %d group(s) · %s channel(s)") % (len(self.selected), thousands(channels))

	def setBadge(self, text, color):
		self["badge"].setText(text)
		try:
			self["badge"].instance.setBackgroundColor(gRGB(color))
			self["badge"].instance.invalidate()
		except Exception:
			pass  # widget not shown yet

	def updateInfo(self):
		groups = self.groups()
		try:
			index = self["config"].getSelectedIndex()
		except Exception:
			index = -1
		if self.busy or not self.options or not 0 <= index < len(self.options):
			self.setBadge("", themeColors()["PILL"])
			self["info_title"].text = ""
			self["info_sub"].text = ""
			self["info"].text = ""
			return
		group = self.options[index]
		title = groupTitle(group)
		channels = groups.get(group, [])
		self.setBadge(initials(title), badgeColor(group))
		self["info_title"].text = title
		state = _("will be created") if group in self.selected else _("not selected")
		self["info_sub"].text = _("%s channels") % thousands(len(channels)) + "  ·  " + state
		shown = 12
		lines = ["•  " + name for name, _url, _ua in sorted(channels, key=lambda e: e[0].lower())[:shown]]
		if len(channels) > shown:
			lines.append("   " + _("... and %d more") % (len(channels) - shown))
		self["info"].text = "\n".join(lines)

	# ---------------------------------------------------------- loading
	def loadPlaylist(self, force=False):
		self.busy = True
		self["config"].setList([])
		self.options = []
		self.updateInfo()
		self["search"].text = ""
		self["found"].text = ""
		self["selected"].text = ""
		self.setStatus(_("Downloading playlist - Please wait!"))
		deferToThread(self.fetcher.getPlaylist, self.category(), force).addCallbacks(self.playlistLoaded, self.playlistFailed)

	def playlistLoaded(self, result):
		if self.closing:
			return
		groups = self.groups()
		self.selected = {x for x in getattr(config.plugins.iptv_org, self.category()).value.split("|") if x in groups}
		self.busy = False
		self.setStatus(_("OK: select · TEXT: search · MENU: options"))
		self.buildCards()

	def playlistFailed(self, failure):
		if self.closing:
			return
		error = failure.getErrorMessage() if hasattr(failure, "getErrorMessage") else str(failure)
		print(LOG, "download failed:", error)
		self.busy = False
		self.options = []
		self["config"].setList([])
		self.updateInfo()
		self["found"].text = ""
		self.setStatus(_("Download failed. Check the internet connection and press MENU to retry.") + " " + error[:80])

	# ---------------------------------------------------------- keys
	def refreshCard(self, index):
		groups = self.groups()
		group = self.options[index]
		self["config"].list[index] = self["config"].entry(group, len(groups[group]), group in self.selected)
		self["config"].l.invalidateEntry(index)

	def keyToggle(self):
		if self.busy or not self.options:
			return
		index = self["config"].getSelectedIndex()
		group = self.options[index]
		self.selected.symmetric_difference_update({group})
		self.refreshCard(index)
		self.updateHeader()
		self.updateInfo()

	def keyToggleAll(self):
		if self.busy or not self.options:
			return
		shown = set(self.options)
		if shown <= self.selected:
			self.selected -= shown  # everything visible is on: switch it all off
		else:
			self.selected |= shown
		self.buildCards(keep_index=True)

	def keySearch(self):
		if self.busy or not self.groups():
			return
		self.session.openWithCallback(self.searchCallback, VirtualKeyBoard, title=_("Search a group (empty = show all)"), text=self.filter)

	def searchCallback(self, text):
		if text is None:
			return
		self.filter = text.strip()
		self.buildCards()

	def readList(self):
		if self.busy or not self.groups():
			return  # nothing loaded: keep the saved selection as it is
		self.enabled = sorted(self.selected)
		getattr(config.plugins.iptv_org, self.category()).value = "|".join(self.enabled)

	def keyCreate(self):
		if self.busy:
			return
		self.readList()
		if not self.enabled:
			self.session.open(MessageBox, _("Please select the bouquets you wish to create"), MessageBox.TYPE_INFO, timeout=5)
			return
		self.busy = True
		for key in ("key_red", "key_green", "key_yellow", "key_blue"):
			self[key].text = ""
		self.setStatus(_("Creating bouquets. This may take some time. Please be patient."))
		config.plugins.iptv_org.current.save()
		for choice in choices:
			getattr(config.plugins.iptv_org, choice).save()
		configfile.save()
		self.runtimer = eTimer()
		self.runtimer.callback.append(self.doRun)
		self.runtimer.start(10, 1)

	def doRun(self):
		try:
			bouquets, channels = self.fetcher.createBouquets(self.category(), self.enabled)
			message = _("%d bouquets created with %d channels.") % (bouquets, channels)
			msg_type = MessageBox.TYPE_INFO
		except Exception as e:
			print(LOG, "failed to create bouquets", e)
			message = _("Creating the bouquets failed:") + "\n" + str(e)
			msg_type = MessageBox.TYPE_ERROR
		self.session.openWithCallback(self.close, MessageBox, message, msg_type, timeout=6)

	def keyCancel(self):
		if self.filter:  # first EXIT clears the search
			self.filter = ""
			self.buildCards()
			return
		self.readList()
		if any([getattr(config.plugins.iptv_org, choice).isChanged() for choice in choices]):
			self.session.openWithCallback(self.cancelConfirm, MessageBox, _("Really close without saving settings?"))
		else:
			config.plugins.iptv_org.current.cancel()
			self.close()

	def cancelConfirm(self, result):
		if not result:
			return
		config.plugins.iptv_org.current.cancel()
		for choice in choices:
			getattr(config.plugins.iptv_org, choice).cancel()
		self.close()

	def keyCategory(self):
		if self.busy:
			return
		current = config.plugins.iptv_org.current
		self.session.openWithCallback(
			self.keyCategoryCallback, ChoiceBox, title=self.keyBlueText,
			list=list(zip(current.description, current.choices)),
			selection=current.getIndex(),
			keys=[]
		)

	def keyCategoryCallback(self, answer):
		if answer and answer[1] != self.category():
			self.readList()  # keep what was ticked in the category we are leaving
			config.plugins.iptv_org.current.value = answer[1]
			self.filter = ""
			self.setScreenTitle()
			self.loadPlaylist()

	def keyMenu(self):
		if self.busy:
			return
		other = "dark" if config.plugins.iptv_org.theme.value == "light" else "light"
		menu = [
			(_("Reload playlist from internet"), "reload"),
			(_("Dark theme") if other == "dark" else _("Light theme"), "theme"),
			(_("Remove all iptv-org bouquets"), "remove"),
		]
		self.session.openWithCallback(self.menuCallback, ChoiceBox, title=_("iptv-org playlists") + " " + __version__, list=menu)

	def menuCallback(self, answer):
		if not answer:
			return
		if answer[1] == "reload":
			self.readList()
			self.loadPlaylist(force=True)
		elif answer[1] == "theme":
			self.readList()
			theme = config.plugins.iptv_org.theme
			theme.value = "dark" if theme.value == "light" else "light"
			theme.save()
			configfile.save()
			self.close("restart")  # PluginMain reopens the screen with the new colours
		elif answer[1] == "remove":
			self.session.openWithCallback(self.removeConfirm, MessageBox, _("Remove all iptv-org bouquets from the channel list?"))

	def removeConfirm(self, result):
		if result:
			removed = self.fetcher.removeAllBouquets()
			self.session.open(MessageBox, _("%d bouquets removed.") % removed, MessageBox.TYPE_INFO, timeout=5)

	def __onClose(self):
		self.closing = True
		self.fetcher.cleanup()

	def createSummary(self):
		return PluginSummary


class PluginSummary(ScreenSummary):
	def __init__(self, session, parent):
		ScreenSummary.__init__(self, session, parent=parent)
		self.skinName = "PluginBrowserSummary"
		self["entry"] = StaticText("")
		if self.addWatcher not in self.onShow:
			self.onShow.append(self.addWatcher)
		if self.removeWatcher not in self.onHide:
			self.onHide.append(self.removeWatcher)

	def addWatcher(self):
		if self.selectionChanged not in self.parent["config"].onSelectionChanged:
			self.parent["config"].onSelectionChanged.append(self.selectionChanged)
		self.selectionChanged()

	def removeWatcher(self):
		if self.selectionChanged in self.parent["config"].onSelectionChanged:
			self.parent["config"].onSelectionChanged.remove(self.selectionChanged)

	def selectionChanged(self):
		self["entry"].text = item[0][0] if (item := (self.parent["config"].getCurrent())) else ""


def PluginMain(session, **kwargs):
	def reopen(result=None):
		if result == "restart":
			session.openWithCallback(reopen, PluginSetup)
	session.openWithCallback(reopen, PluginSetup)


def Plugins(**kwargs):
	return [PluginDescriptor(name="iptv-org playlists", description=_("Make IPTV bouquets based on m3u playlists from github.com/iptv-org"), where=PluginDescriptor.WHERE_PLUGINMENU, icon="icon.png", needsRestart=False, fnc=PluginMain)]
