# Torch and deck for the C64

One program for every C64. It plays complete on a plain
machine; a REU (256K or more) adds the big card pictures
and a 128-step undo (18 without).

## Files (dist/)

- `torchdeck.prg`  the whole game, 50K, card art inside
- `torchdeck.d64`  the game, with room for the scores
- `torchdeck.d81`  the game and the 52 big pictures
- `torchdeck.reu`  512K REU image with the big pictures
- `torchdeck.crt`  512K Magic Desk cartridge: everything,
  starts at once, no REU needed (`.bin` = the bare ROM)

## Cartridge (easiest on the C64 Ultimate)

Run `torchdeck.crt` from the file browser. Nothing else is
needed. For scores, have a disk image in drive 8
(`torchdeck.d64` will do). With a REU present undo goes
back 128 steps, otherwise 18. src/cart.s copies the program
from banks 1-7 to $0801; banks 8-59 hold one big picture
each, read through $8000 by `cartread`.

## C64 Ultimate, with the REU file

1. In the C64/cartridge settings turn on the RAM
   Expansion Unit (512K or more) and the Command
   Interface.
2. Copy the four files to the top of the USB stick.
3. Mount `torchdeck.d64` in drive A (it keeps the scores),
   then run `torchdeck.prg`.
4. The menu's last line should read "REU: big card
   pictures ready". The game asks the Ultimate to load
   `torchdeck.reu` itself. If it reads "REU found", load
   the image into the REU from the file browser, or use
   the D81 (drive set to 1581): each picture is read once
   and then kept in the REU.
The daily takes its date from the Ultimate's clock.

The Command Interface parts (src/main.c, `uci`) follow the
published library and are NOT tested: VICE has no such
thing.

## In VICE

`dist/play.sh` (REU + D81), `play.sh cart` or `play.sh
plain`, with the VICE flatpak.
Scores are written to the disk image next to it: wait for
the drive light to go out before closing the emulator.

## Plain C64

`LOAD"*",8,1` and `RUN` from the D64: about two minutes on
a stock 1541. No REU needed.

## Keys

Joystick 2, or cursor keys + RETURN; 1-4 pick a card,
R run, U undo, V big picture, M menu, left arrow = back.

## How it is made

- src/engine.c: the rules, a copy of the web game's.
- src/main.c: screens and menus. src/hw.s: text, raster
  split (hires text, multicolour cards), unpacker.
- tools/tables.py: names, texts and the fair-daily table
  from ../index.html, so the dailies equal the web's.
  Run `make` again after changing them there.
- tools/convart.py + pack.py: the paintings, 16 colours
  (`make art PY=...` with pillow and numpy).
- Memory: font $0400, menu lines $0738, program
  $0801-$BFB3 (limit $BFFF), screen $C000, undo $C400,
  scores $CC00, C stack below $D000, torch sprites
  $D000-$D37F, letters and texts to $DFDD under the I/O
  (limit $DFFF), bitmap $E000. The file carries $D000-$DFFF at
  $C000; `coldstart` in hw.s moves it. Cartridge code and
  buffers must stay out of $8000-$9FFF (checkmap.py).
- Painted title: cartridge bank 60, REU bank 4 (behind it
  "TB"). Without them the intro shows the dragon.
- Letters: tools/font.py, drawn for this game.
- Background: dark blue (`BLUE`); black under the banner.
- Cards: border, round corners, value and suit are drawn
  into the pictures. tools/index.py holds the shapes; the
  program adds them to the packed small ones (`small`).
- Intro, how to play, endings and cheat: main.c. Music
  player, torches, shimmering titles: `frame` in hw.s,
  called once a frame. Without cartridge or REU pictures
  the intro shows the small ones at twice their size.

`make test`: random web games replayed through engine.c,
then VICE headless (disk, scores, REU, D81, 128K, NTSC,
joystick, whole games through the menus). The VICE part
(test/emutest.py) needs a small driver module that is not in
this repository.

## Building

Needs cc65, python3, and `c1541` from VICE:
`make CC65=/path/to/cc65/bin C1541=/path/to/c1541`.
The first time, `make art PY=python3` (pillow, numpy).
`make package` puts a zip for sharing in dist/.
