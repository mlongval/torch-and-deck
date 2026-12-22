/* replays the log written by weblog.js; every state must match */
#include <stdio.h>
#include <string.h>
#include "engine.h"
int main(void)
{
  char line[2000], want[1500], got[1500]; unsigned seed; int a, b, c, n = 0, games = 0;
  while (fgets(line, sizeof line, stdin)) {
    line[strcspn(line, "\n")] = 0;
    if (line[0] == 'N') { sscanf(line, "N %u %d", &seed, &a); newgame(seed, a); games++; }
    else if (line[0] == 'D') { sscanf(line, "D %d-%d-%d %u", &a, &b, &c, &seed); if (dayseed(a, b, c) != seed) { printf("day %s got %u\n", line, dayseed(a,b,c)); return 1; } n++; continue; }
    else if (line[0] == 'Q') { sscanf(line, "Q %u %d", &seed, &a); b = deckrate(seed); if (a != b) { printf("%s: C64 rates it %d\n", line, b); return 1; } n++; continue; }
    else if (line[0] == 'T') { sscanf(line, "T %d %d", &a, &b); take(a, b); }
    else if (line[0] == 'R') run();
    else if (line[0] == 'H') { sscanf(line, "H %d", &a); S.hp = a; }
    else if (line[0] == 'C') { sscanf(line, "C %d", &a); cast(a); }
    else if (line[0] == 'Z') { sscanf(line, "Z %d", &a); zap(a); }
    else if (line[0] == 'X') { sscanf(line, "X %d", &a); drop(a); }
    else if (line[0] == '=' || line[0] == '~') {   /* ~ : from the emulator, no castable flags */
      char *p = got; int i; strcpy(want, line + 2);
      p += sprintf(p, "%d %d %d %d %d %d %d %d %d %d %d|", S.hp, S.picks, !!S.potion, !!S.ran, !!S.shield, !!S.peek, S.zap, S.wr, S.disc, S.over, S.over ? S.score : 0);
      for (i = 0; i < 4; i++) p += sprintf(p, "%d,", S.room[i]);
      p += sprintf(p, "|%d|", S.weapon);
      for (i = 0; i < S.nslain; i++) p += sprintf(p, "%d,", S.slain[i]);
      p += sprintf(p, "|"); for (i = 0; i < S.nhand; i++) p += line[0] == '~' ? sprintf(p, "%d,", S.hand[i]) : sprintf(p, "%d:%d,", S.hand[i], !castable(i));
      p += sprintf(p, "|"); for (i = 0; i < S.ndeck; i++) p += sprintf(p, "%d,", S.deck[i]);
      p += sprintf(p, "|%d %d %d %d", S.hurt, S.healed, S.blade, S.runs);
      n++; if (strcmp(want, got)) { printf("MISMATCH game %d\nwant %s\ngot  %s\n", games, want, got); return 1; }
    }
  }
  printf("rules match the web game: %d games, %d states and dates\n", games, n); return 0;
}
