/* Torch and deck. Copyright (C) 2026 Michael Longval. SPDX-License-Identifier: GPL-3.0-only */
#include <string.h>
#include "engine.h"
#include "tables.h"
State S;
Event E;
static u32 ra;

u8 kind(u8 c)
{
  if (c < 26) return MONSTER;
  if (RANK(c) > 10) return SPELL;
  return c < 39 ? WEAPON : POTION;
}
/* mulberry32, then floor(random * m), as in the web game */
static u8 rnd(u8 m)
{
  u32 a, t;
  ra += 0x6D2B79F5UL;
  a = ra;
  t = (a ^ (a >> 15)) * (a | 1);
  t = (t + (t ^ (t >> 7)) * (t | 61)) ^ t;
  t ^= t >> 14;
  return (u8)(((t >> 16) * m + (((t & 0xFFFFUL) * m) >> 16)) >> 16);
}
static void evt(u8 e, u8 c, u8 n) { E.ev = e; E.card = c; E.n = n; E.cut = 0; E.rose = 0; }

static void fill(void)
{
  static u8 i;
  for (i = 0; i < 4; ++i)
    if (S.room[i] == NONE && S.ndeck) {
      S.room[i] = S.deck[0];
      --S.ndeck;
      memmove(S.deck, S.deck + 1, S.ndeck);
    }
}
void newgame(u32 seed, u8 spells)
{
  u8 i, j, c, n = 0;
  memset(&S, 0, sizeof S);
  S.seed = seed; S.spells = spells; S.hp = MAXHP; S.weapon = S.last = NONE;
  memset(S.room, NONE, 4); memset(S.hand, NONE, 2);
  for (c = 0; c < 52; ++c) if (kind(c) != SPELL) S.deck[n++] = c;
  ra = seed;
  for (i = n - 1; i; --i) { j = rnd(i + 1); c = S.deck[i]; S.deck[i] = S.deck[j]; S.deck[j] = c; }
  if (spells) {
    ra = seed ^ 0x9E3779B9UL;
    for (c = 0; c < 52; ++c) if (kind(c) == SPELL) {
      j = rnd(n + 1);
      memmove(S.deck + j + 1, S.deck + j, n - j);
      S.deck[j] = c; ++n;
    }
  }
  S.ndeck = n;
  fill();
  evt(E_START, NONE, 0);
}
/* where the cards lie: weights fitted once, see tools/deckrate.json */
u8 deckrate(u32 seed)
{
  u8 i, c; int n = 0;
  newgame(seed, 0);
  for (i = 0; i < 44; ++i) {
    c = i < 4 ? S.room[i] : S.deck[i - 4];
    n += (int)rateweight[(kind(c) == MONSTER ? 0 : kind(c) == WEAPON ? 44 : 88) + i] * RANK(c);
  }
  for (c = i = 0; i < 9; ++i) if (n >= ratetenth[i]) ++c;
  return c;
}
static u32 h;
static void hc(u8 c) { h = (h ^ c) * 16777619UL; }
static void h2(u8 v) { hc(0x30 + v / 10); hc(0x30 + v % 10); }

