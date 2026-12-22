/* Torch and deck. Copyright (C) 2026 Michael Longval. SPDX-License-Identifier: GPL-3.0-only */
/* Torch and deck: the rules, shared by the C64 program and the host
   test (test/enginetest.py), which replays web games against it. */
#ifndef ENGINE_H
#define ENGINE_H
typedef unsigned char u8;
typedef unsigned int u16;
#ifdef __CC65__
typedef unsigned long u32;
#else
typedef unsigned int u32;
#endif
/* card = suit*13 + rank-2, suits S C D H as in the web deck */
#define NONE 255
#define RANK(c) ((u8)((c) % 13 + 2))
#define SUIT(c) ((u8)((c) / 13))
enum { MONSTER, WEAPON, POTION, SPELL };
enum { WHET = 35, SMOKE, SHIELD, BOLT, SCOUT = 48, WIND, REST, RISE };
#define MAXHP 20
typedef struct {
  u8 deck[52], ndeck, room[4];
  int hp;
  u8 weapon, slain[26], nslain, wr;      /* wr: kills before the last sharpening */
  u8 hand[2], nhand;
  u8 picks, potion, ran, shield, peek;
  u8 zap;                                /* 0, or 1 + hand slot of the lightning */
  u8 last, over;                         /* over: 0, 1 won, 2 lost */
  int score;
  u8 disc, spells, daily;                /* daily: a dated deal */
  u32 seed;
  u8 hurt, healed, blade, runs;          /* for the ending: damage, healing, kills by weapon */
} State;
/* what just happened, for the message line */
enum { E_NONE, E_START, E_EQUIP, E_HEAL, E_WASTE, E_SLEW, E_FIST, E_KEEP, E_LEAVE, E_RUN,
       E_WHET, E_SMOKE, E_SHIELD, E_BOLT, E_ZAPPED, E_SCOUT, E_WIND, E_REST, E_DROP };
typedef struct { u8 ev, card, n, cut, rose; } Event;
typedef struct { u8 mon, big, wea, best, pot, spl; u16 str, heal; } Count;
extern State S;
extern Event E;
u8 kind(u8 c);
void newgame(u32 seed, u8 spells);
u32 dayseed(u16 y, u8 m, u8 d);
int dayindex(u16 y, u8 m, u8 d);
u8 nroom(void);
u8 limit(void);                          /* rank of the last kill that counts, or 0 */
u8 canweapon(u8 c);
u8 damage(u8 c, u8 weapon);              /* with the shield, if it is up */
u8 canrun(void);
void run(void);
u8 take(u8 i, u8 how);                   /* how: 1 = weapon / keep, 0 = hands / discard */
u8 castable(u8 j);                       /* 0 = yes, else a reason 1..8 */
u8 cast(u8 j);
u8 zap(u8 i);
void drop(u8 j);
void count(Count *k);
u8 deckrate(u32 seed);                   /* 0 kindest tenth .. 9 cruelest; overwrites S */
u8 stronger(u8 c);                       /* monsters left that beat rank c, apart from c */
#endif
