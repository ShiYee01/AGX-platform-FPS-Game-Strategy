---
title: "AGX Tactical FPS: Strategy and Iteration Report"
subtitle: "COMP7608A Large Language Model, Tactical FPS game, solo team (PyZ)"
---

## 1. Strategy

My final submission is V4. It is a rule-based player for the 5 versus 5 bomb defusal game. The platform asks it for an action 20 times per second, and each time it sees only its own legal observation: its own state, the enemies it can see, the bomb state, the sounds it hears and, in the first observation, the map. The player first picks a goal (plant, defuse, check a site or hold a site), then plans a route to it on the map graph, then works out the movement and where to look. When an enemy is visible, the combat step takes over (Figure 1). A bomb memory, the map graph and a small table of known defender positions are shared by these steps.

![Figure 1: Structure of the V4 player.](figures/fig1_structure.png){width=88%}

### 1.1 Map and routes

The first observation contains the navigation graph of the map (about 2,200 to 2,500 nodes on Mirage and Dust2, and 29 to 38 nodes on the other three maps). I build the graph one callback later, so that reading the large first observation and building the graph do not happen in the same call. Each edge gets a cost in metres. If an edge goes up by more than 1.4 m and is steeper than 0.6 (rise divided by run), I remove it, because the player cannot jump that high. I measured this from my own logs: in 3,086 jumps in matches 1 to 18, the highest point was a median 1.44 m above the take-off floor. Steps between 0.55 m and 1.4 m stay in the graph but cost 4 extra metres, because they need a jump. Routes are found with A* on these costs. A route on Mirage takes at most about 10 ms to compute, and the whole player never used more than 8.2 ms for one decision when I replayed it on 554,599 recorded observations.

### 1.2 Movement and getting unstuck

The player walks at full input (1.0). I only changed this in V4. Before that, every version used the course starter value of 0.75, and my logs showed that speed is simply proportional to this input: 0.75 gave a median 4.11 m/s with a rifle, which is about 75% of the rifle's top speed. It was not quieter either, because the game still marked me as making noise at that speed in 57,664 of 57,829 samples.

To notice when it is stuck, the player tracks its distance to the next waypoint. If it has not got at least 0.35 m closer within 60 ticks (1 s), it starts a recovery. The first time it backs off for 45 ticks, the second time it moves sideways for 60 ticks and may jump, and the third time it avoids that edge of the graph for 15 s and plans a new route. Fighting, planting, defusing and holding a site do not count as being stuck.

### 1.3 Objectives

On attack, the bomb carrier goes to its site and plants (the game needs 3 s standing still on the site). If the bomb is dropped, an attacker within 1.2 m picks it up. The other players go to a site chosen by the round number and seat number, hold it for 8 s and then move to the other site.

On defence, the player holds a site in the same way until the bomb is planted. If it has seen the planted bomb once in this round, it remembers the position even when the position is no longer in the observation, and goes there to defuse within 2 m. If it has never seen the bomb, it uses the bomb beep. The beep sound has no direction, but it has a distance band. I checked the bands against the real plant positions in matches 1 to 18: "near" was always under 8 m (47 cases), "mid" under 20 m (126 cases) and "far" at least 20 m (735 cases). So the player removes sites that do not fit the band, goes to the nearest remaining site, and if it stands there for 0.5 s without seeing the bomb, it tries the other site.

### 1.4 Combat

When an enemy is visible, the player stops, crouches and turns to the nearest enemy, aiming at the chest or head height that the observation suggests. From the logs I found that the view turns by exactly 0.15 rad (yaw) and 0.10 rad (pitch) per decision at full turning input, so the player can correct small aim errors in one step. The important part is when it pulls the trigger. It only fires when all of these are true: the aim error is smaller than the target, which is max(0.008, min(0.04, 0.25 / distance)) rad, so about 0.01 rad at 25 m; the weapon's spread value (`inaccuracy`) has dropped below max(0.01, 0.2 / distance); and the crouch has finished, or 9 ticks have passed. Pistols release the trigger between shots. In my archived shots, shots that met these rules hit 73% of the time, compared with 50% for all shots. There is one exception: if the player has lost HP in the last 0.5 s, it goes back to the looser rule of the earlier versions (0.04 rad and no spread check), because waiting for a perfect shot while being hit is worse than shooting back.

### 1.5 Pre-aiming on attack

