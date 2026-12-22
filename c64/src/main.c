/* Torch and deck. Copyright (C) 2026 Michael Longval. SPDX-License-Identifier: GPL-3.0-only */
/* Torch and deck for the Commodore 64 (and C64 Ultimate).
   One PRG for all machines; a REU adds the big card pictures and a
   longer undo.  Rules: engine.c.  Screen and raster split: hw.s. */
#include <string.h>
#include <stdlib.h>
#include <cbm.h>
#include "engine.h"
#include "tables.h"
#include "index.h"

#define P(a) (*(volatile u8 *)(a))
#define SCREEN ((u8 *)0xC000)
#define COLOR ((u8 *)0xD800)
#define BITMAP ((u8 *)0xE000)
#define UNDORAM ((State *)0xC400)         /* $C400-$CBFF; C stack above */
#define NUNDORAM (0x800 / sizeof(State))
#define NUNDOREU 128
#define JIFFY P(0xA2)

extern u8 split, cx, cy, ink;
extern const u8 rowlo[], rowhi[], art[];
extern u8 font[];
void hwinit(void);
void fontcopy(void);
void __fastcall__ putch(u8 c);
void __fastcall__ unlz(const u8 *src, u8 *dst);
u8 joy(void);
void __fastcall__ reudo(u8 cmd);
void __fastcall__ cartread(u8 bank, u16 offset, u8 *dst, u8 n);
const char *__fastcall__ hot(const char *cold);   /* text under the I/O -> buf */
void __fastcall__ play(u8 tune);
enum { M_NONE, M_INTRO, M_DIED, M_WON };
extern u8 music, flame, glow, ramp, bg;
extern const char *hotend;

/* ink: foreground * 16 + background */
#define BLUE 6
#define I_TEXT 0x10
#define I_DIM 0xF0
#define I_HOT 0x70
#define I_CARD 0x01
#define I_SEL 0x07
enum { UP = 0x91, DOWN = 0x11, LEFT = 0x9D, RIGHT = 0x1D, FIRE = 0x0D, BACK = 0x5F, STOP = 0x03, CHEAT = 0x01 };
enum { FULLBOX = 4, EMPTYBOX = 5, LINE = 6 };

typedef struct { int score; u8 won, spells, y, m, d; } Rec;
#define NHIST 12
typedef struct {
  u8 magic[4];
  u16 played, won, streak, longest;
  int best;
  u8 y, m, d, nhist;
  Rec first[2];                           /* today's first try, per mode */
  Rec hist[NHIST];
  u8 sum;
} Save;
#define sv (*(Save *)0xCC00)               /* below the C stack */

u8 cart;                                  /* started from the Magic Desk cartridge */
u8 cur, reu, dev, saved, inplay, recorded, fake;
u8 shown[4];
static u8 uhead, ucount, umax;
static u8 gy, gm, gd;                     /* date of the running daily */
static u16 noise;
u8 buf[810];
#define opt ((char (*)[41])0x0738)        /* behind the font copy */
static char num[8];

/* ---- text ---- */
static void at(u8 x, u8 y, u8 i) { cx = x; cy = y; ink = i; }
static void pr(const char *s) { while (*s) putch(*s++); }
static void prn(int n) { itoa(n, num, 10); pr(num); }
static void pad(void) { while (cx < 40) putch(' '); }
static void line(u8 y, u8 i, const char *s) { at(0, y, i); pr(s); pad(); }
static void prrank(u8 c)
{
  u8 r = RANK(c);
  if (r > 10) putch("JQKA"[r - 11]); else prn(r);
}
static void prcard(u8 c) { prrank(c); putch(SUIT(c)); }
static void clearrows(u8 y, u8 z) { for (; y <= z; ++y) { at(0, y, I_TEXT); pad(); } }
/* word wrap; clears every row up to and including z */
static void wrap(u8 y, u8 z, u8 i, const char *s)
{
  const char *p; u8 n;
  at(0, y, i);
  while (*s) {
    for (p = s, n = 0; *p && *p != ' '; ++p) ++n;
    if (cx && cx + n + 1 > 40) { pad(); if (++y > z) return; at(0, y, i); }
    else if (cx) putch(' ');
    while (s < p) putch(*s++);
    while (*s == ' ') ++s;
  }
  pad();
  while (++y <= z) { at(0, y, i); pad(); }
}
static void cls(void) { memset(BITMAP, 0, 8000); memset(SCREEN, I_TEXT | bg, 1000); P(0xD020) = bg; }

/* ---- time, keys, sound ---- */
static void frames(u8 n) { u8 t = JIFFY; while ((u8)(JIFFY - t) < n) ++noise; }
static u8 joywas, joyrep, typed;
static const char word[] = "holytoast";
static u8 getkey(void)
{
  u8 k = cbm_k_getin();
  if (k) {
    noise = noise * 5 + P(0xDC04);
    if (k == word[typed]) { if (!word[++typed]) { typed = 0; return CHEAT; } }
    else typed = k == word[0];
  }
  return k == ' ' ? FIRE : k;
}
static u8 key(void)
{
  u8 k, j, t;
  for (;;) {
    ++noise;
    k = getkey();
    if (k) return k;
    j = joy();
    if (j != joywas) { joywas = j; joyrep = JIFFY + 18; frames(1); if (joy() != j) { joywas = 0; continue; } }
    else { t = JIFFY - joyrep; if (!j || (j & 16) || t > 127) continue; joyrep = JIFFY + 7; }
    if (j) noise = noise * 5 + P(0xDC04);
    if (j & 16) return FIRE;
    if (j & 1) return UP;
    if (j & 2) return DOWN;
    if (j & 4) return LEFT;
    if (j & 8) return RIGHT;
  }
}
static u8 poll(void)                      /* a key or the fire button, without waiting */
{
  u8 k = getkey(), j = joy();
  ++noise;
  if (!k && j != joywas) { joywas = j; joyrep = JIFFY + 18; if (j & 16) k = FIRE; }
  return k;
}
static const struct { u8 wave, hi, n; signed char step; } fx[] = {
  {0x11, 40, 2, 0}, {0x81, 30, 8, -3}, {0x21, 20, 10, -1}, {0x11, 20, 10, 3}, {0x41, 25, 8, 5}
};
enum { F_TICK, F_HIT, F_HURT, F_HEAL, F_MAGIC };
static void sfx(u8 i)
{
  u8 h = fx[i].hi, n = fx[i].n;
  if (music) return;
  P(0xD418) = 12; P(0xD405) = 0x09; P(0xD406) = 0x80; P(0xD403) = 8;
  P(0xD404) = fx[i].wave;
  while (n--) { P(0xD401) = h; h += fx[i].step; frames(1); }
  P(0xD404) = fx[i].wave & 0xFE;
}

