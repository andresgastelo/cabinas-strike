# Cabinas Strike 1.6

CS 1.6-like deathmatch on map **cs_sanmiguel** in **San Miguel, Lima, Peru**, redone accurate to
Street View (2355 Av. Brigida Silva de Ochoa): **Tottus + Sodimac Homecenter are ONE building**
(single gray corrugated facade, flat overhang roof, upper glass band, green TOTTUS north /
red SODIMAC + blue HOMECENTER south, black iron fence, hedge, parking, moto, yellow curbs,
utility poles/wires), grass median + Hostal/chifa across Brigida, Urb. Pando pink/blue houses
(brown garages, tile awnings) + cancha, Comisaria de San Miguel PNP by Av. Costanera,
malecon/palms/anticuchos, Arena 1 / Costa Verde, Wong / Cineplanet Plaza San Miguel, mercado, combi, mototaxis.

Open source (MIT). **No account. No buy menu** — weapons are pickups spread across the
map and respawn on timers. Respawn deathmatch, FFA.

## Play now (Windows / Linux / Mac)
1. Install **Godot 4.3+** (free): https://godotengine.org/download
2. Open Godot → Import → select `project.godot` in this folder → Run (F5).
   Or from terminal: `godot --path .`
3. Pick character, bots (0-32), difficulty → **JUGAR SOLO**.

## Host for cousins (LAN / internet, no account)
- Host clicks **CREAR SERVIDOR LAN**. Game uses **UDP 27015**.
- Same Wi-Fi/LAN: cousins click UNIRSE and type host's local IP (e.g. `192.168.1.20`).
- Over internet: host forwards **UDP 27015** on router + allows it in Windows Firewall,
  cousins join host's public IP. (No master server / server browser in v0.1 — direct IP,
  like old CS 1.6 `connect IP`.)
- Bots run on the host. Remote players see host + each other; bot replication is v0.2 TODO.

## Personajes (30, español peruano)
Cholo (Mototaxista / Del Mercado / Obrero), **Chola** (La Casera / La Cobradora /
La Hincha, falda y trenzas), **Andes** (El del Chullo / La Andina / El Minero, poncho
y pollera), Chino (Del Chifa / Universitario / De la Bodega), Negro (Futbolista /
Musico Criollo / Surfer Costa Verde), Pituco (De Miraflores / Hoodie de Marca / Del Club),
Charapa (Guia del Rio / Estudiante en Lima / Hincha Verde).
**Especiales meme (parodia, sin afiliación oficial):** El G-Man (terno y maletín),
Gordon el Físico (traje naranja), Zombie de Cabina, Barney el Guachimán, Policía PNP,
Dino, Keiko (blazer naranja), Alan (terno de mitin), Papa León XIV (sotana blanca).
Differentiated by clothing/style, same hitbox for everyone.

## Weapons (PNP arsenal + extras, all pickups)
Beretta 92FS, SIG Sauer, Star 30M, Revolver .38 SPL, S&W 19-5 .357, HK MP5,
MGP (Peruvian), IWI ARAD-5, AKM-65, Colt M16A2, HK G3, M60, RPD, Escopeta 12 GA,
Lanzagranadas 40mm, Paintball .68 antimotines, Francotirador (sniper, right-click scope),
Molotov (burn zone), Pata de cabra / crowbar (spawn melee), Gravity Gun (grab/launch crates).
Health (SALUD) + armor vest (CHALECO) pickups too.

CS 1.6 feel: first-shot accuracy, spray recoil pattern + camera kick, moving/jumping
inaccuracy, crouch accuracy bonus, headshot x4, leg damage x0.75, low air control.

## Bots
0-32 bots, 5 difficulties: Novato / Casual / Regular / Veterano / PNP Elite
(reaction time, aim error, burst, damage, speed). FFA: bots fight you and each other,
strafe, keep range, roam Pando / Brigida / Costanera waypoints. Tab = scoreboard.

## Graphics / potato
CS 1.6 style: low-poly boxes, 64x64 pixel textures (nearest filter), Lima garua fog,
GL Compatibility renderer. Menu graphics: **Papa** (65% render scale, no shadows),
Bajo, Medio. Runs on integrated graphics.

## Music selector (like the map selector)
Menu: **Mapa** (cs_sanmiguel; cs_miraflores/cs_callao pronto) and **Musica**:
Cumbia / Salsa / Reggaeton / Peru Rock / Peru Pop / Sin musica. Original produced
loops with a driving CS-menu feel (drums, bass, distorted guitar/brass/pads) - **not
8-bit**, no copied CS music or samples. Preview plays in the menu; quieter in game
so footsteps/grenades stay audible.

## Loadout (CS 1.6 slots)
**[1] Primary, [2] Secondary (pistol), [3] Knife or crowbar (menu choice),
[4] ONE grenade (flashbang / HE / molotov), [5] Gravity gun.** Spawn: pistol +
melee, random spawn point. Picking up a gun replaces that slot (G drops current,
melee never drops). Throwing the grenade empties slot 4. Flashbang blinds by
distance/facing/line-of-sight (bots too); HE bounces with a 1.6s fuse; molotov
ignites a burn zone on impact.

## Random ground guns
Every weapon spot on the map rolls a **random gun** (weighted: PNP pistols/SMGs/
rifles common, sniper/M60/RPD/GL/gravity rare, grenades mixed in) and re-rolls on
respawn. Health/armor spots stay fixed. No buy menu.

## Audio
Original synthesized audio (no samples): genre music loops above, San Miguel ambient
(sea/traffic), per-weapon gunshots (pistols/rifles/SMG/shotgun/sniper), footsteps
(concrete/asphalt/grass/metal, Shift-walk silent), knife swing/hit, grenade
pin/throw/bounce, flashbang crack+ring, HE explosion, reload/pickup/hit, crowbar, gravity gun,
Peruvian voice lines ("Vamos causa", "Cuidado por la esquina", ... in
`assets/audio/voice/` — replace the .wav files with real recordings, same names).

## Controls
WASD move, mouse aim, click fire, R reload, 1-5 slots / wheel / Q switch weapon, G drop,
Shift walk, Ctrl crouch, Space jump, right-click scope (sniper) / launch (gravity),
Tab scoreboard, Esc menu.

## Regenerate assets / export
`python3 tools_gen_assets.py` regenerates textures + base audio;
`python3 tools_gen_music_sfx.py` regenerates genre music + footsteps/knife/grenade SFX.
Export presets for Windows/Linux are in `export_presets.cfg` (install Godot export
templates first: Editor → Manage Export Templates).

## Roadmap
Bot replication to clients, server browser, more maps (cs_miraflores, cs_callao),
team mode, real voice recordings, Tottus interior.
