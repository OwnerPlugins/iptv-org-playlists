<h1 align="center">📺 iptv-org Playlists for Enigma2</h1>

<p align="center">
  <a href="https://github.com/Belfagor2005/iptv-org-playlists">
    <img src="https://img.shields.io/badge/Version-1.2.1-blue.svg" alt="Version">
  </a>

  <a href="https://www.gnu.org/licenses/gpl-3.0.html">
    <img src="https://img.shields.io/badge/License-GPLv3-green.svg" alt="License">
  </a>

  <a href="https://www.python.org">
    <img src="https://img.shields.io/badge/Python-3.x-yellow.svg" alt="Python">
  </a>

  <a href="https://github.com/Belfagor2005/iptv-org-playlists/actions/workflows/pylint.yml">
    <img src="https://github.com/Belfagor2005/iptv-org-playlists/actions/workflows/pylint.yml/badge.svg" alt="Python package">
  </a>
</p>

<p align="center">
  <a href="https://github.com/Belfagor2005">
    <img src="https://komarev.com/ghpvc/?username=Belfagor2005&label=Repository%20Views&color=blueviolet" alt="Visitors">
  </a>
</p>

<p align="center">
  <a href="https://ko-fi.com/lululla">
    <img src="https://img.shields.io/badge/_-Donate-red.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="Ko-fi">
  </a>

  <a href="https://paypal.me/belfagor2005">
    <img src="https://img.shields.io/badge/_-Donate-green.svg?logo=githubsponsors&labelColor=555555&style=for-the-badge" alt="PayPal">
  </a>
</p>

<p align="center">
  <img src="https://raw.githubusercontent.com/Belfagor2005/iptv-org-playlists/main/screen/main-light.png" alt="iptv-org Playlists" width="800">
</p>

---

## 📌 About