On attack, when the player is walking and no enemy is visible, it looks at the nearest known defender position between 6 m and 40 m away, while its legs still follow the route. I took these 7 positions on 4 maps from where defenders had shot me from in matches 19 to 28 (for example on top of B site on Molo, and a raised spot next to B on Mirage). Walking sideways like this is not slower: in my logs diagonal movement had a median speed of 4.29 m/s, and forward movement 4.10 m/s.

### 1.6 Buying

I kept the course starter's buying rule in every version: a defuse kit on defence, then an AK-47 or M4A1, then armour. I did this on purpose so that each version only tested movement and fighting, but it also means my player never bought grenades (Section 3.3).

## 2. Iteration and AI use

### 2.1 How I iterated

I used the same process for every version. After a batch of matches I downloaded my own logs for those matches. First I checked that each log was complete, using the row count, byte count and SHA-256 written at the end of the file. Then I checked which version had really played, by running the saved copy of each version on the recorded observations and comparing its actions with the recorded ones. For matches 19 to 28 all 350,409 actions matched V2. After that I looked for where rounds were lost, changed one area of the strategy, tested it on the recorded observations, uploaded the new version, and checked the next matches. The platform counts every upload, and I made one test upload at the start, so my V0 to V4 are shown on the website as v2 to v6. I confirmed this for the final version: the code hash the platform shows for my entry is the SHA-256 of my V4 ZIP. Table 1 shows what each version changed.

Table: Table 1: What each version fixed and what happened.

| Version | Problem found | Change | Result |
|------|--------------------------|-----------------------|----------------------|
| V0 | Course starter. In my first match a defender saw the planted bomb for 0.5 s, then forgot it and walked to the other site while it exploded | (none) | 11 matches, 6 wins; rating 1000 to 1217 |
| V1 | V0 forgot the bomb as soon as its position left the observation | Remember a seen bomb position for the rest of the round | 7 matches, 4 wins; in match 18 it kept the bomb as its target in all 96 decisions where the position was hidden, and defused once |
| V2 | My player switched site every 30 s, 48 of 58 times while still more than 5 m away; 384 recoveries in 7 matches | Keep the target until reached, hold 8 s, then switch; staged recovery that avoids failing edges | Much less stalling, but 94 matches with 44% win rate; rating 1215 to 717 |
| V3 | Mirage defenders never reached a site (route over a 1.68 m box); shots before the crouch finished hit 0 of 127 | A* in metres without high ledges; beep-based retake; fire rule based on aim error, spread and crouch | Only 1 match (lost 10:13) before V4 replaced it |
| V4 | Moving at 75% speed since V0; 52% of attack deaths came without seeing the enemy, at fixed spots | Full speed; pre-aim known defender spots; looser fire rule for 0.5 s after taking damage | 253 matches, 50% win rate; hits per shot 0.46 to 0.69; rating 683 to 1387 at best, 1043 at the end |

### 2.2 V0 to V2: making the objective logic reliable

I started with the course starter code and looked at my first match frame by frame. In round 6 my player was a defender and the bomb was planted on A. The position of the bomb was in my observation for only about half a second, and then it disappeared from the observation although the bomb was still there. The starter code did not store it, so it went back to its patrol, walked to B and was still alive at B when the bomb exploded on A. V1 fixed only this: once the player has legally seen the planted bomb, it keeps the position until the round or the bomb changes. In match 18 the position was hidden in 96 of my player's decisions after it had been seen, over two rounds, and the player kept the bomb as its target every time. In round 5 it walked to the bomb and defused it.

After seven V1 matches I looked at movement. The starter code changes its patrol site every 30 s, whether it has arrived or not. In V1's matches this happened 58 times, and 48 of them were while the player was still more than 5 m from the old site. It also started 384 recoveries in 7 matches, often in the same place. V2 kept each target until the player arrives, held a site for 8 s before switching, and used the staged recovery from Section 1.2. My tests on the recorded V1 observations showed that V2 never switched before arriving, and in the real matches the total time my player was stuck went down from 61.7 s in 7 V1 matches to 12.8 s in 10 V2 matches.

### 2.3 V2 to V3: finding out why the rating fell

After uploading V2 I did not check the platform for about a week. When I came back, my rating had fallen from 1215 to about 700, and the course documents had been updated. Before changing any code I wanted to know which of the two was the reason. The new documents said the ladder now uses team Elo plus personal performance (damage, kills, assists and objectives) instead of only wins and losses. I checked this on my last ten matches: old ratings had not been recomputed, and the personal part moved my rating by only about 10 points per match, compared with about 35 for a win or a loss, and by +9 in total. So V2 was simply losing more. All ten logs matched V2 exactly, with no runtime faults.

