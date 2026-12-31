# Skyline

Skyline is a Kodi skin laid out like the [Silo](https://github.com/Silo-Server/silo-server) TV apps' Skyline home, for
Kodi 21 (Omega). It works with [KodiConnectForSilo](https://github.com/im85288/KodiConnectForSilo), which puts a
Silo server's movies and TV shows into Kodi's library: the skin builds its pages from the rows on your Silo
home screen, so they follow whatever Silo shows.

Community project: not made or endorsed by the Silo team.

![Home](resources/screenshot-01.jpg)

## What it does

- **Silo's home layout.** The focused title's artwork sits crisp in the top right and fades
  into the page; its clear logo, facts (age rating, year or episode, runtime, genre, IMDb, TMDB and Rotten Tomatoes
  ratings), tagline (an episode's is its show's; without one, the cast) and quality badges (4K, Dolby Vision or HDR10, audio) sit at the left;
  rows of titles run underneath. Up from a page's first row and the artwork grows to the whole screen, with Play and
  More info; Down brings the rows back.
- **Sub menus out of the way.** A small chevron over Movies or Shows says there is more: Up brings Browse,
  Recently Added, Genres and the rest in the menu bar's place, and Down brings the bar back.
- **Pages from Silo.** Home, Movies and Shows with the rows Silo shows for each, in Silo's order:
  KodiConnectForSilo publishes Home's first rows as ready-made cards, so they draw at once, and the rest load as
  you reach them. Rows far from the one you're on drop their artwork to save memory.
- **Netflix touches.** Continue Watching cards in Silo's three lines with the time left; Remove from Continue
  Watching on the context menu key (a long OK); watched titles dimmed; a NEW EPISODE tab on shows you've
  started with an episode out this week; Top 10 rows numbered on their posters; and a "TOP 10 · #3 in IMDb
  Popular Shows" line over the hero for a title in a chart's top ten; and Play and More info on the hero, reached with Up from the first row.
- **Browse.** Films and series in Wall, Hero or List view, with A-Z on the right of them, a menu on the left (Sort,
  Unwatched only, View and Shuffle), genre chips and collections, all in Silo's own windows. Silo's box sets (Harry Potter's eight films, say) show as one card,
  with BOX SET and the film count, and open a box set page: its films in release order and a Play button for
  the next one to watch. Movies > Box sets has them all in a row, with the highlighted one's films in a row under it; a film's page has its box set's row.
- **Search** with the keys on the left and the titles beside them: films, shows and box sets as each letter is typed, small
  spelling mistakes forgiven, then titles to request. Recent searches sit under the keys, and a phone or a USB keyboard
  types there too.
- **Detail, person and Requests pages** as Silo's Apple TV app: Play / Resume, trailers, watchlist, season
  pills and episode rails, More Like This, cast to their person pages with a More with row (what else of yours the
  highlighted person is in), and Silo's Requests: yours on
  the way, Silo's Discover rows, then yours you can watch. A title's page opens on its artwork, which grows to the whole screen, with the
  main details at its foot; Down brings the episodes, cast and other rows. It says when the title came out, how long it runs and
  when it would end if you played it now, and a show's whether it is Returning, Ended or Upcoming.
  A Rate button gives a title one to five stars, and a show's theme tune plays while its page is open.
  Shows and box sets have Shuffle, and Resume shows how much is left.
- **Coming Soon** on Shows: each show you've started with its next episode's date, from Silo's calendar.
- **Showcase player** (the default): a richer overlay with Episodes (the season over the buttons) and Next
  Episode, Cast (who's in it, and what else of yours they're in), the focused button's name, a Netflix-style pause screen after 10 seconds, and Up Next to match. Silo's own player style is the other choice.
- **Live TV** in Silo's look, after Sky Stream's: the TV guide (the playing channel marked ▶, Restart what's on now), the banner (Left/Right step through a channel's programmes), the OK screen (what's on, with the playback buttons), catch-up, and Left/Right with no banner for the recent channels, the one watched before selected.
- **TV page** (with Live TV channels): On now, Live sport now and My teams as rows, with the channel you last
  watched playing behind the page and following the card you rest on; Watch and Guide where Play sits.
- **Recents** (the clock left of Home, as Sky's): Pick Up Where You Left Off (catch-up, iPlayer's Continue watching
  and Silo titles you stopped part-way, newest first, each tagged where it comes from), your recent channels and
  the places you opened (Match centre, Sports, YouTube). A Silo title's hero is Home's (its colour, logo, age rating,
  cast and quality badges); the others' say when they were last watched or opened. Up from the top row brings
  Resume, From the beginning and Remove, as Home's Play and More info.
- **Music:** a playing view with the cover, the lyrics as they're sung and the artist's picture, in the cover's colour;
  album and playlist pages with Play and Shuffle; and what's playing at the top right of every page. With Kodi's Apple
  Music add-on, a Music page (the headphones in the bar) has its mixes, your playlists and what you played lately as rows.
- Silo-style menus, dialogs, keyboard, notifications and settings; **Inter** throughout, as the Silo apps use.

| ![Movies](resources/screenshot-02.jpg) | ![Shows](resources/screenshot-03.jpg) |
|:---:|:---:|
| Movies | Shows |
| ![Film](resources/screenshot-04.jpg) | ![Music](resources/screenshot-05.jpg) |
| A film's page | Music, with the Apple Music add-on |

## Your own menu items

**Settings -> Interface -> Skin -> Configure skin -> Home -> Customise menu** shows Home's bar as it will look, and
changes it: which of Skyline's tabs it has, up to two items of your own beside them, each shown by its name or by an
icon, and the order they're all in. While every tab is in the bar a long name is cut short; two icons fit.

- **The order:** Right on a line reaches its arrows, and OK moves that button along the bar; the bar at the top of the
  page follows. **Put the order back** undoes it all. Search stays first, and Settings and Power last.
- **On or off:** OK on a tab's line hides it or shows it again. Home is always there.
- **What an item opens:** a page of Kodi's, an add-on or any folder in it, a playlist, a channel, a favourite, a
  setting. Rename it, hide it or delete it on the page.
- **Rows:** give an item up to six and it opens them as a page of its own, like Home's. Each row's cards are posters,
  wide or square, or chosen for you.
- **A submenu:** Up on the item opens it in the bar's place, as on Movies and Shows.
- **The power menu:** what the power button opens, too: each entry switched on or off and moved, and up to eight of
  your own (Favorites, a channel, an add-on...).
- **From anywhere in Kodi:** hold OK on a folder or an add-on and choose **Add to Skyline's menu**: as an item, a row,
  a submenu entry or an entry in the power menu. Hold OK on an item in the bar, or on the power button, to change it.

Changes show at once. KodiConnectForSilo keeps the menu, the same one for Kodi 21 and 22, and brings over the menu you
made with the Skin Shortcuts add-on the first time it starts. Skyline no longer uses that add-on: uninstall it unless
another skin needs it.

## Colours

**Settings -> Interface -> Skin -> Colours** (or Skyline's skin settings) offers four colour themes:

- **Silo** (the default): Silo's near-black pages and white focus.
- **Zephyr**: a flatter dark grey with a blue focus, as Arctic Zephyr.
- **Material**: dark indigo pages with a pink focus, and a purple and teal picture behind the pages without artwork.
- **OLED**: true black pages and near-black panels.

## Skin settings

Each setting explains itself in the line under the tab's name when it has focus.

- **Look:** Colours; Recommended add-ons (Up Next, YouTube and more, with what each adds); Use slide animations;
  Clock; Silo screensaver (KodiConnectForSilo's backdrops as Kodi's screensaver, in one press), its
  Clear logo and the delay before it starts; Sharp pictures for 4K menus; Reset Skyline's options.
- **Home:** Customise menu (the bar's tabs, the power menu and your own items, above); **Top 10 rows**, which opens
  KodiConnectForSilo's choice of Home rows to number; Episode pictures on Home (an episode's own picture instead of
  its show's artwork); the TV page's teams, and whether it plays on opening; whether a song you start opens the playing view.
- **Titles:** IMDb, TMDB and Rotten Tomatoes ratings, each shown or hidden everywhere (all on by default);
  Dolby Vision profile on badges (DOLBY VISION 7.6, on by default); Theme music on show pages and its volume; Hide spoilers for
  unwatched episodes (Kodi's own setting, switched through KodiConnectForSilo).
- **Player:** Player style (Showcase or Silo's), the overlay's auto-close, and Rewind a little when unpausing.

## Install

Install it from the **im85288 Kodi add-ons** repository, so Kodi keeps it up to date:

1. Kodi: **Settings -> System -> Add-ons**: turn on **Unknown sources**.
2. **Settings -> File manager -> Add source**: `https://kodi.im85288.uk/`, named, say, `im85288`.
3. **Add-ons -> Install from zip file**: `im85288`, then `repository.im85288.kodi.zip`.
4. **Add-ons -> Install from repository -> im85288 Kodi add-ons**: first **Video add-ons ->
   [KodiConnectForSilo](https://github.com/im85288/KodiConnectForSilo)**, and sign in to Silo with it; then
   **Look and feel -> Skin -> Skyline**.

Switch to it under **Settings -> Interface -> Skin**. Without KodiConnectForSilo, Home asks you to install it.

To try a change before it's released, build a zip and use **Install from zip file** instead:
`git archive --format=zip --prefix=skin.silo.skyline/ -o skin.silo.skyline.zip HEAD`.

## Development

The Silo screens are generated: edit the scripts in `tools/`, not the XML they write. One command rebuilds
everything in the order that works and checks that every `xml/*.xml` parses:

```bash
python3 tools/build_all.py
```

- `build_home.py`: Home (`xml/Home.xml`), the shared card includes (`xml/Includes_SiloCards.xml`), its bar in any order
  (`xml/Includes_SiloBar.xml`), Inter in `xml/Font.xml`, and Home's blocks in `xml/Variables.xml` and `xml/Timers.xml`.
- `build_frame.py`: the frame every other screen shares: menus, dialogs, settings, the top bar.
- `build_info.py`: the detail page (`xml/DialogVideoInfo.xml`).
- `build_library.py`: Browse (`xml/Custom_1191_SiloLibrary.xml`, and its copy 1193 for a collection's or a
  genre's titles).
- `build_browse.py`: Kodi's own library window (`xml/MyVideoNav.xml`), for add-ons' lists.
- `build_search.py`, `build_person.py`, `build_requests.py`: search, person and request browse pages.
- `build_showcase.py`, `build_options.py`, `build_upnext.py`: the player's styles, its Options sheet and Up
  Next's windows.
- `build_tv.py`: Live TV's guide and programme information.
- `build_power.py`: the power menu (`xml/DialogButtonMenu.xml`); KodiConnectForSilo's `powermenu.py` keeps what's in it.
- `build_menu.py`: the Customise menu page (`xml/Custom_1174_SiloMenu.xml`); KodiConnectForSilo's `menu.py` keeps
  the menu and publishes it as Home's properties, and its `barorder.py` moves the bar's buttons.
- `build_colours.py` runs last: it turns the colours a theme changes into the names `colors/defaults.xml`,
  `Zephyr.xml`, `OLED.xml` and `Material.xml` define. `make_theme_page.py` draws Material's page.
- `make_textures.py` draws the masks, focus rings, pills and badges in `media/silo/`; `make_bar_icons.py` the icons an
  item of your own can have.

Kodi reads a `$VAR` in a list's content path only once, when the window opens, so content paths stay `$INFO`;
and it keeps a list item's layout once picked, so marks follow item properties, not layouts. Check changes
with a cold Kodi start, not only `ReloadSkin()`. On a 2 GB SHIELD, measure Kodi's native heap on Home before
adding rows or pictures (`adb shell dumpsys meminfo org.xbmc.kodi`): it is about 240 MB now, and a 4K
Dolby Vision start needs the room.

Skyline began as Estuary from Kodi 21; the few screens not yet redrawn are still Estuary's.

## Licence

Code GPL-2.0-only, as Estuary. Estuary's artwork CC-BY-SA-4.0. Inter (`fonts/`) SIL Open Font Licence 1.1,
see `fonts/inter_license.txt`.