**iptv-org Playlists** is an Enigma2 plugin that turns the public playlists of [iptv-org](https://github.com/iptv-org/iptv) into bouquets in your channel list.

- 🗂️ Groups by **genre**, **language** or **country**
- 🃏 Card interface with search, channel preview and light / dark theme
- 🖥️ Resolutions: HD | FHD | UHD (the skin scales itself)
- 🐍 Python 3 images (OpenATV, OpenPLi and derivatives)

---

## 🗓️ Version History

### v1.2.1 (Current)

**Fixes**
- ✅ Right card (channel preview) and search bar showed nothing on the receiver: their background was drawn on top of the text. The backgrounds now sit below the text (`zPosition`).
- ✅ The channel preview reads the highlighted group from the plugin's own list, so it works whatever the list entry layout of the image.

### v1.2.0

**New**
- 🃏 **Card interface**: each group has a coloured badge, its channel count and an ON / OFF switch.
- 🔍 **Group search** with the virtual keyboard (**TEXT** key).
- 👁️ **Channel preview**: the side card lists the channels of the highlighted group.
- 🌗 **Light and dark theme**, switched from **MENU**.
- 🌍 **Translations**: `locale/` folder with 20 languages, Italian complete.
- 🖼️ New logo and plugin icon.

### v1.1.0

**Fixes**
- ✅ Crash (green screen) when the playlist download failed. The timeout was 2.5 s; it is now 10 s to connect and 90 s to download.
- ✅ Channels listed in several groups only ended up in the first one.
- ✅ Bouquets overwritten when the same group existed in two categories (e.g. *Undefined*).
- ✅ Selections lost when changing category.
- ✅ Fallback to the Enigma2 system translations never worked.

**New**
- ⚡ Download in the background: the receiver no longer freezes.
- 🧩 Streams that need a **User-Agent** (`#EXTVLCOPT:http-user-agent`) now play.
- 📡 rtmp / rtsp streams accepted.
- 🧹 **MENU → Remove all iptv-org bouquets**, also the ones made by older versions.

---

## 👥 Credits

- Plugin developed and maintained by **Lululla** – [corvoboys.org](https://www.corvoboys.org)
- Playlists from the **[iptv-org/iptv](https://github.com/iptv-org/iptv)** project (CC0)

---

## 🛠️ Features

- Three categories, from the iptv-org `index.category`, `index.language` and `index.country` playlists.
- One bouquet per selected group, channels in alphabetical order, with a marker carrying the group name on top.
- A channel that belongs to several groups (e.g. *News* and *General*) appears in **all** of them.
- 24-hour cache: reopening the plugin is instant.
- Selections are saved: next time the same groups are already ticked.
- Works on images without `eDVBDB.addOrUpdateBouquet`: the plugin writes the bouquet files and `bouquets.tv` itself.
- The skin can be replaced: a skin only needs a screen named `IPTVOrgPlaylists`.

---

## 🎮 Controls

| Key | Action |
|---|---|
| **OK** | Select / deselect the highlighted group |
| 🟢 **GREEN** | Create the bouquets of the selected groups |
| 🟡 **YELLOW** | Select / deselect all **visible** groups (also works on search results) |
| 🔵 **BLUE** | Change category (genre / language / country) |
| 🔴 **RED** / **EXIT** | Exit. If a search is active, the first EXIT clears it. |
| **TEXT** | Search a group with the virtual keyboard |
| **MENU** | Reload playlist from internet · Switch theme · Remove all iptv-org bouquets |

---

## 📥 Installation

### Online installer (recommended)

From telnet / SSH on the receiver:

```sh
wget -q --no-check-certificate https://raw.githubusercontent.com/Belfagor2005/iptv-org-playlists/main/installer.sh -O - | /bin/sh
```

The script installs `python3-requests`, downloads the latest version from GitHub and restarts Enigma2.

### `.ipk` package

Download the package from the [Releases](https://github.com/Belfagor2005/iptv-org-playlists/releases) page, copy it to `/tmp` and run:

```sh
opkg update
opkg install /tmp/enigma2-plugin-extensions-iptv-org-playlists_*_all.ipk
```

If an older version is installed, add `--force-reinstall`.

### Manual

Copy `usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists/` from this repository to the same path on the receiver, install `python3-requests` and restart Enigma2.

### Requirements

| | |
|---|---|
| Image | Enigma2 with **Python 3** |
| Packages | `python3-requests` (Twisted is part of Enigma2) |
| Network | Access to `iptv-org.github.io` |
| Player | Service 4097 (GStreamer); ServiceApp / exteplayer3 also work |

---

## 🚀 Usage

1. Open **Menu → Plugins → iptv-org playlists**.
2. The plugin downloads the playlist of the active category (a few seconds the first time).
3. Press **BLUE** to choose *genre*, *language* or *country*.
4. Press **OK** on the groups you want: the switch turns **ON**.
5. Press **GREEN**: the bouquets are created and appear in the channel list.

### Bouquet files

```
/etc/enigma2/userbouquet.iptv-org.<category>.<group>.tv
```

Example: `userbouquet.iptv-org.country.italy.tv`. The displayed name is `iptv-org - <Group>`; the category is added when the same group exists in more than one category.

---

## 🌍 Translations

All strings in the code are in English and are translated with gettext:
`locale/<lang>/LC_MESSAGES/iptv-org-playlists.po`

- **Italian**: complete (interface, countries, languages and genres).
- **Other languages** (en, fr, de, es, pt, ru, zh, ja, ar, hi, bn, id, tr, ko, vi, pl, uk, fa, th): catalogs ready, strings still to translate. Until then the plugin shows English; country names come from the Enigma2 system translations when available.

To update the catalogs run the **Update Translations** workflow on GitHub, or locally:

```sh
cd usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists
python3 update_translations.py                      # catalogs only
TRANSLATE_ONLINE=1 python3 update_translations.py   # also fills empty strings via Google
```

To fix or add a translation, edit the `.po` file of your language and open a pull request.

---

## 🔧 Troubleshooting

| Problem | Solution |
|---|---|
| *"Download failed"* | Check the receiver's internet connection, then **MENU → Reload playlist from internet**. |
| List not updated | The cache lasts 24 hours: use **MENU → Reload playlist from internet** or delete `/tmp/iptv-org.v2.cache`. |
| Duplicate bouquets after updating from 1.0 | Version 1.0 used different file names: **MENU → Remove all iptv-org bouquets** and create them again. |
| A channel does not play | Many streams are geo-blocked or offline: this depends on the source, not on the plugin. |
| Logo missing at the top | Some images do not support `scale="1"` on `ePixmap`. Open an issue with image name and version. |

Plugin log:

```sh
grep "iptv-org" /tmp/enigma2.log
```

---

## 📸 Screenshots

| Light theme | Dark theme |
|---|---|
| ![Light theme](screen/main-light.png) | ![Dark theme](screen/main-dark.png) |

<!--
  More screenshots to add in screen/ when available:
  | Search | Options menu |
  |---|---|
  | ![Group search](screen/search.png) | ![Menu](screen/menu.png) |
  ![Bouquets in the channel list](screen/bouquets.png)
-->

---

## 📂 Project Structure

```
.
├── .github/
│   ├── ISSUE_TEMPLATE/             # bug, feature and question templates
│   └── workflows/                  # PEP8, flake8, tag/release, translations, ipk publishing
├── CONTROL/                        # control, preinst, postinst, postrm of the .ipk package
├── screen/                         # screenshots used in this README
├── usr/lib/enigma2/python/Plugins/Extensions/iptv-org-playlists/
│   ├── __init__.py                 # version, translations and group names
│   ├── plugin.py                   # download, parsing, bouquets and interface
│   ├── icon.png                    # plugin menu icon (100×40)
│   ├── logo.png                    # screen logo (112×112)
│   ├── update_translations.py      # updates .pot / .po / .mo
│   ├── translate_utils.py          # Google Translate helper (placeholder-safe)
│   ├── translation_cache.json      # cache of online translations
│   └── locale/                     # translations (20 languages)
├── enigma2-plugin-extensions-iptv-org-playlists.bb   # OE feed recipe
├── installer.sh                    # online installer
├── LICENSE                         # GPLv3
└── README.md
```

---

## ⚠️ License

This project is released under the **[GNU General Public License v3](LICENSE)**.

The plugin **does not host or distribute any stream**: it only reads public links collected by iptv-org. Availability and legality of each channel depend on the source and on your country. This project is not affiliated with iptv-org.

---

## 💳 Donations

If you like this plugin, you can support the development:

- ☕ [Ko-fi](https://ko-fi.com/lululla)
- 💶 [PayPal](https://paypal.me/belfagor2005)

---

## 🔗 Links

- 🌐 [corvoboys.org](https://www.corvoboys.org)
- 📺 [iptv-org/iptv](https://github.com/iptv-org/iptv)
- 🐛 [Report a bug](https://github.com/Belfagor2005/iptv-org-playlists/issues/new/choose)