Next I looked at where V2 lost. On Mirage, there were 9 defence rounds where my player was still alive when the bomb exploded, and in 8 of them it never entered a site. I replayed the route planner on the map from my logs. The old planner counted the number of graph steps, not metres, and its route from the defender spawn to A went over a box 1.68 m higher than the floor. With the 1.44 m jump height I had measured, the player could not get up, so it backed off, tried another way and came back. With a route cost in metres and edges higher than 1.4 m removed, the step was gone. I checked the routes from both spawns to both sites on all five maps, plus three Mirage spots where my player had got stuck: V2 had 5 routes with a step higher than 1.4 m and V3 had none. The Mirage CT-to-A route was also 7 m shorter.

The same check showed that V2 did only 64.6 damage per round, less than V0 (79.4) and V1 (82.2). So I matched 1,732 of my shots in matches 2 to 18 with the hit events (Table 2). Three things clearly decided whether a shot hit: the aim error compared with the size of the target, the spread value of the weapon, and whether the crouch had finished. Shots fired while the crouch was still going down never hit at all. V3 only fires when all three are fine.

Table: Table 2: Hit rate of my recorded shots in matches 2 to 18 (25 m and more unless stated).

| Condition | Shots | Hit rate |
|------------------------------|--------|--------|
| Aim error under 0.01 rad | 1,036 | 53% |
| Aim error 0.01 rad or more | 398 | 24% |
| Spread value under 0.01 (all distances) | 1,126 | 62% |
| Spread value 0.01 to 0.03 (all distances) | 606 | 28% |
| Crouch not finished yet (all distances) | 127 | 0% |

### 2.4 V3 to V4: checking V3 on real V2 matches

I uploaded V3, but before letting it run for a long time I asked my local assistant to check V3's ideas against the private logs of matches 19 to 28, which I never upload. The checks agreed with V3. The 1.68 m step was on the V2 route to A in every one of those 9 Mirage rounds, and not on the V3 route. The jump height in these matches was again a median 1.443 m. V2's real shots that would pass the V3 fire rule hit 74.0%, and the others only 25.8%. But the check also showed a cost. In the 55 fights where my player died, V2 had fired before dying in 43 of them and V3 would have fired in only 38, because in close fights the enemy sometimes shot between V2's first shot and V3's later one. So V4 uses the looser rule for 0.5 s after taking damage.

The same analysis found two more problems. First, 34 of my 66 deaths on attack came without seeing the enemy in the 2 s before. They were at fixed places: 11 deaths in the B corridor on Molo, where in 8 cases the shooter stood on B site 26 to 35 m away, and 8 deaths at the B entrance on Mirage, 6 of them from the same raised spot. My player was looking at its next waypoint, while the shooters were to the side or above. V4 looks at these spots while walking. Second, Nevaio defenders needed 19 to 28 s to reach their site and often died just before arriving. When I looked into this I found the 0.75 speed problem from Section 1.2, which had been there since the starter code. V4 moves at full speed.

V4 was already playing in the next match, so V3 only played one match. In the first ten V4 matches the player won 8 and drew 1, and the rating went from 683 to 1121. Over all 253 V4 matches, hits per shot went from 0.46 to 0.69 and damage per round from 64 to 78 compared with V2 (Section 3.2).

### 2.5 My role and the AI assistants

I made the main decisions in this project. At the start I decided that the player should first do the objective correctly, remembering the bomb, keeping its target and getting unstuck, before I touched shooting, and this is what V1 and V2 were about. When I came back after a week and saw the rating had dropped, I did not let anyone change the code until two questions were answered: did the new rules cause it, and which version was really playing. The answers showed that my player was losing more, and that I had been working on the wrong thing. V2 had made movement smoother, but the player still could not reach sites on Mirage, it walked at 75% speed and half of its shots were poor. So I turned the work from small movement fixes to measuring the basics (speed, jump height, hit rate) and fixing the biggest losses. I kept each version to one area: V1 only the bomb memory, V2 only target keeping and recovery, V3 routes and the fire rule, V4 speed and fights. Every change needed its own number from my logs. Every version was released by me: I read the evidence and the test results, built the ZIP, uploaded it, selected it and checked that the next matches really used it.

