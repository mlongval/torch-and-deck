# Torch and deck

A solo dungeon crawl with a deck of cards, for the
**Commodore 64** and the **web browser**. It plays by the
rules of *Scoundrel*, the single player card game by
**Zach Gage and Kurt Bieg** (2011), with a painted picture
for every card.

## Download for the C64

- **[Download the cartridge, torchdeck.crt](https://github.com/mlongval/torch-and-deck/releases/latest/download/torchdeck.crt)**:
  the whole game in one file. This is all most people need.
- [All versions in one zip](https://github.com/mlongval/torch-and-deck/releases/latest):
  cartridge, disks and REU image, with instructions. Take
  the file named `torch-and-deck-c64-...zip`.

## Play it on a C64

`torchdeck.crt` is a 512K Magic Desk cartridge: run it from
the C64 Ultimate's file browser, or in the VICE emulator
with

    x64sc -cartcrt torchdeck.crt

Nothing else is needed. To keep your scores, have
`torchdeck.d64` in drive 8. There are disk and REU versions
too, down to a plain C64 with a 1541: see
[c64/README.md](c64/README.md).

So far it has been tested in VICE only, not on real
hardware. Reports are welcome.

Joystick in port 2, or cursor keys and RETURN. The game
explains itself under "How to play".

## Play it in a browser

**[Play online](https://mlongval.github.io/torch-and-deck/)**,
free and without an account. Your scores stay in your own
browser. Or download this repository and open `index.html`:
there is nothing to build.

## What is in it

- The classic game, and a daily dungeon that is the same
  for everyone that day. The dailies up to the end of 2027
  have been checked: each can be won.
- "Play with spells", our own addition: eight red face
  cards that you can keep and cast.
- Undo, scores, and music for the intro and the endings.

Where the original rules leave room, this version does it
so:

- A weapon may strike a monster equal to its last kill.
- If you fall, the score counts the monsters left in the
  dungeon and in the room.
- Once the dungeon is empty, the leftover room cards are
  faced as further short turns until none remain.

## Folders

- `index.html`, `art/`: the web game. `art/src/` has the
  original paintings.
- `c64/`: the C64 game, in C and assembly (cc65).
- `tools/`: pictures, music, the daily solver, and a small
  server to host the web game yourself with synced scores
  (`python3 tools/build_web.py`, then
  `python3 tools/server.py`). The server has no accounts or
  passwords: keep it on a private network.

## Credits

- Scoundrel, the game: Zach Gage and Kurt Bieg. The classic
  rules are entirely theirs.
- Torch and deck: Michael Longval
  ([mlongval](https://github.com/mlongval)) and Claude
  (Anthropic), who wrote the program and the music.
- Pictures: painted with Google Gemini.

This is an unofficial fan version, not made or approved by
Zach Gage or Kurt Bieg.

## Licence

Copyright (C) 2026 Michael Longval.

Free software under the GNU General Public License,
version 3: see [LICENSE](LICENSE). You may share and change
it, also for money, as long as you pass on the same rights
and the source code. There is no warranty.

The licence covers this program, its texts and its music,
and the pictures as far as rights in AI-made pictures
exist. It does not cover the original Scoundrel.
