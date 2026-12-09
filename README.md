# Door Sign

Animated signs for the small 64×16 LED strips that use the iPixel Color app. Pick a sign in your browser and it is on your door about ten seconds later. Make new ones by describing them to Claude.

![Come On In](docs/come_on_in.gif)
![In A Meeting](docs/in_a_meeting.gif)
![On Air](docs/on_air.gif)
![Be Right Back](docs/be_right_back.gif)
![Gone For The Day](docs/gone_for_day.gif)

## What you need

- **The strip.** A 64 by 16 pixel LED strip that is set up with the iPixel Color phone app. In a Bluetooth list it shows up as `LED_BLE_` followed by letters and numbers.
- **A computer with Bluetooth.** Door Sign was built and is used every day on a Mac. Windows and Linux run the same code and the same Bluetooth library, but nobody has tried them yet. If you do, please open an issue and say how it went.
- **Python 3.10 or newer.** On a Mac, get it from [python.org](https://www.python.org/downloads/) or run `brew install python@3.12`.

## Start

```
git clone https://github.com/enovara-ceo/door-sign.git
cd door-sign
python3 doorsign.py
```

On Windows, type `py doorsign.py` instead. No git? Use the green **Code** button on GitHub, choose **Download ZIP**, unzip it, and run the last line inside that folder.

The first run takes about a minute. It installs what it needs into a `.venv` folder inside `door-sign`, draws the example signs, and opens a page in your browser at `http://127.0.0.1:8765`. Then:

1. Fully close the iPixel Color app on your phone. The strip talks to one device at a time.
2. Press **Find my strip** and choose yours. Your computer may ask to allow Bluetooth the first time.
3. Press **Put on the door** under any sign.

Leave the Terminal window open while you use the page. Press Ctrl-C there to stop it.

## Make your own signs

### With Claude Code

```
cd door-sign
claude
```

Then say what you want, for example:

> Make a sign that says OUT TO LUNCH. The robot should walk in carrying a sandwich.

Claude reads `CLAUDE.md` in this folder, draws the sign in a file called `my_signs.py`, checks its own frames, and sends the sign to your strip. It cannot see your strip, so it will ask you how it looks. Tell it what to change.

### With Claude in the browser or the app

On the Door Sign page, go to **Add your own** and press **Copy the prompt**. Paste it into Claude, fill in what the sign should show, and download the GIF Claude gives you. Drop that GIF onto the box on the Door Sign page.

### With any GIF or picture

Drop it onto the box on the page, or run `python3 doorsign.py import cat.gif`. Any size works. It is fitted to 64 by 16 pixels, so wide, simple, bright pictures look best.

## Make the examples yours

Gone For The Day ends with a contact card. Until you set yours, it shows a placeholder. Open `config.json` in the `door-sign` folder (it appears once you have chosen a strip) and add:

```json
"away_email": ["YOUR.NAME@", "EXAMPLE.COM"],
"away_phone": "555.0100"
```

Use capital letters, and split the email into two lines that each fit the strip. Then run `python3 doorsign.py make gone_for_day`. If a line is too long, the command says so.

`config.json` holds your strip's address and these details. It stays on your computer: git is told to ignore it. Other things you can set there:

| Setting | What it does |
|---|---|
| `rotate` | `true` if the strip hangs upside down. The page has a checkbox for this. |
| `order` | A list of sign names to show first, in that order. |

## Menu bar helper for Mac

A small signpost in the menu bar that switches signs without opening the page. On the Door Sign page, press **Install the helper**, or run `./mac/build_app.sh`. It needs Apple's command line tools; if they are missing, run `xcode-select --install` first. macOS asks to allow Bluetooth the first time the helper sends a sign.

Rebuild the helper if you move the `door-sign` folder, because it remembers where the folder is.

## Commands

Everything the page does is also a command. On a Mac or Linux, `./sign` is a shortcut for `python3 doorsign.py`.

```
python3 doorsign.py                    open the page
python3 doorsign.py setup              find your strip and remember it
python3 doorsign.py list               sign names
python3 doorsign.py show meeting       put a sign on the strip (part of a name is enough)
python3 doorsign.py off                turn the strip off
python3 doorsign.py dim 40             brightness, 0 to 100
python3 doorsign.py rotate on          the strip hangs upside down
python3 doorsign.py reset              erase what is saved on the strip
python3 doorsign.py make               redraw the drawn signs
python3 doorsign.py import cat.gif     turn any GIF or picture into a sign
python3 doorsign.py sheet on_air       lay a sign's frames out in one picture
python3 doorsign.py check              self-test; needs no strip
```

## When something is off

| What you see | What to do |
|---|---|
| "Could not reach the strip" | Check the strip has power and is within a few feet. Fully close the iPixel Color app on every phone that has used the strip. Then try again. |
| The strip shows something else and will not change | Someone's phone put it there. Press **Erase the strip's memory** on the page, or run `python3 doorsign.py reset`. Your signs stay on your computer and the current one is sent again. |
| The sign is upside down | Tick **My strip hangs upside down** on the page, then send the sign again. |
| A GIF from somewhere else shows wrong colors or missing parts | Add it through Door Sign (the box on the page, or `import`) instead of sending it another way. Door Sign rewrites it in the form the strip can show. |
| No strip is found | Same checks as the first row. On a Mac, also look in System Settings, Privacy & Security, Bluetooth and make sure Terminal is allowed. |

The strip accepts whichever device connects to it, so anyone nearby with the phone app can change it. The second row above is the fix.

## How it works

- Bluetooth goes through [pypixelcolor](https://github.com/lucagoc/pypixelcolor) by lucagoc (MIT license), which speaks the strip's language.
- This strip only reads the first color table in a GIF. Most tools write one per frame, which makes later frames show wrong colors. Door Sign writes every sign with a single table for the whole animation and checks the file after saving.
- Every switch uploads the animation again. Asking the strip to replay a saved one is accepted but does not change what it shows.
- The page is served from your own computer and only your own computer can reach it.

## License

MIT. See `LICENSE`.
