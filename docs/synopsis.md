# Synopsis

Kyoho 12 (1727), Edo. Shinjuro Tateoka, 15, must run his father's dojo alone for a year: train students, take jobs, pay the
moneylender Mujindo every month, and win the tournaments of the Fourth, Seventh and Tenth Months and the Shogun's Tournament at New Year.
A shared opening leads into one of four story routes; side scenes, dates and epilogues hang on whom he spends time with.

Scene-by-scene notes, puns with English versions and oddities of the original: `docs/story/<scripts>.md`. Voices: `docs/style-reference.md`.
Where the notes propose other spellings than `glossary.md`, the glossary wins.

Scripts often hold several versions of one scene one after the other (won / lost, or one per character on duty). Lines that contradict
each other are alternatives. Bracketed menus such as バージョン, 分岐１, Ａコース are the developers' own test menus: translate them plainly.

### Who is who, and what is hidden
- **Shinjuro Tateoka**: the player. Son of **Tesshusai**, who left with a note; he is after the holy sword Korin.
- Students: **Yoshino Kotohara** (19, runs the house), **Koharu Fujishiro** (13, hatamoto's daughter), **Miren Hanafusa** (15, magistrate's daughter
  playing the street tough), **Sana Koishikawa** (17, doctor), then one per route: **Daigo Kabutoyama**, **Juzo Makabe**, **Takemaru Homura** or **Reirin**.
- **Enra** of the Shuheijuku is **Ryoun Kotohara**, Yoshino's father, believed killed 8 years ago in a duel with Tesshusai. Said aloud only in 077, 103, 107.
  Before that Yoshino is only "distracted", and his 娘 to her is "girl".
- **Shinnosuke Tokuyama**, the easygoing lodger of the Megumi, is the shogun **Yoshimune**. The player learns it in 024 (Kabutoyama), 052 (Makabe), 077
  (Takemaru), 103 (Reirin), 116. Shinjuro never earlier than the script says so.
- **Fuyume, Chihiro, Wakana Okochi** of the Cat's Eye teahouse are his Oniwaban. They are the unnamed mystery girls, "another voice" and Ninja A, B, C.
- **Mahoro Mikage**, the friendly master of the Shuheijuku, leads the masked bandits and the arsonists. In 053-104 he is the vessel of **Nobunaga**'s spirit
  (080, 104) and an old friend of Takemaru (079) or Reirin (100).
- **Mayura**, shrine maiden and the last of the oni, is his ally; in 036-052 she changes sides.
- **Juzo Makabe** has not lost his memory: he is a spy for Owari (048, 052).
- **Satella Labrador, Alfred Rockford, Greg McKenzie**, cheerful English visitors, are hired by Owari to reach the shogun (026, 032, 052, 111).
- **Mizuchi** is the demon sword sealed under Edo Castle; **Korin** the holy sword. The Life-Giving Sword (Tateoka) stands against the
  Death-Dealing Sword (Shuheijuku). The Phantasm Tower cuts the dragon vein that keeps the seal.

## Opening
scripts: scenario/scn_00[0-9].json scenario/scn_01[0-2].json
Tesshusai is gone, the students have quit, Mujindo wants his money. Shinnosuke agrees to teach; Koharu joins; the English visitors arrive;
bandits steal old swords; first meetings with Enra and Mikage; the Shuheijuku wins the first tournament; Miren joins.

## Kabutoyama route
scripts: scenario/scn_01[3-9].json scenario/scn_02?.json scenario/scn_03[0-5].json
Sana joins after Yoshino's cooking fells Shinjuro. Kabutoyama, once of the Shuheijuku, moves in. Fires follow timber deliveries: the Shuheijuku
robs and burns to pay for its tower. Enra is unmasked; Mikage attacks the shogun at the Shogun's Tournament and is arrested.

## Makabe route
scripts: scenario/scn_03[6-9].json scenario/scn_04?.json scenario/scn_05[0-2].json
A wounded ninja with no memory joins. The torn scroll tells of the demon sword. Mayura tempts him to leave; the dojo burns the Phantasm Tower. At the
Shogun's Tournament Mayura turns on Mikage, Satella's party reveals its contract, and Makabe takes the blow meant for the shogun.

## Takemaru route: the friend
scripts: scenario/scn_05[3-9].json scenario/scn_06[0-4].json
Takemaru, fleeing Enra, moves in. Shinjuro makes a friend of Mikage; Takemaru and Yoshino warn him without saying why.

## Takemaru route: the raid on the castle
scripts: scenario/scn_06[5-9].json scenario/scn_07[0-4].json
Six versions of the escort to Edo Castle, one per escort; Shadows seek a demon sword. Mikage talks of fate and shows Shinjuro his tower.

## Takemaru route: the demon sword
scripts: scenario/scn_07[5-9].json scenario/scn_080.json
Edo burns as a diversion. Shinnosuke is Yoshimune; Enra is Ryoun; Tesshusai returns and falls. The dojo storms the tower; Nobunaga wakes in Mikage.

## Test copies of the finale
scripts: scenario/scn_08[1-9].json
Untagged earlier drafts of 078-080, one floor each.

## Reirin route
scripts: scenario/scn_09?.json scenario/scn_10[0-4].json
The Takemaru route retold with Reirin, whose clan guards Nobunaga's grave. It ends in a duel at the top of Edo Castle.

## Side scenes and the album
scripts: scenario/scn_10[5-9].json scenario/scn_11?.json scenario/scn_12[0-4].json mg/mg_003.json
Scenes any route may use: Kabutoyama's past, the grave, the sisters at the Cat's Eye, the dropped note, the English visitors' plans, the new dojo, feasts
and a hot spring. Then the album's titles.

## Visitors and requests
scripts: scenario/scn_12[5-9].json scenario/scn_13?.json scenario/scn_14?.json scenario/scn_15?.json scenario/scn_16?.json scenario/scn_17[0-2].json
Instructors apply, a shop demo that breaks the fourth wall (131), job offers, debt collection, the council's review, the two game overs.

## Yoshino's memories
scripts: scenario/scn_17[3-9].json scenario/scn_18[0-4].json

## Koharu's memories
scripts: scenario/scn_18[5-9].json scenario/scn_19[0-6].json

## Sana's memories
scripts: scenario/scn_19[7-9].json scenario/scn_20[0-7].json

## Miren's memories
scripts: scenario/scn_20[89].json scenario/scn_21[0-8].json

## The men's and Reirin's memories
scripts: scenario/scn_219.json scenario/scn_22?.json scenario/scn_23[0-8].json

## Epilogues
scripts: scenario/scn_239.json scenario/scn_24?.json scenario/scn_25?.json scenario/scn_26?.json scenario/scn_27?.json scenario/scn_28[0-2].json
One narrated future per ending, dry and quick.

## Town, dates and shops
scripts: scenario/scn_28[3-9].json scenario/scn_29?.json scenario/scn_30[0-7].json

## Tournament cards and tests
scripts: scenario/scn_30[89].json scenario/scn_31?.json
Brackets, then viewer menus and a developer test script (313) that repeats 284-288.

## Orders, barks and free time: Shinjuro and the girls
scripts: graph/graph_02?.json graph/graph_03[01].json
Short answers with no name tag; slot tables in `docs/story/graph_and_scn_132-172_283-307.md`.

## Free time: Reirin and the men
scripts: graph/graph_03[2-5].json

## System
scripts: exe/exe.json mg/mg_000.json mg/mg_001.json mg/mg_002.json
Names, items, places, requests, memory card, minigame help, news ticker.