/* ---- REU ---- */
static void reuxfer(u8 cmd, void *c64, u8 bank, u16 addr, u16 len)
{
  *(u16 *)0xDF02 = (u16)c64; *(u16 *)0xDF04 = addr; P(0xDF06) = bank;
  *(u16 *)0xDF07 = len; P(0xDF09) = 0; P(0xDF0A) = 0;
  reudo(cmd);
}
#define STASH 0x90
#define FETCH 0x91
/* layout: signature 0, filled flags $100, test byte $03F0 of each bank,
   14 pictures a bank from $0400 (none crosses a bank), undo $3C000 */
static void picaddr(u8 c, u8 *bank, u16 *addr)
{
  *bank = c / 14; *addr = 0x400 + (u16)(c % 14) * 4608;
}
static u8 signed_(void) { reuxfer(FETCH, buf, 0, 0, 16); return !memcmp(buf, reusig, 16); }

static u8 findreu(void)
{
  u8 i;
  P(0xDF02) = 0x5A; P(0xDF03) = 0xA5;
  if (P(0xDF02) != 0x5A || P(0xDF03) != 0xA5) return 0;
  for (i = 0; i < 4; ++i) { buf[0] = 0xC0 + i; reuxfer(STASH, buf, i, 0x03F0, 1); }
  for (i = 0; i < 4; ++i) { reuxfer(FETCH, buf, i, 0x03F0, 1); if (buf[0] != 0xC0 + i) return 0; }   /* under 256K */
  return 1;
}

/* ---- Ultimate command interface (clock, REU file) ---- */
#define UCTL P(0xDF1C)
#define UDAT P(0xDF1D)
static u8 uwait(u8 mask, u8 val, u8 equal)
{
  u16 n = 0; u8 t = JIFFY;
  while (((UCTL & mask) == val) != equal) if ((u8)(JIFFY - t) > 240 || ++n == 65535U) return 0;
  return 1;
}
static u8 uci(const u8 *cmd, u8 n)        /* answer in buf, 0-ended; returns its length */
{
  u8 r = 0;
  buf[0] = 0;
  if (UDAT != 0xC9) return 0;
  if (!uwait(0x30, 0, 1)) { UCTL = 4; return 0; }
  while (n--) UDAT = *cmd++;
  UCTL = 1;
  if (!uwait(0x31, 0x20, 1) && !(UCTL & 0x20)) { UCTL = 4; return 0; }
  while ((UCTL & 0x80) && r < 200) buf[r++] = P(0xDF1E);
  buf[r] = 0;
  while (UCTL & 0x40) buf[201] = P(0xDF1F);
  UCTL = 2; uwait(2, 0, 1);
  return r;
}
static u8 clock(void)                     /* date from the Ultimate into sv */
{
  static const u8 cmd[2] = {1, 0x26};
  u8 i, f = 0; u16 v[3];
  if (!uci(cmd, 2)) return 0;
  v[0] = v[1] = v[2] = 0;
  for (i = 0; buf[i] && f < 3; ++i)
    if (buf[i] >= 0x30 && buf[i] <= 0x39) v[f] = v[f] * 10 + buf[i] - 0x30; else if (v[f]) ++f;
  if (v[0] < 2026 || v[0] > 2099 || !v[1] || v[1] > 12 || !v[2] || v[2] > 31) return 0;
  sv.y = v[0] - 2000; sv.m = v[1]; sv.d = v[2];
  return 1;
}
static void ultimateload(void)            /* TORCHDECK.REU straight into the REU */
{
  static const u8 load[10] = {1, 0x21, 0,0,0,0, 0x00,0xB8,0x03,0x00};
  static const u8 shut[2] = {1, 3};
  u8 i, n; const u8 *p = reupaths;
  for (i = 0; i < NPATHS && !signed_(); ++i) {
    n = *p++;
    uci(p, n); p += n;
    uci(load, 10); uci(shut, 2);
  }
}

/* ---- saved scores ---- */
static u8 sum(void) { u8 *p = (u8 *)&sv, n = sizeof sv - 1, s = 0x5A; while (n--) s = s * 3 + *p++; return s; }
static void loadscores(void)
{
  int n = 0;
  if (!cbm_open(2, dev, 2, "torchsave,s,r")) n = cbm_read(2, &sv, sizeof sv);
  cbm_close(2);
  if (n != sizeof sv || memcmp(sv.magic, "td01", 4) || sv.sum != sum()) {
    memset(&sv, 0, sizeof sv); memcpy(sv.magic, "td01", 4);
    sv.y = 26; sv.m = 12; sv.d = 22; sv.best = -999;
  } else saved = 1;
}
static void savescores(void)
{
  sv.sum = sum(); saved = 0;
  if (!cbm_open(15, dev, 15, "s0:torchsave")) {
    if (!cbm_open(2, dev, 2, "0:torchsave,s,w")) saved = cbm_write(2, &sv, sizeof sv) == sizeof sv;
    cbm_close(2);
    if (saved) { buf[0] = 0; cbm_read(15, buf, 2); saved = buf[0] == '0'; }
  }
  cbm_close(15);
}

/* ---- pictures ---- */
static u8 wide(u8 v) { u8 i, o = 0; for (i = 0; i < 4; ++i) { o <<= 2; if (v & 8) o |= 3; v <<= 1; } return o; }
static void stamp(u8 n, u8 y, u8 m)       /* figure n at row y, m = its colour */
{
  const u8 *g = figure + 8 * n; u8 e = y + 8;
  for (; y < e; ++y) { buf[y] |= wide(*g >> 3) & m; buf[72 + y] |= wide(*g << 1 & 15) & m; ++g; }
}
/* card c -> buf: 81 cells, column by column; then the border, the round
   corners, and value and suit in the corner (made by tools/index.py) */
