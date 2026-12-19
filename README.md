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

## v0.4 - FFA techos, vendedores, botin raro (2026-12-18)
- **Free-for-all vertical:** sube a techos saltando carros (techo de cabina solido),
  cajas/escaleras, dumpsters y contenedores: Tottus/Sodimac canopy + ledge AC,
  Hostal, Pando, Comisaria, combi, mercado (techo a techo), cancha, contenedores.
  Escondites: sandbags, arbustos (entras y disparas), dumpsters, contenedores,
  puestos del mercado. Spawns aleatorios incluyen techos.
- **NPC vendedores de comida callejera (8, matables, respawn 30s):** anticuchos,
  pancita, emoliente, salchipapa, picarones, ceviche de carretilla, menu/chicha,
  jugos. Gritan su pregon en espanol peruano cuando pasas cerca. Al morir sueltan
  **botin aleatorio**: salud 30%, **chaleco 15%**, granadas, armas PNP, sniper 3%,
  **gravity gun 1%**.
- **Chaleco raro:** un solo spawn fijo (techo de la Comisaria, 90s). La mejor
  forma de conseguirlo es el botin de un vendedor (15%).
- **Gravity gun rara/OP:** fuera del pool aleatorio del suelo. Un spawn en el
  ledge del Tottus (90s) + 1% de botin NPC.
- **Drop guns on death (CS):** al morir sueltas primaria/secundaria/granada/
  gravity; los bots sueltan su arma; al reemplazar un arma la anterior cae al
  suelo. Botin/drops expiran en 45s si nadie los recoge.
- **Nombre de usuario:** se crea en el menu (3-16, letras/numeros/_), se guarda
  en tu PC y persiste entre sesiones, sin cuenta. Sale en HUD y puntaje.

## v0.5 - Windows + Mac + Linux, crossplay (2026-12-18)
- **Todos juegan juntos:** Windows, macOS (Intel + Apple Silicon, universal) y
  Linux x86_64 usan el mismo juego y el mismo puerto **UDP 27015** (ENet).
  Un primo en Mac puede entrar al servidor que hostea uno en Windows y viceversa.
- **Windows:** descomprime `cabinas-strike-windows.zip`, corre `CabinasStrike16.exe`
  (el `.pck` va al lado).
- **Mac:** descomprime `cabinas-strike-macos.zip`, abre `Cabinas Strike 1.6.app`.
  Como no esta firmado/notarizado (gratis, open source), la primera vez:
  click derecho en la app -> **Abrir** -> **Abrir**. Si macOS lo bloquea:
  Ajustes -> Privacidad y seguridad -> **Abrir de todos modos**.
- **Linux:** descomprime `cabinas-strike-linux.zip`, `chmod +x CabinasStrike16.x86_64`
  y corre `./CabinasStrike16.x86_64` (el `.pck` va al lado).
- **Host crossplay:** CREAR SERVIDOR LAN en cualquier plataforma; los demas
  UNIRSE con tu IP local (misma Wi-Fi) o IP publica con UDP 27015 abierto en
  el router/firewall del host. Sin cuenta en ninguna plataforma.

## v0.7 - mapa cs_sanmiguel rehecho desde geografia real (2026-12-18)
![Plano cenital cs_sanmiguel](cs_sanmiguel-plano.png)

- **Anclas reales (geocodificadas, escala comprimida ~1 unidad = 12 m, norte arriba):**
  origen Av. Brigida Silva de Ochoa x Av. La Marina; **Tottus+Sodimac UN solo edificio**
  en Open Plaza La Marina, Av. La Marina 2355, al suroeste de esa esquina (antes estaba
  mal puesto al este de Brigida); **Plaza San Miguel** Av. La Marina 2000 al noreste,
  entre La Marina/Universitaria/Riva Aguero, **Wong** lado Universitaria (este) y
  **Cineplanet** en Jr. Mantaro 356 (noroeste); **Ca. Alberto Arca Parro** y
  **Ca. Manuel Estacio** paralelas al sur en Urb. Pando/Miramar, con Riva Aguero,
  Av. Lima, Prol. Cuzco y Av. La Paz cruzando; **Libreria San Miguel** (Agente BBVA)
  en Jr. Francisco Bolognesi 887, bien al este, cruzando Prol. Ayacucho;
  **Comisaria PNP** Av. Costanera 400; malecon, acantilado con bajadas a la arena de
  la **Costa Verde**, Arena 1 abajo al suroeste, Pacifico al sur y limite con
  **Magdalena del Mar** al este. Letreros de calles en espanol peruano.
- **Honesto, lo que aun no es exacto:** distancias comprimidas (el barrio real es
  ~1.2 x 1.4 km), manzanas/casas genericas de Pando (no casa por casa), interiores
  de Tottus/Plaza/Wong/Cineplanet no modelados, curvas reales de La Marina/Costanera
  simplificadas a rectas, y la libreria/comisaria son volumenes con letrero, no
  replica de fachada. La foto de concepto IA NO se uso como referencia.

## v0.6 - tagging, botin exacto, servidor publico con bots (2026-12-18)
- **Te disparan = te frenan (CS tagging):** recibir un tiro baja tu velocidad
  un momento; la **escopeta 12 GA frena mas que todo** (35% de velocidad por
  1.2s), luego sniper/HE, rifles/SMG, pistolas. Aplica a ti y a los bots.
- **Botin NPC exacto:** al matar un vendedor de comida, **gravity gun 5%** y
  **chaleco (armor) 15%** (pesos suman 100 = porcentaje exacto).
- **Servidor publico/privado con nombre de sala** en el menu. Host publico
  con **bots de relleno**: si entra un jugador, un bot sale; si se va, un
  bot vuelve a entrar. Total siempre **32 jugadores incluyendo bots**.
  Si el host elige **Sin bots**, nunca hay bots de relleno.
- Respawn jugador **10s** en cualquier parte del mapa; NPC vendedor **60s**
  en el mismo puesto.
- **Windows + Mac + Linux** en cada release, crossplay UDP 27015.
