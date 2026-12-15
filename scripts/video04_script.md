# Video 04 — "If Nobody Thinks About You, You Disappear 👻"

**Rule:** In this world, if nobody thinks about you, you slowly turn invisible: first your hands, then your face.
**Twist:** The narrator is fading at his new school. The girl who "sat through him" at lunch is fading too. They save each other with one "Hi".
**Why it can hit 1M:** the title is one curiosity rule (like "Your Hair GROWS When You Disagree" 9.4M, "You Only Get 10 No's A Year" 5.1M); the effect is visible on screen in the first 2 seconds (see-through hands); the situation is relatable (new school, nobody knows your name); the second half is an emotional rescue; the last line is quotable and loops back to the start.

**Upload title:** If Nobody Thinks About You, You Disappear 👻 #roblox #robloxstory
**Thumbnail / first frame:** Leo holding up a half-transparent hand, shocked face, classroom behind him.

## Voiceover (paste chunks into CapCut, voice Adam — or use capcut_voice_script)

```
In this world, if nobody thinks about you, you start to disappear.
First your hands go see-through. Then your face.
Famous people never fade. My mom posts so many selfies, she's basically made of concrete.
I was always solid. Friends, a soccer team, a family group chat.
Then we moved to a new town.
New school. Nobody knew my name.
On day one, my fingers turned clear.
On day ten, the teacher marked me absent. I was sitting right there.
By day twenty, I could see the floor through my shoes.
At lunch, a girl sat down on my chair. Right through me.
That night, I typed "does anyone remember me?" in the family chat. Nobody answered.
I went to bed ready to vanish.
In the morning, I could still see my hands. Barely.
Then I saw her. The girl from lunch. Sitting alone.
Her arms were almost gone too.
Nobody was thinking about her either.
So I sat down next to her, and I said, "Hi. I'm Leo."
She looked at me like I was crazy. Then she laughed.
And her hands came back.
And so did mine.
Turns out you don't need everyone to remember you.
You just need one person.
```

## Cast
| Character | Avatar | Notes |
|---|---|---|
| **Leo** (narrator) | Avatar29 | fades from 100% → 20% opacity, back to 100% at the end |
| **Mia** (the girl) | Avatar23 or Avatar03 (long hair) | fading too; laughs at the end |
| **Mom** | Avatar15 | phone selfie pose, extra "solid"/shiny |
| **Teacher** | Avatar13 | roll call |
| Classmates / crowd | the rest | ignore Leo, walk past |

## Visual effect (Blender)
- Transparency per character: add a Mix Shader (Transparent BSDF ↔ the original BSDF) to a copy of each body/hair material of Leo and Mia, driven by one keyed value `fade` (1 = solid, 0 = gone). Surface render method **Dithered** (no sorting artifacts, no z-fighting). Hands first: key the arms' material lower than the torso/head, then the face.
- Subtle cyan rim/fresnel glow on fading parts so they read on screen. Turn their shadow off as they fade (`visible_shadow`).
- Ending: fade 0.2 → 1.0 over ~1 s with a soft sparkle (small emissive particles or a bloom pulse) and the SFX "Ding" / "Anime Wow".

## Shot list (sentence → shot)
| # | Line | Set | Picture |
|---|---|---|---|
| 1 | In this world… disappear. | city block street (video03 scene), golden hour | crowd walking; one kid in the middle is half transparent; slow push-in |
| 2 | Hands see-through, then face | close-up | a hand fading, then a face fading (macro, shallow DOF) |
| 3 | Famous people never fade / Mom concrete | house kitchen | Mom taking selfies, super solid with a glossy sparkle; Leo rolls eyes |
| 4 | I was always solid… group chat | park | Leo with friends kicking a ball (happy), phone pinging |
| 5 | Then we moved | street | moving boxes, car leaving, Leo looking back |
| 6 | New school. Nobody knew my name. | classroom | Leo standing at the door, everyone busy, nobody looks |
| 7 | Day one, fingers clear | classroom close | Leo stares at his transparent fingers (surprised) — **title card moment** |
| 8 | Day ten, marked absent | classroom | teacher calls "Leo?", looks right through him, marks absent; Leo raises hand (worried) |
| 9 | Day twenty, floor through shoes | classroom top-down | legs ~70% gone, floor visible through shoes |
| 10 | Girl sat on my chair, right through me | cafe | Mia sits down, overlapping Leo (he's 30% visible), she doesn't notice |
| 11 | Typed in family chat, nobody answered | bedroom, night | Leo in bed with phone glow on face, blue moonlight, "Seen" |
| 12 | Ready to vanish | bedroom | camera slowly pulls back, Leo 20% visible |
| 13 | In the morning, hands, barely | bedroom morning | warm sunrise through the window, faint hands |
| 14 | Then I saw her, sitting alone / arms almost gone | cafe window table | Mia alone at the window, her arms fading; Leo notices (surprised) |
| 15 | Nobody was thinking about her either | cafe | slow push on Mia (sad), crowd laughing far behind her |
| 16 | I sat down… "Hi. I'm Leo." | cafe | Leo walks over, sits, waves (smile2) |
| 17 | Looked at me like I was crazy, then laughed | cafe close | Mia unsure → laugh |
| 18 | Her hands came back. And so did mine. | cafe | both fade back to solid with sparkle + bloom pulse + Ding SFX |
| 19 | Don't need everyone… one person. | street, sunset | the two walk out together, long shadows, camera rises, fade to black |

## SFX ideas (assets/sfx)
- whoosh on the title card (Extra/Bass Whoosh), "Ding" on the restore, a soft heartbeat (Extra/Heartbeat) under "ready to vanish", a notification sound on the family chat (Extra/Discord Notification).