static void small(u8 c)
{
  u8 i, m = c < 26 ? 0x55 : 0xFF; u8 *b;
  unlz(art + ((u16 *)art)[c], buf);
  for (i = 8; i < 64; ++i) { buf[i] |= 0x40; buf[576 + i] |= 1; }
  for (b = buf + 72, i = 7; i; --i, b += 72) { b[0] |= 0x55; b[1] |= 0x55; b[70] |= 0x55; b[71] |= 0x55; }
  for (i = 0; i < 8; ++i) {
    buf[i] |= corner[i]; buf[71 - i] |= corner[i];
    buf[576 + i] |= corner[8 + i]; buf[647 - i] |= corner[8 + i];
  }
  stamp(RANK(c) - 2, 4, m); stamp(13 + SUIT(c), 13, m);
}
static void flat(u8 y, u8 n)              /* n rows; the same blue in either mode */
{
  memset(SCREEN + y * 40, bg << 4 | bg, n * 40); memset(BITMAP + y * 320, 0x55, n * 320);
}
static void band(u8 i, u8 c)              /* picture i of the card band */
{
  u8 y, x = i * 10, n = 0; u8 *b, *s, *k; const u8 *p = buf;
  if (c == NONE) { memset(buf, 0x55, 648); memset(buf + 648, bg << 4, 162); }
  else small(c);
  for (i = 0; i < 9; ++i, ++x) {
    b = BITMAP + 960 + x * 8; s = SCREEN + 120 + x; k = COLOR + 120 + x;
    for (y = 0; y < 9; ++y, ++n) {
      memcpy(b, p, 8); p += 8; b += 320;
      *s = buf[648 + n]; s += 40; *k = buf[729 + n]; k += 40;
    }
  }
}
static void caption(u8 i, u8 c, u8 sel)   /* the name below; black on yellow = chosen */
{
  u8 x = i * 10, k, n, j; const char *p, *q;
  if (c == NONE) p = ""; else p = names[c];
  for (j = 0; j < 2; ++j) {               /* two centred rows, one word each */
    for (q = p, n = 0; *q && *q != ' '; ++q) ++n;
    if (n > 9 && !j && !*q) n = 5;        /* a single long word: hyphen */
    at(x, 12 + j, I_TEXT); k = n < 9 ? (9 - n) / 2 : 0;
    while (k--) putch(' ');
    ink = sel ? I_SEL : I_TEXT;
    for (k = n; k; --k) putch(*p++);
    if (*p == ' ') ++p; else if (*p) putch('-');
    ink = I_TEXT; while (cx < x + 10 && cx < 40) putch(' ');
  }
}
static void drawband(const u8 *c, u8 sel)
{
  u8 i;
  if (shown[0] == 0xFE) flat(3, 9);
  split = 1;
  for (i = 0; i < 4; ++i) {
    if (shown[i] != c[i]) { band(i, c[i]); shown[i] = c[i]; }
    caption(i, c[i], sel == i);
  }
}
/* Pictures and text need different screen modes (split).  So that nobody
   sees one in the mode of the other: change over with the screen off, all
   of it border, and begin a picture area as one flat colour. */
static void wipe(void)
{
  P(0xD011) = 0x2B; frames(2);            /* off from the next frame on */
  flame = glow = split = 0; P(0xD015) = 0; cls(); memset(shown, 0xFE, 4);
  P(0xD011) = 0x3B;
}
static void fresh(void) { play(M_NONE); wipe(); }

/* pictures in the cartridge or the REU: where card c lies, and a piece of it */
static u8 pbank; static u16 paddr;
static u8 locate(u8 c)                    /* 0: not there */
{
  u8 have = 1;
  if (cart) { pbank = 8 + c; paddr = 0; return 1; }
  if (!reu) return 0;
  picaddr(c, &pbank, &paddr); reuxfer(FETCH, &have, 0, 0x100 + c, 1);
  return have == 0xA5;
}
static void get(u16 off, u8 *dst, u8 n)
{
  off += paddr;
  if (cart) cartread(pbank, off, dst, n); else reuxfer(FETCH, dst, pbank, off, n);
}
static void look(u8 c)                    /* the big picture */
{
  u8 y, ok = 0; static char fn[8]; u8 *b;
  if (!locate(c)) {
    line(23, I_DIM, "Fetching the picture...");
    fn[0] = 'p'; fn[1] = '0' + c / 10; fn[2] = '0' + c % 10; fn[3] = 0;
    if (cbm_open(2, dev, 2, fn) || cbm_read(2, buf, 168) != 168) {
      cbm_close(2);
      line(23, I_HOT, reu ? "Not here: needs TORCHDECK.REU or the D81" : "Not on this disk: use the D81");
      frames(90); return;
    }
    ok = 1;
  }
  fresh();
  flat(0, 21); split = 2;
  for (y = 0; y < 63; ++y) {              /* 21 rows of dots, of screen, of colours */
    u8 n = y < 21 ? 168 : 21; u16 o = y < 21 ? y * 168 : 3087 + y * 21;
    b = y < 21 ? BITMAP + 72 + (u16)y * 320 : (y < 42 ? SCREEN + 9 - 840 : COLOR + 9 - 1680) + (u16)y * 40;
    if (!ok) { get(o, b, n); continue; }
    if (y) ok = cbm_read(2, buf, n) == n ? ok : 2;
    if (reu) reuxfer(STASH, buf, pbank, paddr + o, n);
    memcpy(b, buf, n);
  }
  if (ok) { cbm_close(2); if (reu && ok == 1) { y = 0xA5; reuxfer(STASH, &y, 0, 0x100 + c, 1); } }
  at(0, 21, I_HOT); pr(names[c]); putch(' '); prcard(c); pad();
  wrap(22, 23, I_TEXT, hot(descs[c]));
  line(24, I_DIM, "Any key to go back");
  key();
  fresh();
}

/* ---- undo ---- */
static void push(void)
{
  if (reu) reuxfer(STASH, &S, 3, 0xC000 + ((u16)uhead << 7), sizeof S);
  else UNDORAM[uhead] = S;
  if (++uhead == umax) uhead = 0;
  if (ucount < umax) ++ucount;
}
static u8 undo(void)
{
  if (!ucount) return 0;
  --ucount; uhead = uhead ? uhead - 1 : umax - 1;
  if (reu) reuxfer(FETCH, &S, 3, 0xC000 + ((u16)uhead << 7), sizeof S);
  else S = UNDORAM[uhead];
  E.ev = E_NONE;
  return 1;
}

/* ---- the table ---- */
static void prdate(u8 y, u8 m, u8 d)
{
  pr("20"); putch('0' + y / 10); putch('0' + y % 10); putch('-');
  putch('0' + m / 10); putch('0' + m % 10); putch('-'); putch('0' + d / 10); putch('0' + d % 10);
}
static void prkind(u8 c) { pr(kind(c) == MONSTER ? " monster" : kind(c) == WEAPON ? " weapon" : kind(c) == POTION ? " potion" : " spell"); }

