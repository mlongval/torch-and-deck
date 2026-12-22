# Torch and deck — picture list for Gemini

What this is: 44 pictures for a one-player dungeon card
game played in the browser (rules of "Scoundrel"). Each
card of a 44-card deck shows one picture in its middle:
26 monsters, 9 weapons, 9 potions. Cards are small on a
phone (about 90-150 px wide), so every picture must read
as a clear silhouette at a glance.

The idea: an old, hand-made dungeon storybook. Ink and
woodcut lines, flat muted colours, ivory paper. Spooky
and fun, never gory. All 44 must look like one set.

How to use with Gemini (one picture per message works
best):
1. Send the first prompt (Sewer rat). Regenerate until
   you like the style.
2. For every next picture, attach that first approved
   picture and start the message with: "Match the style,
   line weight, palette and background of the attached
   image exactly." then paste the prompt.
3. Save each picture under the file name given, into
   ~/Projects/Scoundrel/art/ (PNG or JPEG, 1024 x 1024).
   Claude then shrinks them to 512 px WebP and puts them
   on the cards.

Colour note: types and strengths must differ by shape
and size, never by colour alone, so colour-blind players
(blue vs yellow, red vs green) can tell them apart.

## Style block (part of every prompt)

Style for every image: a dark-fantasy storybook illustration
in bold ink line-work with flat colour and light cross-
hatching, like a hand-printed woodcut tinted with
watercolour. One subject only, centred, seen whole, filling
about 80% of the frame, with a strong, readable silhouette
that still reads when shrunk to 120 pixels wide. Background:
plain flat warm ivory (#F4EFE3), no scenery, no floor, no
frame, no border, no card outline, no text, no letters, no
numbers, no watermark. Light from the upper left, a soft
shadow under the subject. Square 1:1, 1024 x 1024 pixels.
Limited palette: deep charcoal ink, bone white, rust brown,
steel blue, and one accent colour per subject. Menacing but
not gory: no blood, no wounds. Original designs only, not
based on any existing game, film or book character.

## Monsters: Beast (clubs)

### 2♣ Sewer rat — `monster-C-02.png`

In-game text: Small, quick and hungry. Barely a fight.

Prompt:

Subject: a scrawny sewer rat with a long bald tail, crouched
and squeaking, yellow teeth bared. Power 2 of 14: weak; the
higher the power, the bigger and more fearsome it should
look.

### 3♣ Cave bat — `monster-C-03.png`

In-game text: It finds you in the dark before you find it.

Prompt:

Subject: a leathery cave bat, wings spread wide, tiny fangs,
ears pricked. Power 3 of 14: weak; the higher the power, the
bigger and more fearsome it should look.

### 4♣ Cave spider — `monster-C-04.png`

In-game text: Eight legs, eight eyes, one bad idea.

Prompt:

Subject: a fat cave spider the size of a dog, hairy legs
splayed, cluster of shiny eyes. Power 4 of 14: weak; the
higher the power, the bigger and more fearsome it should
look.

### 5♣ Giant centipede — `monster-C-05.png`

In-game text: A hundred legs scratching on the stone.

Prompt:

Subject: a giant centipede rearing up in an S-curve,
armoured segments, venom pincers. Power 5 of 14: weak; the
higher the power, the bigger and more fearsome it should
look.

### 6♣ Bog toad — `monster-C-06.png`

In-game text: Its tongue is faster than your sword arm.

Prompt:

Subject: a huge warty bog toad, mouth half open, long sticky
tongue curling out. Power 6 of 14: dangerous; the higher the
power, the bigger and more fearsome it should look.

### 7♣ Dire wolf — `monster-C-07.png`

In-game text: Grey, gaunt and never alone for long.

Prompt:

Subject: a gaunt dire wolf, hackles raised, head low,
snarling, ribs showing under grey fur. Power 7 of 14:
dangerous; the higher the power, the bigger and more
fearsome it should look.

### 8♣ Cave bear — `monster-C-08.png`

In-game text: Woken from a long sleep, and furious.

Prompt:

Subject: a massive cave bear standing on its hind legs,
claws out, roaring. Power 8 of 14: dangerous; the higher the
power, the bigger and more fearsome it should look.

### 9♣ Basilisk — `monster-C-09.png`

In-game text: Do not meet its eyes.

Prompt:

Subject: a low, spiny basilisk lizard with a crown-like
crest and glowing pale eyes. Power 9 of 14: dangerous; the
higher the power, the bigger and more fearsome it should
look.

### 10♣ Stone troll — `monster-C-10.png`

In-game text: Hide like granite, temper like a landslide.

Prompt:

Subject: a hulking stone troll with moss on its shoulders,
dragging a club, small mean eyes. Power 10 of 14: dangerous;
the higher the power, the bigger and more fearsome it should
look.

### J♣ Manticore — `monster-C-11.png`

In-game text: Lion's body, scorpion's tail, no mercy.

Prompt:

Subject: a manticore: lion body, bat wings folded, scorpion
tail arched over its back. Power 11 of 14: deadly; the
higher the power, the bigger and more fearsome it should
look.

### Q♣ Hydra — `monster-C-12.png`

In-game text: Cut one head off and think again.

Prompt:

Subject: a three-headed hydra rising from a dark pool, necks
twisting, each head hissing. Power 12 of 14: deadly; the
higher the power, the bigger and more fearsome it should
look.

### K♣ Wyvern — `monster-C-13.png`

In-game text: It rules the high caverns from the air.

Prompt:

Subject: a wyvern with two legs and great ragged wings, mid-
swoop, barbed tail. Power 13 of 14: deadly; the higher the
power, the bigger and more fearsome it should look.

### A♣ Elder dragon — `monster-C-14.png`

In-game text: The oldest thing in the dungeon. The last thing you see.

Prompt:

Subject: an ancient horned dragon coiled around itself,
scales like armour plates, smoke curling from its nostrils.
Power 14 of 14: deadly; the higher the power, the bigger and
more fearsome it should look.

## Monsters: Undead and dark folk (spades)

### 2♠ Rolling skull — `monster-S-02.png`

In-game text: A grinning skull that will not stay still.

Prompt:

Subject: a cracked human skull with a faint ghostly glow in
its eye sockets, rolling on its side. Power 2 of 14: weak;
the higher the power, the bigger and more fearsome it should
look.

### 3♠ Crawling hand — `monster-S-03.png`

In-game text: It drags itself toward the warmth of the living.

Prompt:

Subject: a severed skeletal hand crawling on its fingertips,
scraps of old sleeve at the wrist. Power 3 of 14: weak; the
higher the power, the bigger and more fearsome it should
look.

### 4♠ Goblin thief — `monster-S-04.png`

In-game text: Sharp knife, sharper grin.

Prompt:

Subject: a hunched goblin thief in a ragged hood, clutching
a small knife and a stolen coin purse. Power 4 of 14: weak;
the higher the power, the bigger and more fearsome it should
look.

### 5♠ Skeleton guard — `monster-S-05.png`

In-game text: Still on duty after five hundred years.

Prompt:

Subject: a skeleton soldier with a dented round shield and a
rusted helmet, standing guard. Power 5 of 14: weak; the
higher the power, the bigger and more fearsome it should
look.

### 6♠ Zombie miner — `monster-S-06.png`

In-game text: He never left the mine. He never will.

Prompt:

Subject: a shambling zombie miner with a broken pickaxe and
a dead lantern on his belt. Power 6 of 14: dangerous; the
higher the power, the bigger and more fearsome it should
look.

### 7♠ Ghoul — `monster-S-07.png`

In-game text: It feeds on what the others leave behind.

Prompt:

Subject: a crouching grey-skinned ghoul with long claws and
a lipless grin. Power 7 of 14: dangerous; the higher the
power, the bigger and more fearsome it should look.

### 8♠ Orc brute — `monster-S-08.png`

In-game text: Built like a door, and twice as hard to get through.

Prompt:

Subject: a heavily muscled orc brute with tusks, crude iron
armour and a spiked cleaver. Power 8 of 14: dangerous; the
higher the power, the bigger and more fearsome it should
look.

### 9♠ Banshee — `monster-S-09.png`

In-game text: Her scream is the last thing many have heard.

Prompt:

Subject: a floating ghostly woman with streaming hair and
torn robes, mouth open in a scream. Power 9 of 14:
dangerous; the higher the power, the bigger and more
fearsome it should look.

### 10♠ Wraith — `monster-S-10.png`

In-game text: A cold that goes straight through armour.

Prompt:

Subject: a tall hooded wraith of smoke and rags, no face
inside the hood, a frost-rimmed sword. Power 10 of 14:
dangerous; the higher the power, the bigger and more
fearsome it should look.

### J♠ Necromancer — `monster-S-11.png`

In-game text: He raised everything else down here.

Prompt:

Subject: a gaunt robed necromancer holding up a staff topped
with a skull, green-grey spirit wisps. Power 11 of 14:
deadly; the higher the power, the bigger and more fearsome
it should look.

### Q♠ Witch queen — `monster-S-12.png`

In-game text: Crowned in thorns, she rules the dark halls.

Prompt:

Subject: a tall witch queen in a black gown with a crown of
thorns, one hand raised casting a spell. Power 12 of 14:
deadly; the higher the power, the bigger and more fearsome
it should look.

### K♠ Lich king — `monster-S-13.png`

In-game text: Death made him a king. Nothing has unmade him.

Prompt:

Subject: a skeletal lich king on a bone throne, tattered
royal cloak, glowing crown, sceptre. Power 13 of 14: deadly;
the higher the power, the bigger and more fearsome it should
look.

### A♠ Pit demon — `monster-S-14.png`

In-game text: Something older than the dungeon, waiting at the bottom.

Prompt:

Subject: a towering horned pit demon wreathed in smoke,
great curled horns, burning eyes. Power 14 of 14: deadly;
the higher the power, the bigger and more fearsome it should
look.

## Weapons (diamonds)

### 2♦ Rusty dagger — `weapon-D-02.png`

In-game text: Better than your bare hands. Barely.

Prompt:

Subject: a short rusty dagger with a cracked leather grip,
shown on its own, angled diagonally from lower left to upper
right. Strength 2 of 10: the higher, the finer and heavier
it looks.

### 3♦ Oak cudgel — `weapon-D-03.png`

In-game text: Heavy wood, honest work.

Prompt:

Subject: a knotted oak cudgel bound with iron bands at the
head, shown on its own, angled diagonally from lower left to
upper right. Strength 3 of 10: the higher, the finer and
heavier it looks.

### 4♦ Hand axe — `weapon-D-04.png`

In-game text: Meant for firewood. Works on goblins.

Prompt:

Subject: a woodsman's hand axe with a worn ash handle, shown
on its own, angled diagonally from lower left to upper
right. Strength 4 of 10: the higher, the finer and heavier
it looks.

### 5♦ Short sword — `weapon-D-05.png`

In-game text: A soldier's blade, plain and reliable.

Prompt:

Subject: a plain steel short sword with a simple cross-
guard, shown on its own, angled diagonally from lower left
to upper right. Strength 5 of 10: the higher, the finer and
heavier it looks.

### 6♦ Flanged mace — `weapon-D-06.png`

In-game text: Armour means nothing to it.

Prompt:

Subject: an iron flanged mace with a leather-wrapped handle,
shown on its own, angled diagonally from lower left to upper
right. Strength 6 of 10: the higher, the finer and heavier
it looks.

### 7♦ Boar spear — `weapon-D-07.png`

In-game text: Keeps the teeth at a distance.

Prompt:

Subject: a long boar spear with a broad leaf blade and a
crossbar below the head, shown on its own, angled diagonally
from lower left to upper right. Strength 7 of 10: the
higher, the finer and heavier it looks.

### 8♦ Longsword — `weapon-D-08.png`

In-game text: A knight's blade, balanced and keen.

Prompt:

Subject: a polished longsword with a long two-hand grip and
a round pommel, shown on its own, angled diagonally from
lower left to upper right. Strength 8 of 10: the higher, the
finer and heavier it looks.

### 9♦ Battle axe — `weapon-D-09.png`

In-game text: Two blades. No second chances.

Prompt:

Subject: a double-bladed battle axe with etched steel heads,
shown on its own, angled diagonally from lower left to upper
right. Strength 9 of 10: the higher, the finer and heavier
it looks.

### 10♦ Rune greatsword — `weapon-D-10.png`

In-game text: Old runes glow along its edge.

Prompt:

Subject: a huge greatsword with faintly glowing steel-blue
runes along the blade, shown on its own, angled diagonally
from lower left to upper right. Strength 10 of 10: the
higher, the finer and heavier it looks.

## Potions (hearts)

### 2♥ Herb vial — `potion-H-02.png`

In-game text: A bitter sip of herbs. Heals 2.

Prompt:

Subject: a tiny thin glass vial, a little red liquid at the
bottom, cork stopper, standing upright. Strength 2 of 10:
the bottle gets bigger, fuller and brighter as strength
rises.

### 3♥ Small phial — `potion-H-03.png`

In-game text: Heals 3.

Prompt:

Subject: a small corked glass phial a third full of red
liquid, standing upright. Strength 3 of 10: the bottle gets
bigger, fuller and brighter as strength rises.

### 4♥ Round flask — `potion-H-04.png`

In-game text: Heals 4.

Prompt:

Subject: a small round-bellied glass flask half full of red
liquid, string around the neck, standing upright. Strength 4
of 10: the bottle gets bigger, fuller and brighter as
strength rises.

### 5♥ Sealed bottle — `potion-H-05.png`

In-game text: Heals 5.

Prompt:

Subject: a glass bottle with a red wax seal, half full of
red liquid, standing upright. Strength 5 of 10: the bottle
gets bigger, fuller and brighter as strength rises.

### 6♥ Healer's draught — `potion-H-06.png`

In-game text: Heals 6.

Prompt:

Subject: a medium square glass bottle with a paper label
tied on with twine, two-thirds full, standing upright.
Strength 6 of 10: the bottle gets bigger, fuller and
brighter as strength rises.

### 7♥ Glowing flask — `potion-H-07.png`

In-game text: Warm in the hand. Heals 7.

Prompt:

Subject: a pear-shaped flask full of red liquid that glows
softly from within, standing upright. Strength 7 of 10: the
bottle gets bigger, fuller and brighter as strength rises.

### 8♥ Crystal carafe — `potion-H-08.png`

In-game text: Heals 8.

Prompt:

Subject: a cut-crystal carafe with a glass stopper, nearly
full of red liquid, standing upright. Strength 8 of 10: the
bottle gets bigger, fuller and brighter as strength rises.

### 9♥ Royal elixir — `potion-H-09.png`

In-game text: Gold-trimmed and rare. Heals 9.

Prompt:

Subject: an ornate bottle with gold filigree and a jewelled
stopper, full of glowing red liquid, standing upright.
Strength 9 of 10: the bottle gets bigger, fuller and
brighter as strength rises.

### 10♥ Phoenix elixir — `potion-H-10.png`

In-game text: Liquid life. Heals 10.

Prompt:

Subject: a large tall flask shaped like a flame, brimming
with bright glowing red liquid, small golden feather tied to
the neck, standing upright. Strength 10 of 10: the bottle
gets bigger, fuller and brighter as strength rises.

## Optional

### Card back — `card-back.png`

Prompt:

Subject: the back of a playing card: a symmetrical pattern
of a lit torch crossed over a dungeon key, inside an arched
stone doorway; deep slate-teal and ivory, repeating border
pattern; portrait 5:7, 1000 x 1400 pixels; this one may fill
the whole frame
