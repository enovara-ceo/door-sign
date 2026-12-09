# Door Sign: notes for Claude

This folder drives a 64×16 Bluetooth LED strip (the kind set up with the iPixel Color phone app) that hangs on someone's door. The person usually wants a new sign, or a change to one. You cannot see the strip. An `ok` from a command means the strip accepted the upload, not that it looks right, so ask the person what it shows before calling anything done.

## Making a sign

1. Run `python3 doorsign.py list`. The first run builds `.venv` and draws the examples, which takes about a minute. On Windows use `py` in place of `python3`.
2. If `config.json` is missing or has no `"strip"`, ask the person to fully close the iPixel Color app on their phone, then run `python3 doorsign.py setup`.
3. Draw the sign as a function in `my_signs.py` (create the file if it is not there):

   ```python
   from make_signs import *      # Cv, bot, the fonts, the colors, wipe, zoom, ...


   def out_to_lunch():
       frames = []
       for i in range(20):                       # 2 seconds: the robot walks across
           c = Cv()
           bot(c, 4 + i * 2, 4, step=1 + i % 2)
           frames.append(c.im)
       c = Cv()
       c.centered("LUNCH", 1, YELLOW)
       frames += [c.im] * 30                     # hold the word for 3 seconds
       return frames


   SIGNS = {"out_to_lunch": out_to_lunch}
   ```

4. `python3 doorsign.py make out_to_lunch` writes `signs/out_to_lunch.gif`. It fails loudly if a frame is the wrong size or the file would not play back as drawn.
5. `python3 doorsign.py sheet out_to_lunch` writes `.build/out_to_lunch_sheet.png`: up to 64 frames, each labelled with its frame number and time. Read that picture and check the words are legible and inside the frame, nothing is clipped, and the timing reads well.
6. `python3 doorsign.py show out_to_lunch` sends it. Ask the person what the strip shows.

The person can watch every sign animate at `http://127.0.0.1:8765` after running `python3 doorsign.py`. They need to click back into the page to see a new sign appear.

A sign does not have to use the robot toolkit. Any code that produces 64×16 frames can call `save(SIGN_DIR / "name.gif", frames)` from `doorsign`, and any existing GIF or picture goes in with `python3 doorsign.py import FILE [NAME]`.

## What the strip can and cannot do

These were learned on the real hardware.

- **64 wide, 16 tall, 10 frames a second.** A sign is a list of 64×16 RGB Pillow images, one per 100 ms. Repeat an image to hold it; repeated frames are merged in the file and cost nothing.
- **One color table per animation.** The strip draws every frame with the first frame's color table, so a GIF written the usual way shows wrong or missing colors. `save()` in `doorsign.py` writes a single table and verifies the result. Never write a sign's GIF with Pillow directly.
- **Known-good size.** Every sign that is known to work has at most 88 stored frames (changes of picture) and is at most 20 KB. A 169-frame version of one sign was cut down after it looked wrong on the strip; whether the frame count was the cause was never established. Stay near 90 unless the person wants to experiment.
- **Black is off.** Black pixels are unlit LEDs, so signs are drawn on black.
- **One Bluetooth connection.** While a phone's iPixel Color app is connected, the computer cannot reach the strip.
- **No way to read the strip.** Nothing reports what is showing, or the brightness. `config.json` remembers the last sign sent as `current`.
- **Anyone nearby can overwrite it** with the phone app. If the strip then ignores new signs, `python3 doorsign.py reset` erases its saved slots and sends the current sign again. Run `reset` only when the person asks, since it wipes what is stored on the strip.

## The drawing toolkit in make_signs.py

- `Cv()` is one frame. `dot(x, y, color)`, `box(x, y, w, h, color)`, `blit(rows, x, y)` for sprites written as rows of palette letters (`.` is see-through), `text(t, x, y, color, font)`, `centered(t, y, color, font, x0, x1)`. Set `clip` to draw through a window. `c.im` is the image.
- Fonts are capitals, digits and a little punctuation: `BIG` is 14 px tall, `SMALL` is 7, `TINY` is 5. A character that is not in the font's table raises a `KeyError`, so check the table before using punctuation. `width(text, font)` gives the width in pixels; it must be 64 or less, or less than the room you have beside a sprite.
- `bot(cv, x, y, arms=..., look=, blink=, sing=, step=)` draws the robot, 11 px wide and 12 tall. The arm poses are the keys of `ARMS`.
- `door`, `bubble`, `wipe(a, b)`, `zoom(im, cx, cy, z)`, `shimmer(base, band)`, `dim(color, k)` and the sprites `MIC`, `NOTE`, `CARD`, `HAND`, `CLOCK` are there to reuse.
- Colors: `GREEN`, `AMBER`, `YELLOW`, `CYAN`, `RED`, `WHITE`, `K` (black), and the `PAL` letters used in sprites.

House style of the examples: the robot acts the message out for a few seconds, then the words fill the strip and hold for at least three seconds so they can be read from down a hall.

## Rules for this folder

- `config.json` holds the person's strip address and contact details. It is ignored by git, and so are `signs/` and `.build/`. Do not put those details in tracked files or commit them. `python3 doorsign.py make --docs` redraws the README's pictures with placeholder contact details.
- New signs go in `my_signs.py`, not `make_signs.py`, so that pulling updates never conflicts.
- `requirements.txt` pins pypixelcolor because `doorsign.py` replaces one of its private functions (see `RAW`). Read the new version's `commands/send_image.py` before changing the pin.
- After changing `doorsign.py`, run `python3 doorsign.py check`.
- Do not run `off`, `dim` or `reset`, or rebuild the Mac helper, unless the person asks. Rebuilding the helper makes macOS ask for Bluetooth permission again.
- If a send fails, the usual cause is a phone still connected to the strip. Ask the person to close the app; do not retry in a loop.