I worked with three AI coding assistants and gave each of them a clear job. A desktop assistant on my computer analysed the first matches and wrote V1 and V2. A cloud assistant checked the updated course documents, built the analysis tools and wrote V3 and V4. My private match logs stayed on my computer, so a separate local assistant analysed them twice, and I passed the results between the two. When it started to upload 40 MB of logs and this was too slow, I stopped it and decided that logs stay local and only written results are shared. When I moved the work to a new assistant, I had the old one write a handover document with the versions, hashes, rules we had learned, mistakes to avoid and open questions, and I read it before passing it on. The git repository, with a saved copy of every version, a note for each version and the tests, meant that any assistant could carry on from where the previous one stopped. I also treated what the assistants said as ideas to check, not as facts. For example, the cloud assistant first suspected the new rating rules and then the 1.68 m step. I had the rating idea checked against my real matches before anyone changed code, and it was wrong. I had the step idea checked on the real V2 logs before V4, and it was right.

The assistants did a lot of the routine work: writing log parsers, running statistics over hundreds of thousands of decisions, replaying old versions to identify which one had played, drafting code, writing the 41 behaviour tests and writing first drafts of the version notes.

I learned four things from working like this. First, find the cause before the fix. The rating rule change looked like a good explanation, but my own matches showed it was not. Second, measure the basic numbers early. The 0.75 movement input from the starter code cost me 25% of my speed for the first 122 matches, and nobody noticed because every version only compared itself with the one before. Third, replaying saved versions on recorded logs is very useful. It told me exactly which code played each match, and it let me test V3 and V4 on real situations before uploading them. Fourth, decisions and evidence must be written down. Changing assistants only worked because nothing important was kept just in a chat.

## 3. Results and reflection

### 3.1 Trend

Figure 2 shows the round difference of every rated match I played (367 matches from 14 November to 18 December), taken from the platform's public match history, together with a 12-match moving average and the win rate of each version. Single matches go up and down a lot, but the averages show clear phases:

- V0 won 55% of 11 matches.
- V1 won 57% of 7 matches.
- V2 won 44% of 94 matches, the worst period.
- V3 played one match and lost it 10:13.
- V4 won 50% of 253 matches: 54% in the first half of its period and 46% in the second.

My platform rating followed the same shape. It went up from 1000 to 1217 with V0 and stayed about the same with V1, then fell to 717 during V2. With V4 it went up to 1121 within ten matches and to 1387 at its highest point on 1 December, and it ended at 1043 (Table 3).