static void message(void)
{
  u8 c = E.card, n = E.n;
  at(0, 23, I_DIM);
  switch (E.ev) {
  case E_START: pr("You step into the dungeon."); break;
  case E_EQUIP: pr("You take up the "); prcard(c); pr(". Old gear is gone."); break;
  case E_HEAL: pr("You drink: +"); prn(n); pr(" health."); break;
  case E_WASTE: pr("Second potion this room: wasted."); break;
  case E_SLEW: case E_FIST:
    pr("Killed "); prcard(c); pr(": "); if (n) { pr("you took "); prn(n); pr(" damage."); } else pr("no damage.");
    if (E.rose) pr(" You rise!"); else if (E.cut) pr(" (Shield)");
    break;
  case E_KEEP: pr("The spell is in your hand."); break;
  case E_LEAVE: case E_DROP: pr("You let the spell go."); break;
  case E_RUN: pr("You ran. That room waits at the bottom."); break;
  case E_WHET: pr("Sharpened: strike any monster again."); break;
  case E_SMOKE: pr("Gone in a puff of smoke."); break;
  case E_SHIELD: pr("Shield up: half damage in the next fight."); break;
  case E_BOLT: ink = I_HOT; pr("Lightning: choose a monster. U cancels."); break;
  case E_ZAPPED: pr("Lightning destroys "); pr(names[c]); putch('.'); break;
  case E_SCOUT: pr("You see what lies ahead."); break;
  case E_WIND: pr("Another potion will heal you."); break;
  case E_REST: pr("You rest: +"); prn(n); pr(" health."); break;
  }
  pad();
}
static const char *const whynot[] = {"", "Needs a weapon that has made a kill.", "Only in a full room, before a card.",
  "Your shield is already up.", "No monster in the room.", "Nothing more to see.",
  "No potion drunk in this room yet.", "You are at full health.", "It works by itself when you would die."};

static void status(void)
{
  u8 i, n; Count k;
  at(0, 0, I_DIM);
  if (S.daily) { pr("Daily "); prdate(gy, gm, gd); } else pr("Random deal");
  if (S.spells) pr(" with spells");
  while (cx < 32) putch(' ');
  pr("Deck "); prn(S.ndeck); pad();
  at(0, 1, S.hp <= 6 ? I_HOT : I_TEXT);
  pr("HP "); prn(S.hp); pr("/20 "); while (cx < 9) putch(' ');
  n = S.hp < 0 ? 0 : (u8)S.hp;
  for (i = 0; i < 20; ++i) putch(i < n ? FULLBOX : EMPTYBOX);
  ink = I_TEXT; putch(' ');
  if (S.ndeck) { prn(3 - S.picks); pr(" to take"); } else pr("last room");
  pad();
  at(0, 14, I_TEXT);
  if (S.weapon == NONE) pr("Bare hands. Take a weapon card.");
  else {
    prcard(S.weapon); putch(' '); pr(names[S.weapon]); ink = I_HOT;
    n = limit(); if (n) { pr(" strikes "); prn(n); pr(" or less"); } else pr(" strikes any");
  }
  pad();
  at(0, 15, I_DIM);
  if (S.nslain) { pr("Kills:"); for (i = S.nslain > 8 ? S.nslain - 8 : 0; i < S.nslain; ++i) { putch(' '); prcard(S.slain[i]); } }
  pad();
  at(0, 16, I_DIM);
  if (S.spells) {
    pr("Hand:");
    if (!S.nhand) pr(" no spells yet (you can keep 2)");
    for (i = 0; i < S.nhand; ++i) {
      ink = I_DIM; putch(' '); ink = cur == 4 + i ? I_SEL : I_TEXT;
      putch(cur == 4 + i ? '>' : ' '); pr(names[S.hand[i]]); putch(cur == 4 + i ? '<' : ' ');
    }
    ink = I_DIM;
  }
  pad();
  count(&k);
  at(0, 17, I_TEXT);
  pr("To come: "); prn(k.mon); pr(k.mon == 1 ? " monster" : " monsters");
  if (k.big) { pr(", "); prn(k.big); pr(k.big == 1 ? " is J Q K or A" : " are J Q K or A"); }
  pad();
  at(0, 18, I_TEXT);
  prn(k.wea); pr(" weapons"); if (k.wea) { pr("(to "); prn(k.best); putch(')'); }
  putch(' '); prn(k.pot); pr(" potions"); if (k.pot) { pr("(+"); prn(k.heal); putch(')'); }
  if (S.spells) { putch(' '); prn(k.spl); pr(" spells"); }
  pad();
}
static u8 curcard(void) { return cur < 4 ? S.room[cur] : cur < 6 ? S.hand[cur - 4] : NONE; }

static void title(u8 c) { at(0, 19, I_HOT); pr(names[c]); pr(", "); prcard(c); prkind(c); pad(); }
static void button(u8 n, u8 on, const char *s, const char *no)   /* its key in yellow */
{
  u8 k = cur == n ? I_SEL : on ? I_TEXT : I_DIM;
  ink = k;
  if (on) { putch(' '); if (k != I_SEL) ink = I_HOT; putch(*s++); ink = k; } else s = no;
  pr(s); ink = I_TEXT; putch(' ');
}
static void info(void)
{
  u8 c = curcard(), i, k;
  if (c == NONE) clearrows(19, 22);
  else {
    title(c); wrap(20, 21, I_TEXT, hot(descs[c]));
    at(0, 22, I_TEXT); k = kind(c);
    if (k == MONSTER) {
      pr("Damage: ");
      if (canweapon(c)) { prn(damage(c, 1)); pr(" with weapon, "); prn(damage(c, 0)); pr(" bare-handed"); }
      else { prn(damage(c, 0)); pr(S.weapon == NONE ? " bare-handed" : ", too strong for your weapon"); }
    } else if (k == POTION) {
      if (S.potion) pr("Wasted: one potion a room heals.");
      else { i = MAXHP - S.hp; if (i > RANK(c)) i = RANK(c); pr("Heals "); prn(i); putch('.'); }
    } else if (k == WEAPON) { if (S.weapon != NONE) pr("Replaces your weapon and its kills."); }
    else if (cur > 3) pr(whynot[castable(cur - 4)]);
    pad();
  }
  if (S.peek && (cur > 3 || kind(c) != MONSTER)) {
    at(0, 22, I_HOT); pr("Ahead:"); for (i = 0; i < 4 && i < S.ndeck; ++i) { putch(' '); prcard(S.deck[i]); } pad();
  }
  at(0, 24, I_TEXT);
  button(6, canrun(), "Run away ", " (no run) "); button(7, ucount, "Undo ", " (undo) "); button(8, 1, "Menu ", 0);
  ink = I_DIM; pad();
}
static void draw(void)
{
  drawband(S.room, cur < 4 ? cur : NONE);
  status(); info(); message();
}

/* ---- menus ---- */
static u8 nopt;
static char *o;
static void add(const char *s) { o = opt[nopt++]; strcpy(o, s); }
static void addn(const char *s, u8 n) { strcat(o, s); itoa(n, num, 10); strcat(o, num); }
/* rows y.. ; returns the choice, or 255 for back */
static void sample(u8 i);
static const char *const mainit[] = {"Play a classic game", "Play with spells", "Today's dungeon", "Today's dungeon with spells",
  "How to play", "Scores", "See the intro", "Replay this deal", "Back to the game"};