int dayindex(u16 y, u8 m, u8 d)          /* days since 2026-12-21 */
{
  static const int cum[12] = {0,31,59,90,120,151,181,212,243,273,304,334};
  int n;
  if (y < 2026 || y > 2099) return -1;
  n = (int)(y - 2026) * 365 + (int)((y - 2025) / 4) + cum[m - 1] + d - 1;
  if (m > 2 && !(y & 3)) ++n;
  return n - 354;
}
u32 dayseed(u16 y, u8 m, u8 d)
{
  int i = dayindex(y, m, d);
  u8 n = i >= 0 && i < NFAIR ? fair[i] : 0;
  h = HASH0;                             /* "torch-and-deck/" already hashed */
  h2(y / 100); h2(y % 100); hc(0x2D); h2(m); hc(0x2D); h2(d);
  if (n) { hc(0x23); if (n > 9) hc(0x30 + n / 10); hc(0x30 + n % 10); }
  return h;
}
u8 nroom(void)
{
  u8 i, n = 0;
  for (i = 0; i < 4; ++i) if (S.room[i] != NONE) ++n;
  return n;
}
u8 limit(void) { return S.nslain > S.wr ? RANK(S.slain[S.nslain - 1]) : 0; }
u8 canweapon(u8 c) { u8 l = limit(); return S.weapon != NONE && (!l || RANK(c) <= l); }
u8 damage(u8 c, u8 weapon)
{
  u8 r = RANK(c), w;
  if (weapon) { w = RANK(S.weapon); r = r > w ? r - w : 0; }
  return S.shield ? r / 2 : r;
}
static void end(u8 won)
{
  u8 i;
  S.over = won ? 1 : 2; S.score = S.hp;
  if (won) {
    if (S.hp == MAXHP && S.last != NONE && kind(S.last) == POTION) S.score += RANK(S.last);
  } else {
    for (i = 0; i < S.ndeck; ++i) if (S.deck[i] < 26) S.score -= RANK(S.deck[i]);
    for (i = 0; i < 4; ++i) if (S.room[i] < 26) S.score -= RANK(S.room[i]);
  }
}
static void newroom(void) { S.picks = S.potion = S.ran = S.peek = 0; fill(); }
static void after(void)
{
  u8 n;
  if (S.hp <= 0) { end(0); return; }
  n = nroom();
  if (!n && !S.ndeck) { end(1); return; }
  if (S.picks >= 3 || !n) newroom();
}
static void unhand(u8 j)
{
  if (!j) S.hand[0] = S.hand[1];
  S.hand[1] = NONE; --S.nhand;
}
u8 take(u8 i, u8 how)
{
  u8 c = S.room[i], k, r, d;
  if (c == NONE || S.over || S.zap) return 0;
  k = kind(c); r = RANK(c);
  if (k == SPELL && how && S.nhand >= 2) return 0;
  S.room[i] = NONE;
  if (k != SPELL) S.last = c;
  if (k == SPELL) {
    if (how) { S.hand[S.nhand++] = c; evt(E_KEEP, c, 0); }
    else { ++S.disc; evt(E_LEAVE, c, 0); }
  } else if (k == WEAPON) {
    if (S.weapon != NONE) S.disc += 1 + S.nslain;
    S.weapon = c; S.nslain = S.wr = 0; evt(E_EQUIP, c, 0);
  } else if (k == POTION) {
    ++S.disc;
    if (S.potion) evt(E_WASTE, c, 0);
    else {
      d = MAXHP - S.hp; if (d > r) d = r;
      S.hp += d; S.healed += d; S.potion = 1; evt(E_HEAL, c, d);
    }
  } else {
    if (how && canweapon(c)) {
      d = damage(c, 1); evt(E_SLEW, c, d);
      if (S.shield) { r = RANK(S.weapon); E.cut = (RANK(c) > r ? RANK(c) - r : 0) - d; }
      S.slain[S.nslain++] = c; ++S.blade;
    } else {
      d = damage(c, 0); evt(E_FIST, c, d); ++S.disc;
      if (S.shield) E.cut = r - d;
    }
    S.shield = 0; S.hp -= d; S.hurt += d;
    if (S.hp <= 0) for (i = 0; i < S.nhand; ++i) if (S.hand[i] == RISE) {
      unhand(i); ++S.disc; S.hp = 1; E.rose = 1; break;
    }
  }
  ++S.picks;
  after();
  return 1;
}
u8 canrun(void) { return !S.over && !S.zap && !S.picks && !S.ran && nroom() == 4; }
static void flee(void)
{
  memcpy(S.deck + S.ndeck, S.room, 4); S.ndeck += 4;
  memset(S.room, NONE, 4); newroom(); S.ran = 1; ++S.runs;
}
void run(void) { if (canrun()) { flee(); evt(E_RUN, NONE, 0); } }

u8 castable(u8 j)
{
  u8 i;
  switch (S.hand[j]) {
  case WHET: return S.weapon != NONE && limit() ? 0 : 1;
  case SMOKE: return !S.picks && nroom() == 4 ? 0 : 2;
  case SHIELD: return S.shield ? 3 : 0;
  case BOLT: for (i = 0; i < 4; ++i) if (S.room[i] < 26) return 0; return 4;
  case SCOUT: return S.peek || !S.ndeck ? 5 : 0;
  case WIND: return S.potion ? 0 : 6;
  case REST: return S.hp < MAXHP ? 0 : 7;
  }
  return 8;
}
u8 cast(u8 j)
{
  u8 c = S.hand[j], d;
  if (j >= S.nhand || S.over || S.zap || castable(j)) return 0;
  if (c == BOLT) { S.zap = j + 1; evt(E_BOLT, c, 0); return 1; }
  unhand(j); ++S.disc;
  switch (c) {
  case WHET: S.wr = S.nslain; evt(E_WHET, c, 0); break;
  case SMOKE: flee(); evt(E_SMOKE, c, 0); break;
  case SHIELD: S.shield = 1; evt(E_SHIELD, c, 0); break;
  case SCOUT: S.peek = 1; evt(E_SCOUT, c, 0); break;
  case WIND: S.potion = 0; evt(E_WIND, c, 0); break;
  default: d = MAXHP - S.hp; if (d > 5) d = 5; S.hp += d; S.healed += d; evt(E_REST, c, d);
  }
  return 1;
}
u8 zap(u8 i)
{
  u8 c = S.room[i];
  if (!S.zap || c >= 26) return 0;
  unhand(S.zap - 1); S.zap = 0; S.disc += 2; S.room[i] = NONE;
  evt(E_ZAPPED, c, 0);
  after();
  return 1;
}
void drop(u8 j) { u8 c = S.hand[j]; if (j < S.nhand && !S.over) { unhand(j); ++S.disc; evt(E_DROP, c, 0); } }

void count(Count *k)
{
  u8 i, c, r;
  memset(k, 0, sizeof *k);
  for (i = 0; i < S.ndeck; ++i) {
    c = S.deck[i]; r = RANK(c);
    switch (kind(c)) {
    case MONSTER: ++k->mon; k->str += r; if (r > 10) ++k->big; break;
    case WEAPON: ++k->wea; if (r > k->best) k->best = r; break;
    case POTION: ++k->pot; k->heal += r; break;
    default: ++k->spl;
    }
  }
}
u8 stronger(u8 c)
{
  u8 i, n = 0, r = RANK(c);
  for (i = 0; i < S.ndeck; ++i) if (S.deck[i] < 26 && RANK(S.deck[i]) > r) ++n;
  for (i = 0; i < 4; ++i) if (S.room[i] < 26 && RANK(S.room[i]) > r) ++n;
  return n;
}