![Figure 2: My rounds minus the opponent's rounds in each match (dots), the 12-match moving average (line) and the win rate of each version (right, draws count as half).](figures/fig2_trend.png)

Table: Table 3: Results by version.

| Period | Matches | Win-draw-loss | Win rate | Mean round difference | Rating (start to end) |
|-----------------------|---------|-------------|--------|-------------|------------------|
| V0 (14 to 15 Nov) | 11 | 6-0-5 | 0.55 | -1.27 | 1000 to 1217 |
| V1 (15 to 16 Nov) | 7 | 4-0-3 | 0.57 | +3.14 | 1180 to 1215 |
| V2 (16 to 24 Nov) | 94 | 37-8-49 | 0.44 | -1.07 | 1215 to 717 |
| V3 (24 Nov) | 1 | 0-0-1 | 0.00 | -3.00 | 717 to 683 |
| V4 (24 Nov to 18 Dec) | 253 | 112-28-113 | 0.50 | 0.00 | 683 to 1043 |

The first 8 matches were in the platform's unrated test period, and one match on 15 November was between my V0 and V1 uploads, so these are not in the table.

### 3.2 Performance details

The change is easier to see in what my player did in each round than in the win rate. V1 has some good numbers but only 7 matches, so I mainly compare V2 with V4. I compared the versions using the public event logs of my matches: my archived logs for V0 (10 matches) and V1 (7 matches), and the platform's event logs for 66 V2 matches and 142 V4 matches (Table 4 and Figure 3).

Table: Table 4: My player's numbers per version, from the match event logs.

| Measure | V0 | V1 | V2 | V4 |
|-----------------------------------|----------|----------|------------|------------|
| Matches / rounds | 10 / 180 | 7 / 132 | 66 / 1,305 | 142 / 2,910 |
| Hits per shot | 0.50 | 0.53 | 0.46 | 0.69 |
| Damage per round | 79.4 | 82.2 | 63.6 | 78.2 |
| Kills per round | 0.57 | 0.66 | 0.57 | 0.68 |
| Deaths per round | 0.66 | 0.55 | 0.71 | 0.75 |
| Attack rounds won | 43% | 57% | 48% | 52% |
| Defence rounds won | 48% | 60% | 43% | 49% |
| Bomb planted by my team, per attack round | 0.33 | 0.27 | 0.37 | 0.42 |
| Bombs I planted, per match | 0.70 | 0.57 | 0.52 | 0.85 |
| Defence rounds lost to the bomb | 31% | 9% | 19% | 22% |

The clearest change is in shooting. My hits per shot went from 0.46 with V2 to 0.69 with V4, and the median match went from 0.54 to 0.72 (Figure 3). A few matches are above 1.0 because one bullet can hit two players. Damage per round went up from 63.6 to 78.2, and kills per round from 0.57 to 0.68. The faster movement also shows: my team planted in 42% of attack rounds instead of 37%, and I planted the bomb myself 0.85 times per match instead of 0.52. But deaths per round went up a little, from 0.71 to 0.75. My player now arrives earlier and fights more, so it also dies more. Defence did not improve as much as I hoped. My team lost 22% of defence rounds to the bomb with V4, compared with 19% with V2, so the beep-based retake did not fix late defence in general.

![Figure 3: Hits per shot (left) and damage per round (right) in each match for V2 and V4. The number of matches is in brackets.](figures/fig3_box.png){width=82%}

### 3.3 Reflection

Some of my choices worked well. Checking which version produced every log meant I always knew which code gave which result, and it stopped me from blaming the new rating rules. Measuring the basic numbers from my own logs (jump height, turning speed, movement speed, and which shots hit) gave V3 and V4 their biggest gains, and the fire rule is the change I am most sure about, because the hit rate went up in the real matches exactly as the recorded shots had suggested.

If I did this again, I would check my results much more often. I left V2 running for 94 matches while the rating fell from 1215 to 717, and I only looked at its logs at the end. I would also compare my player with the basic numbers of the game from the start, instead of only with my previous version, because the 75% speed problem was in the code from day one. And I would give each version its own batch of matches. V3 only played one match before I replaced it, so I cannot say how much of V4's gain came from the V3 changes and how much from the V4 changes.

There are also problems I found but did not fix. The defender spots for pre-aiming come from only ten matches and never change, and V4's win rate fell from 54% in the first half of its period to 46% in the second half, which fits other players moving to new positions. There are no spots for Dust2 at all. In 10 of the 14 attack timeouts I studied, a teammate had the bomb when time ran out, and in 9 of them the same teammate carried it the whole round without planting. My player did nothing to help. It also still loses about one defence round in five to the bomb and never uses grenades.

If I had more time, I would add these one at a time: first, update the defender spots after every batch of matches and add Dust2; then, follow a teammate who carries the bomb late in the round and cover the site for them; then, buying with grenades; and finally, retreating from fights that are already lost. I would compare each new version with V4 on the same maps.

## 4. Teamwork

I was the only member of my course team, so I did all the jobs myself: analysing logs and matches, deciding what to change, writing and testing the code, and uploading and monitoring each version. In practice it was a small team of me and the AI assistants. I set the priorities, gave the assistants their tasks, put their work together, and was responsible for every version that played (Section 2.5).

Working like this needed a clear process. Every version that played has its own git commit and a saved copy, and the checks for old versions use these copies, so a new version is never compared with itself by mistake. Each version also has a written note with the evidence, the change, what I chose not to change, the tests and the known problems, so I or any assistant could pick up the work again after a break. For each release I followed the same steps: build a ZIP with only the player file, record its SHA-256, upload it, wait for the platform to accept it, select it, and then check in the next matches that the new code was really playing. Matches ran every two hours, so I usually analysed them in batches of about ten.

## Appendix: all V3 to V4 parameter changes

| Item | V3 | V4 |
|--------------------------|------------------------------|------------------------------|
| Movement input on routes | 0.75 (about 4.1 m/s with a rifle) | 1.0 (about 5.5 m/s with a rifle) |
| View when walking on attack | next waypoint | nearest known defender spot 6 to 40 m away (7 spots, 4 maps) |
| Fire rule, normal | aim error < max(0.008, min(0.04, 0.25 / d)) rad; spread ≤ max(0.01, 0.2 / d); crouch finished or 9 ticks | (unchanged) |
| Fire rule, 0.5 s after losing HP | same as normal | aim error < 0.04 rad, no spread check |
| Routes, recovery, retake, buying | (unchanged) | (unchanged) |