static u8 choose(const char *const *it, u8 n, u8 y, u8 def)
{
  u8 i = def, j, k;
  for (;;) {
    for (j = 0; j < n; ++j) {
      at(0, y + j, i == j ? I_SEL : I_TEXT); putch(i == j ? '>' : ' '); putch(' ');
      if (it) pr(it[j]); else pr(opt[j]); pad();
    }
    if (it == mainit) sample(i);
    k = key();
    if (k == DOWN || k == RIGHT) i = i + 1 == n ? 0 : i + 1;
    else if (k == UP || k == LEFT) i = i ? i - 1 : n - 1;
    else if (k == FIRE) return i;
    else if (k == BACK || k == STOP) return 255;
    else if (k == CHEAT) return 254;
    else if (k > '0' && k <= '0' + n) return k - '1';
    else continue;
    sfx(F_TICK);
  }
}
static void damagetext(u8 n)
{
  strcat(o, ": take ");
  if (n) { addn("", n); strcat(o, " damage"); } else strcat(o, "no damage");
  if ((int)n >= S.hp) strcat(o, S.nhand && (S.hand[0] == RISE || S.hand[1] == RISE) ? " (you rise)" : " - KILLS YOU");
}
static void act(u8 how)                   /* take the room card under the cursor */
{
  push();
  take(cur, how);
  switch (E.ev) {
  case E_SLEW: case E_FIST: sfx(E.n ? F_HURT : F_HIT); break;
  case E_HEAL: sfx(F_HEAL); break;
  case E_KEEP: sfx(F_MAGIC); break;
  default: sfx(F_TICK);
  }
}
static void actions(void)                 /* menu for the card under the cursor */
{
  u8 c = curcard(), k = kind(c), r, w = 0, n;
  if (c == NONE) return;
  if (S.zap) { if (zap(cur)) sfx(F_MAGIC); return; }
  title(c); clearrows(20, 24); nopt = 0;
  at(0, 20, I_HOT);
  if (cur > 3) {
    n = castable(cur - 4);
    if (n) pr(whynot[n]); else add("Cast it");
    if (n) add("(cannot cast now)");
    add("Drop it");
  } else if (k == MONSTER) {
    w = canweapon(c);
    if (w) {
      add("With weapon"); damagetext(damage(c, 1));
      n = limit();
      if (n == RANK(c)) { pr("Your weapon keeps its limit of "); prn(n); }
      else { pr("Then it strikes only "); prn(RANK(c)); pr(" or less"); r = stronger(c); if (r) { pr(" ("); prn(r); pr(" beat it)"); } }
    } else if (S.weapon != NONE) { pr("Your weapon strikes only "); prn(limit()); pr(" or less"); }
    add("Bare hands"); damagetext(damage(c, 0));
  } else if (k == WEAPON) add("Equip it");
  else if (k == POTION) add(S.potion ? "Discard it (no healing)" : "Drink it");
  else {
    if (S.nhand > 1) { pr("Your hand is full: cast or drop one."); add("(hand is full)"); } else add("Keep it");
    add("Discard it");
  }
  pad();
  add("Look closer"); if (nopt < 4) add("Back");
  r = choose(0, nopt, 21, 0);
  if (r > 4) return;
  if (r == nopt - 1 && nopt < 4) return;
  n = strcmp(opt[r], "Look closer");
  if (!n) { look(c); return; }
  if (nopt == 4 && r == 3) return;
  if (cur > 3) {
    if (r) { push(); drop(cur - 4); }
    else if (!castable(cur - 4)) { push(); cast(cur - 4); sfx(F_MAGIC); if (S.zap) cur = 0; }
  } else if (k == MONSTER) act(w && !r);
  else if (k == SPELL) { if (r || S.nhand < 2) act(!r); }
  else act(0);
}

/* ---- pages ---- */
/* letters twice the size, centred, shimmering in colours r */
static void big(u8 y, u8 r, const char *s)
{
  u8 c, i, v, x = 20 - strlen(s); u8 *b, *g;
  b = BITMAP + (u16)y * 320 + x * 8;
  for (; *s; ++s, b += 16) {
    c = *s; if (c >= 0xC0) c -= 0x80;
    g = font + (u16)c * 8;
    for (i = 0; i < 8; ++i) {
      if (i == 4) b += 312;
      v = wide(g[i] >> 4); b[0] = b[1] = v;
      v = wide(g[i] & 15); b[8] = b[9] = v;
      b += 2;
    }
    b -= 328;
  }
  ramp = r; glow = y + 1;
}
static void howto(void)
{
  static const u8 cards[4] = {12, 34, 47, RISE};
  u8 p = 0, y, k, n; const char *t;
  for (;;) {
    fresh();
    at(0, 0, I_HOT); pr(p == 3 ? "CREDITS" : "HOW TO PLAY"); pr("  "); prn(p + 1); pr("/4"); pad();
    if (!p) drawband(cards, NONE);
    if (p == 3) big(2, 0, "SCOUNDREL");
    t = hot(pages[p]); y = t[0];
    for (k = 0; ; ++k) {
      t = hot(hotend); n = t[0]; if (!n) break;
      wrap(y, y + n - 1, p == 3 && k == 1 ? I_HOT : k & 1 ? I_DIM : I_TEXT, t + 1); y += n;
    }
    line(24, I_DIM, p == 3 ? "RETURN or fire: back" : "RETURN or fire: next page");
    k = key();
    if (k == BACK || k == STOP) break;
    if (k == LEFT || k == UP) { if (p) --p; }
    else if (++p > 3) break;
  }
  fresh();
}

/* ---- intro ---- */
static const u8 pair[16] = {0,5,10,15,0x50,0x55,0x5A,0x5F,0xA0,0xA5,0xAA,0xAF,0xF0,0xF5,0xFA,0xFF};
/* cell n of the 21 x 21 picture, from the cartridge, the REU, or the
   small picture in buf at twice its size */
