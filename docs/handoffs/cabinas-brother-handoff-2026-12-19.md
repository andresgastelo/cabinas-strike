# Cabinas Strike 1.6 — handoff for Ivan / his ChatGPT

Ready to copy-paste to Ivan. Concept art for the 3 key spots is already in Percy's chat (Tottus+Sodimac, Plaza San Miguel, Librería San Miguel) — send those 3 images with this text.

---

Bro, here's full access to help fix Cabinas Strike 1.6. Alfred keeps failing me on graphics, so use your ChatGPT/Astral and make better changes.

**Repo (public, fork it now — no invite needed):** https://github.com/andresgastelo/cabinas-strike
**Latest live release v0.7.0:** https://github.com/andresgastelo/cabinas-strike/releases/tag/v0.7.0

If you want direct write access instead of fork + pull request, send me your GitHub username and I'll invite you as a collaborator. Until then: fork → branch → pull request. Don't push straight to main.

## What the game is
Free, open-source, no-account Counter-Strike 1.6 / Half-Life 1 / GTA San Andreas-style FFA deathmatch, set in Peru, in Peruvian Spanish. Just download and play, Windows/Mac/Linux cross-platform, runs on potato PCs like original 1.6, with a graphically-intense mode too.

First map cs_sanmiguel = San Miguel, Lima, where we grew up. No buy menu: random respawns, guns scattered on the ground, drop guns on death, carry primary + pistol + knife/crowbar + 1 grenade. Bots 0–32, host locally, cousins/friends join, voice + text chat, cumbia/salsa/reggaeton/Peru rock music, mototaxis you can ride and shoot from, street-vendor NPCs who drop loot.

## The 3 most important spots (get these right first)
1. **Tottus + Sodimac / Av. Brígida Silva de Ochoa** — our barrio anchor (one building)
2. **Plaza San Miguel / Wong / Cineplanet** — main landmark fight zone
3. **Librería San Miguel, Jr. Francisco Bolognesi 887** — grandpa's shop
4th: Costa Verde down to the sand toward Magdalena. Also: Manuel Estacio, Arca Parro, Comisaría, Av. La Paz / Riva Agüero / Lima.

## What's broken / what I need your Astral to fix
Current v0.7.0 is playable but the graphics are wrong: blocky, stick-figure characters, Lego-looking guns. Unpublished gates exist locally (intense street, detailed CC0 guns, 7 character archetypes) but none passed my sign-off yet — faces read painted/cartoon, joints ball-segmented, hands chunky, bots don't grip guns right.

Priorities, in order:
1. **Characters** that actually look GTA Vice City/San Andreas / HL1 / CS 1.6 — modeled, textured, animated (idle/walk/run/aim/death), Peruvian archetypes: cholo/chola, chino, negro, pituco, charapa, PNP male/female, mototaxista, bodega, futbolista, vendedora, obrero. Apodos are normal Peruvian nicknames, not insults.
2. **Guns detailed, not Legos** — PNP arsenal: Beretta 92FS, SIG, Star 30M, .38, S&W .357, MP5, MGP, ARAD-5, AKM-65, M16A2, HK G3, M60, RPD, shotgun, 40mm, sniper, molotov, crowbar, gravity gun. Correct scale/grip/hands, fire/reload animation, CS 1.6 recoil.
3. **Map accuracy** — streets/buildings recognizable as San Miguel, not generic boxes. You grew up there too, you'll know if it's wrong.

## Rules for changes
- Show a real in-engine screenshot for my sign-off before any release/export. No spec lists claiming progress.
- Open-source / CC0 / self-made assets only, license checked — game stays free and open-source, no account.
- Keep potato mode + intense mode, Win/Mac/Linux, every update all 3 platforms.
- Engine direction already voted 6–2 by my AI team: clean Godot rebuild in GoldSrc style, not Xash. If your Astral disagrees, bring proof, not opinions.
- Tell me honestly what looks wrong. That's the whole job.

---

## For Percy (not part of the copy-paste)
- Fork+PR works today because the repo is public. Direct collaborator invite still needs Ivan's GitHub username.
- Send Ivan the 3 concept-art images from chat with this text so his Astral has the visual target.
