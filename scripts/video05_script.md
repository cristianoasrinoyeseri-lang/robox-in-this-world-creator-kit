# Video 05 — "Your Left Shoe Points To What You Want Most 👟"

**Rule:** In this world, your left shoe points to what you really want, even if you're too scared to say it.
**Twist:** Leo tells everyone he wants to quit piano. His left shoe points him to the old piano in the back room every night — until he admits he never wanted to quit, he just wanted someone to listen.
**Why it can hit 1M:** one totally new curiosity rule; first 2 seconds have the shoe visibly rotating on its own (macro, readable even on TV); relatable (quitting something you love); emotional rescue (he plays, friends listen); quotable last line; **no shadow, no monster** — fresh ground.
**TV note:** giant shoe macro, down-hallway point, piano reveal with single-spot light — all readable from a sofa.

**Upload title:** Your Left Shoe Points To What You Want Most 👟 #roblox #robloxstory
**Thumbnail / first frame:** Left shoe toe pointed straight up the hallway like an arrow, Leo's shocked face (backlit doorway).

## Voiceover (paste chunks into CapCut, voice Adam — or use capcut_voice_script)

```
In this world, your left shoe points to what you really want.
Even if you're too scared to say it.
My right shoe just points straight. It has no imagination.
My left shoe? It's a compass.
I used to love the piano. I played every day after school.
Then I started middle school. The other kids called it "nerd music."
I said I was done. "Piano's boring. I quit."
That night, my left shoe was pointing at the door.
I told it to shut up. It pointed anyway.
The next morning, it pointed at the stairs.
I tried to turn it away. It turned back.
On day ten, I followed it. It led me to the back room.
The door was locked. The old piano was still inside.
I hadn't touched it in a year.
That night, I told my mom, "Mom, I miss it."
She didn't say anything. She just unlocked the door.
I sat down. My hands remembered. My shoe went still.
Then the kids from school walked past. They stopped.
Nobody said anything. They just listened.
Turns out, you don't have to quit what you love.
You just need a shoe that won't let you.
```

## Cast

| Character | Avatar | Notes |
|---|---|---|
| **Leo** (narrator) | Avatar29 | brown hair, blue hoodie; left shoe = single shoe prop with toe-pivot |
| **Mom** | Avatar15 | unlocks the door (two-line cameo) |
| **School friends** | Avatar01, Avatar02, Avatar04 | listen, no dialog |
| **Shoe** | V5_SHOE (cylinder + box toe) | red, slightly larger than normal shoe; rotates yaw quickly (not smooth) |

## Map / City (NEW MAP)

| Zone | Set (video03 base) | Notes |
|---|---|---|
| Apartment hallway + stairs | SET_Cafe as layout proxy? **better: SET_Town shop corridor** | hall is 6 m long, shoe at bottom frame, target at top frame (TV axis) |
| Home living room | SET_Bedroom (rug area ~902, 0.2) | lectern + tiny stool = piano silhouette; warm lamp spot |
| Back room / market alley | SET_Town market street (new Sketchfab slot if desired) or SET_House kitchen | door with lock; single Spot light from inside |
| Finale street | SET_Town park lane | crowd stops and listens |

> New map feel: we use **hallway-axis + back-room spot** instead of bedroom-hero — camera always starts low behind the shoe looking up the hall, then pushes to the locked door. Different rhythm from video02/03/04.

## Visual effect (Blender)

- **Left shoe:** a red shoe silhouette (box toe + curved top). Only yaw rotates — quick 90° flick with a tiny bounce (keyframe + `BEZIER`), never smooth. Right shoe stays straight (funny contrast). Toe points exactly at the piano/door in each shot.
- **"Shoe won't let you" gag:** Leo tries to bend the shoe (hands on shoe), it snaps back — two key poses + particle-free, just motion gag.
- **Hands remember:** close-up of fingers hovering over keys (two hands flexing) — same as video04 hand work but reversed (fading **in** this time: fingers go from 0.6 → 1.0 opacity when he sits).
- **Music:** no SFX piano needed — use `Extra/Anime Wow.mp3` + `Extra/Ding.mp3` on the first note, crowd silent. Keep under 4 SFX.

## Shot list (sentence → shot)

| # | Line | Set | Picture |
|---|---|---|---|
| 1 | Your left shoe points to what you want. | hallway, evening | shoe toe rotates to door (macro, big) |
| 2 | Even if you're scared to say it. | hallway | Leo whisper facing shoe (surprised) |
| 3 | Right shoe has no imagination. | hallway | right shoe straight, left shoe jerks (gag) |
| 4 | My left shoe is a compass. | hallway | Leo tries to turn shoe ~ hands on shoe, snap back |
| 5 | I used to love the piano. | living room | Leo playing (hands on rug/stool as keys), mom smiling |
| 6 | Played every day after school. | living room | happy montage pose, door open w/ sunlight |
| 7 | Kids called it "nerd music." | hallway/street | kids laugh behind (laugh faces), Leo turns down |
| 8 | "Piano's boring. I quit." | hallway | Leo faces camera (flat), shoe points down |
| 9 | That night, shoe pointed at door. | bedroom, night | moonlight door gap, shoe rotating |
| 10 | I told it to shut up. | night | Leo sigh, shoe still pointing |
| 11 | Next morning, pointed at stairs. | hallway morning | shoe jerks at each step, Leo follows |
| 12 | I tried to turn it away. It turned back. | staircase | hands tug shoe → snap back (twice) |
| 13 | On day ten, I followed it. | hallway long | shoe trots ahead like a dog (small hops), Leo jogs |
| 14 | Back room. Door locked. Old piano. | back room door | single spot on door, handle glint |
| 15 | Hadn't touched it in a year. | back room | dusty piano silhouette (box + legs), silence |
| 16 | I said "Mom, I miss it." | living room night | Leo small, mom listening (sad) |
| 17 | She just unlocked the door. | back room | key turn, door opens warm light |
| 18 | I sat down. Hands remembered. Shoe still. | piano | fingers on keys (fade-in 0.6 → 1.0), first note glow |
| 19 | Kids walked past. Stopped. | street/door | three friends stop mid-walk, heads turn |
| 20 | Nobody said anything. Just listened. | back room | crowd in doorway, single spotlight, shoe flat on floor |
| 21 | You don't have to quit what you love. | street dusk | Leo on steps, shoe pointing at sunset |
| 22 | You just need a shoe that won't let you. | street rise | camera rises over Leo + mom + friends, fade to black |

## SFX ideas (assets/sfx)

- `Minecraft/Minecraft Click 1.mp3` on shoe snap (4, 12), `Extra/Riser.mp3` on door-open (17), `Extra/Ding.mp3` first note (18), `Extra/Anime Wow.mp3` crowd stop (19). Stop there — music carries the piano beat.