static void cell(u16 n, u8 from)
{
  u8 y = n / 21, x = n - y * 21, i, v, t[8], s = 0, k = 0; u16 a;
  u8 *b = BITMAP + 72 + (u16)y * 320 + x * 8, *p;
  a = (u16)y * 40 + 9 + x;
  if (from) {
    while ((u8)(P(0xD012) - 205) < 14) ;  /* reading must not delay the split */
    get(n * 8, t, 8); get(3528 + n, &s, 1); get(3969 + n, &k, 1);
  } else if (!x || !y || x > 18 || y > 18) { memset(t, 0x55, 8); s = bg << 4; }
  else {
    --x; --y;
    v = (x >> 1) * 9 + (y >> 1); s = buf[648 + v]; k = buf[729 + v];
    p = buf + (u16)v * 8; if (y & 1) p += 4;
    for (i = 0; i < 8; i += 2) { v = p[i >> 1]; t[i] = t[i + 1] = pair[x & 1 ? v & 15 : v >> 4]; }
  }
  memcpy(b, t, 8); SCREEN[a] = s; COLOR[a] = k;
}
static void centre(u8 y, u8 i, const char *s)
{
  u8 n = (40 - strlen(s)) / 2;
  at(0, y, i); while (n--) putch(' '); pr(s); pad();
}
/* the big picture's place between two torches, a title below; tune > 1:
   an ending.  The torches of the dead burn blue. */
static void stage(u8 tune, const char *t)
{
  static const u8 own[] = {1, 12, 12, 9};
  u8 i, j, dead = tune == M_DIED;
  fresh();
  flat(0, 21); split = 2;
  for (i = 0; i < 8; ++i) {
    j = i & 3;
    P(0xD000 + i * 2) = i < 4 ? 36 : 20; P(0xD001 + i * 2) = 46 + j * 42;
    P(0xD027 + i) = own[j]; SCREEN[0x3F8 + i] = j < 2 ? 0x40 + j : 0x4A + j;
  }
  P(0xD010) = 0xF0; P(0xD025) = dead ? 3 : 7; P(0xD026) = dead ? 14 : 8;
  P(0xD01B) = 0; P(0xD01C) = P(0xD017) = P(0xD01D) = 255;
  flame = 1; P(0xD015) = 255;
  big(22, (tune - 1) << 3, t);
  play(tune);
}
static u8 reveal(u8 c)                    /* card c dissolves in; a key cuts it short */
{
  static const struct { u8 a, c; } way[] = {{5, 131}, {1, 1}, {1, 21}, {13, 77}, {1, 191}};
  static u8 w;
  u8 k = 0, from = locate(c); u16 n = 0, j;
  if (!from) small(c);
  clearrows(21, 21);
  for (j = 0; j < 512 && !k; ++j) {
    if (n < 441) cell(n, from);
    n = (n * way[w].a + way[w].c) & 511;
    if (!(j & 7)) k = poll();
  }
  if (++w == 5) w = 0;
  if (!k) centre(21, I_TEXT, names[c]);
  return k;
}
static u8 hold(u8 n)
{ u8 k = 0, t = JIFFY; while ((u8)(JIFFY - t) < n && !k) k = poll(); return k; }
/* the painted title across the whole screen, unrolled row by row; only
   the cartridge and the REU file have it (behind it stands "TB") */
static void calm(void) { while ((u8)(P(0xD012) - 60) > 90) ; }   /* time for a long read before the split */
static u8 hasbanner(void)
{
  pbank = cart ? 60 : 4; paddr = 0; buf[0] = 0;
  if (cart || reu) get(7600, buf, 2);
  return buf[0] == 0x54 && buf[1] == 0x42;
}
static u8 banner(void)
{
  u8 y, k = 0; u16 o;
  for (y = 0; y < 19 && !k; ++y) {
    o = (u16)y * 40;
    calm(); get(o * 8, BITMAP + 320 + o * 8, 160); calm(); get(o * 8 + 160, BITMAP + 480 + o * 8, 160);
    calm(); get(6840 + o, COLOR + 40 + o, 40); get(6080 + o, SCREEN + 40 + o, 40);
    k = hold(1);
  }
  return k;
}
static u8 intro(void)                     /* until a key; returns it */
{
  u8 k;
  if (hasbanner()) bg = 0;                /* it is painted on black */
  stage(M_INTRO, "");
  P(0xD015) = 0; flame = glow = 0;
  line(24, I_DIM, "             RETURN or fire");
  if (bg) {                           /* no banner here: letters, a dragon and the torches */
    big(22, 0, "TORCH AND DECK"); flame = 1; P(0xD015) = 255;
    line(24, I_DIM, "Based on Scoundrel: Zach Gage, Kurt Bieg");
    k = reveal(25); clearrows(21, 21);
  } else {
    k = banner();
    centre(22, I_TEXT, "Based on Scoundrel:"); centre(23, I_TEXT, "Zach Gage and Kurt Bieg");
    glow = 23;
  }
  if (!k) k = key();
  bg = BLUE; fresh();
  return k;
}
static void row(Rec *r)
{
  if (r->y) { pr("Daily "); prdate(r->y, r->m, r->d); } else pr("Random deal     ");
  pr(r->spells ? " spells " : "        "); pr(r->won ? "Won  " : "Fell "); prn(r->score); pad();
}
static void scores(void)
{
  u8 i;
  fresh();
  line(0, I_HOT, "SCORES");
  at(0, 2, I_TEXT); pr("Games "); prn(sv.played); pr("   Won "); prn(sv.won);
  if (sv.played) { pr("   Best "); prn(sv.best); }
  at(0, 3, I_TEXT); pr("Wins in a row "); prn(sv.streak); pr("   Longest "); prn(sv.longest);
  line(5, I_HOT, "First try at the latest daily");
  for (i = 0; i < 2; ++i) if (sv.first[i].y) { at(0, 6 + i, I_TEXT); row(&sv.first[i]); }
  line(9, I_HOT, "Last games");
  if (!sv.nhist) line(10, I_DIM, "None yet.");
  for (i = 0; i < sv.nhist; ++i) { at(0, 10 + i, I_TEXT); row(&sv.hist[i]); }
  line(23, I_DIM, saved ? "Kept on the disk." : "Not kept: no disk to write to.");
  line(24, I_DIM, "Any key to go back");
  key(); fresh();
}
static void record(void)
{
  Rec r; u8 i;
  if (recorded) return;
  recorded = 1;
  memset(&r, 0, sizeof r);
  r.score = S.score; r.won = S.over == 1; r.spells = S.spells;
  if (S.daily) {
    r.y = gy; r.m = gm; r.d = gd; i = S.spells;
    if (sv.first[i].y != gy || sv.first[i].m != gm || sv.first[i].d != gd) sv.first[i] = r;
  }
  ++sv.played;
  if (r.won) { ++sv.won; if (++sv.streak > sv.longest) sv.longest = sv.streak; } else sv.streak = 0;
  if (r.score > sv.best) sv.best = r.score;
  memmove(sv.hist + 1, sv.hist, (NHIST - 1) * sizeof(Rec)); sv.hist[0] = r;
  if (sv.nhist < NHIST) ++sv.nhist;
  line(12, I_DIM, "Writing the score...");
  savescores();
}
static void start(u32 seed, u8 spells, u8 daily)
{
  newgame(seed, spells); S.daily = daily;
  cur = 0; uhead = ucount = 0; inplay = 1; recorded = fake = 0;
}
static const u8 mdays[] = {31,29,31,30,31,30,31,31,30,31,30,31};
static u8 askdate(void)
{
  u8 f = 2, k, mx; signed char dl;
  if (clock()) return 1;
  clearrows(14, 24);
  line(15, I_HOT, "What is today's date?");
  line(18, I_DIM, "Left/right: field.  Up/down: change.");
  line(19, I_DIM, "RETURN or fire: play.");
  for (;;) {
    at(2, 16, f == 0 ? I_SEL : I_TEXT); pr("20"); prn(sv.y); ink = I_TEXT; putch('-');
    ink = f == 1 ? I_SEL : I_TEXT; putch('0' + sv.m / 10); putch('0' + sv.m % 10); ink = I_TEXT; putch('-');
    ink = f == 2 ? I_SEL : I_TEXT; putch('0' + sv.d / 10); putch('0' + sv.d % 10); ink = I_TEXT; pad();
    k = key(); dl = 0;
    if (k == LEFT) f = f ? f - 1 : 2; else if (k == RIGHT) f = f == 2 ? 0 : f + 1;
    else if (k == UP) dl = 1; else if (k == DOWN) dl = -1;
    else if (k == FIRE) return 1; else if (k == BACK || k == STOP) return 0;
    if (dl) {
      if (!f) { sv.y += dl; if (sv.y < 26) sv.y = 99; if (sv.y > 99) sv.y = 26; }
      else if (f == 1) { sv.m += dl; if (!sv.m) sv.m = 12; if (sv.m > 12) sv.m = 1; }
      else sv.d += dl;
    }
    mx = sv.m == 2 && (sv.y & 3) ? 28 : mdays[sv.m - 1];
    if (!sv.d) sv.d = mx; if (sv.d > mx) sv.d = f == 2 ? 1 : mx;
  }
}
static u8 sure(void)
{
  static const char *const it[] = {"Keep playing", "Give up this game"};
  if (!inplay || S.over || !ucount) return 1;
  clearrows(14, 24); line(16, I_HOT, "A game is under way.");
  return choose(it, 2, 18, 0) == 1;
}
static u32 random(void) { return ((u32)noise << 16) ^ ((u32)P(0xDC04) << 8) ^ P(0xDC05) ^ ((u32)P(0xD012) << 24) ^ ((u32)JIFFY << 12) ^ S.seed * 5; }
static void cheat(void);
/* the cards over main menu line i: a new hand for each kind of game, with a
   spell on the right if it has them; the room for the lines about this game */
static u8 sampled;
static void sample(u8 i)
{
  static const u8 from[4] = {0, 26, 39, 13}, n[4] = {13, 9, 9, 13};
  static u8 c[4]; u8 j;
  if (i == sampled) return;
  sampled = i;
  if (i > 3) { if (inplay) drawband(S.room, NONE); return; }
  for (j = 0; j < 4; ++j) c[j] = from[j] + (u8)random() % n[j];
  if (i & 1) { j = (u8)random() & 7; c[3] = j < 4 ? WHET + j : SCOUT - 4 + j; }
  drawband(c, NONE);
}
static void mainmenu(void)
{
  u8 r = 0, sp; u32 seed;
  for (;;) {
    if (!inplay) { line(0, I_HOT, "TORCH AND DECK"); clearrows(1, 2); }
    sampled = NONE;
    clearrows(14, 24);
    at(0, 24, I_DIM);
    if (!cart) pr(!reu ? "No REU: everything but the big pictures" : signed_() ? "REU: big card pictures ready" : "REU found"); pad();
    r = choose(mainit, inplay ? 9 : 7, 15, inplay ? 8 : 0);
    if (r == 255) { if (inplay) return; r = 0; continue; }
    if (r == 254) { cheat(); if (S.over) return; continue; }
    if (r == 8) return;
    if (r == 6) { if (intro() == CHEAT) { cheat(); if (S.over) return; } continue; }
    if (r == 4) { howto(); continue; }
    if (r == 5) { scores(); continue; }
    if (!sure()) continue;
    if (r == 7) { seed = S.seed; start(seed, S.spells, S.daily); return; }
    sp = r & 1;
    if (r > 1) {
      if (!askdate()) continue;
      gy = sv.y; gm = sv.m; gd = sv.d;
      start(dayseed(2000 + gy, gm, gd), sp, 1);
    } else start(random(), sp, 0);
    return;
  }
}
static u8 there(u8 c) { return c < 4 ? S.room[c] != NONE : c < 6 ? c - 4 < S.nhand : 1; }
static u8 firstcard(void) { u8 i; for (i = 0; i < 4; ++i) if (S.room[i] != NONE) return i; return 8; }
/* ---- the endings ---- */
static u8 topcard(const u8 *flag, u8 want)   /* strongest monster so marked */
{
  u8 r, c;
  for (r = 13; r--; ) for (c = r; c < 26; c += 13) if (flag[c] == want) return c;
  return NONE;
}
static const char *const words[] = {"kind", "kind", "fair", "fair", "tricky", "tricky", "hard", "hard", "harsh", "cruel"};
static void ending(void)
{
  u8 won = S.over == 1, i, c, beat = 26, rate, note, pics[4], left[26]; int d; const char *t;
  memset(left, 0, 26);
  for (i = 0; i < S.ndeck; ++i) { c = S.deck[i]; if (c < 26) { left[c] = 1; --beat; } }
  for (i = 0; i < 4; ++i) { c = S.room[i]; if (c < 26) { left[c] = 1; --beat; } }
  if (!won && S.last < 26) { left[S.last] = 2; --beat; }
  memcpy(buf, &S, sizeof S); rate = deckrate(S.seed); memcpy(&S, buf, sizeof S);
  if (won) { pics[0] = S.weapon; pics[1] = 25; pics[2] = 12; pics[3] = S.last; }
  else { pics[0] = S.last; pics[1] = S.weapon; pics[2] = topcard(left, 0); pics[3] = topcard(left, 1); }
  t = won ? "YOU WON!" : "YOU DIED";
  stage(won ? M_WON : M_DIED, t);         /* first the picture: the phoenix, or the killer */
  if (!reveal(won ? RISE : S.last)) { centre(24, I_DIM, "RETURN or fire"); key(); }
  wipe();
  drawband(pics, NONE);
  big(0, won ? 16 : 8, t);
  line(14, I_DIM, won ? " Weapon    Beaten    Beaten   Last card" : " Killer    Weapon   Best kill  Waiting");
  at(0, 15, I_TEXT); pr("Beat "); prn(beat); pr(" of 26 monsters, "); prn(S.blade); pr(" by weapon"); pad();
  at(0, 16, I_TEXT); pr("Lost "); prn(S.hurt); pr(" health, healed "); prn(S.healed); pr(", ran "); prn(S.runs); putch('x'); pad();
  at(0, 17, I_TEXT); pr("Score "); prn(S.score); pr(": "); prn(S.hp); pr(" health");
  d = S.score - S.hp;
  if (d) { pr(won ? " + " : " - "); prn(won ? d : -d); pr(won ? " last potion" : " monsters"); }
  pad();
  at(0, 18, I_HOT); pr("Deck: "); pr(words[rate]);
  if (rate) { pr(", worse than "); prn(rate); pr(" in 10"); } pad();
  i = (int)S.hp <= 3;
  if (won) note = S.score >= 15 ? N_WBIG : i ? N_WHAIR : rate > 7 ? N_WCRUEL : N_WDAY;
  else {
    d = S.daily ? dayindex(2000 + gy, gm, gd) : -1;
    note = beat > 21 ? N_NEAR : d >= 0 && d < NFAIR ? N_DAILY : !S.blade ? N_BARE : !S.runs ? N_NORUN
      : rate > 7 ? N_CRUEL : beat > 12 ? N_HALF : S.healed < 10 ? N_THIRST : N_AGAIN;
  }
  wrap(19, 20, I_TEXT, hot(notes[note]));
}
static void gameover(void)
{
  static const char *const it[] = {"Try this deal again", "New deal, same rules", "Undo the last move", "Main menu"};
  u8 r;
  wipe();                                 /* the disk holds up the split: plain text while it writes */
  if (!fake) record();
  ending();
  do r = choose(it, 4, 21, 0); while (r > 4);
  fresh();
  if (!r) { start(S.seed, S.spells, S.daily); return; }
  if (r == 1) { start(random(), S.spells, 0); return; }
  if (r == 2) { undo(); fake = 0; cur = firstcard(); return; }
  inplay = 0; mainmenu();
}
static void cheat(void)                   /* the developer's door: see the endings */
{
  static const char *const it[] = {"See the victory", "See the defeat", "Back"};
  u8 r, i, c = 25;
  if (!inplay || S.over) start(random(), 0, 0);
  fresh();
  line(0, I_HOT, "DEVELOPER"); line(2, I_TEXT, "Not kept in the scores. Undo afterwards"); line(3, I_TEXT, "brings your game back.");
  r = choose(it, 3, 6, 0);
  fresh();
  if (r > 1) return;
  push(); fake = 1; S.zap = 0;
  if (!r) {
    S.ndeck = 0; memset(S.room, NONE, 4); S.over = 1; S.last = 44;
    if (S.weapon == NONE) S.weapon = 33;
    if (S.hp < 12) S.hp = 12;
    S.score = S.hp == MAXHP ? MAXHP + 7 : S.hp;
    if (S.blade < 17) { S.blade = 17; S.hurt = 48; S.healed = 40; }
  } else {
    for (i = 0; i < 4; ++i) if (S.room[i] < 26) { c = S.room[i]; S.room[i] = NONE; break; }
    if (i == 4) for (i = 0; i < S.ndeck; ++i) if (S.deck[i] < 26) { c = S.deck[i]; S.deck[i] = S.deck[--S.ndeck]; break; }
    S.last = c; S.hurt += S.hp + 3; S.hp = -3; S.over = 2; S.score = -3;
    for (i = 0; i < S.ndeck; ++i) if (S.deck[i] < 26) S.score -= RANK(S.deck[i]);
    for (i = 0; i < 4; ++i) if (S.room[i] < 26) S.score -= RANK(S.room[i]);
  }
}
void main(void)
{
  u8 k, i = 0, moved = 0;
  dev = P(0xBA); if (dev < 8 || dev > 30) dev = 8;
  if (!memcmp((u8 *)0x02A7, cartsig, 4)) { cart = 1; P(0x02A7) = 0; }
  bg = BLUE; fontcopy();
  hwinit(); fresh();
  line(0, I_HOT, "TORCH AND DECK"); line(2, I_DIM, "Lighting the torch...");
  reu = findreu(); umax = reu ? NUNDOREU : NUNDORAM;
  if (reu && !cart && !signed_()) {
    if (UDAT == 0xC9) ultimateload();
    if (!signed_() && memcmp(buf, reusig2, 16)) { memset(buf, 0, 64); reuxfer(STASH, buf, 0, 0x100, 64); reuxfer(STASH, (void *)reusig2, 0, 0, 16); }
  }
  loadscores();
  if (intro() == CHEAT) cheat();
  if (!S.over) mainmenu();
  for (;;) {
    if (S.over) { gameover(); continue; }
    if (!there(cur)) cur = firstcard();
    if (moved) {                          /* only the cursor: leave the rest alone */
      if (i < 4) caption(i, S.room[i], 0);
      if (cur < 4) caption(cur, S.room[cur], 1);
      if (i == 4 || i == 5 || cur == 4 || cur == 5) status();
      info();
    } else draw();
    k = key();
    i = cur; moved = 0;
    if (k == CHEAT) { cheat(); continue; }
    if (k == RIGHT || k == LEFT) {
      moved = 1;
      do {
        if (cur < 4) cur = k == RIGHT ? (cur + 1) & 3 : (cur - 1) & 3;
        else if (cur < 6) cur ^= 1;
        else if (k == RIGHT) cur = cur == 8 ? 6 : cur + 1; else cur = cur == 6 ? 8 : cur - 1;
      } while (!there(cur));
    } else if (k == DOWN) { moved = 1; cur = cur < 4 ? (S.nhand && !S.zap ? 4 : 6) : 6; }
    else if (k == UP) { moved = 1; if (cur > 5 && S.nhand && !S.zap) cur = 4; else if (cur > 3) cur = firstcard(); }
    else if (k >= '1' && k <= '4') { if (S.room[k - '1'] != NONE) { cur = k - '1'; if (i == cur) actions(); else moved = 1; } }
    else if (k == 'r' || (k == FIRE && cur == 6)) { if (canrun()) { push(); run(); sfx(F_HIT); } }
    else if (k == 'u' || (k == FIRE && cur == 7)) { if (undo()) sfx(F_TICK); }
    else if (k == 'm' || k == STOP || (k == FIRE && cur == 8)) { mainmenu(); if (cur > 5) cur = 0; }
    else if (k == 'v') { if (curcard() != NONE) look(curcard()); }
    else if (k == FIRE) actions();
    if (i != cur) sfx(F_TICK);
  }
}
