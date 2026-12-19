extends Node3D
# Cabinas Strike 1.6 - CS 1.6-like deathmatch, map cs_sanmiguel, San Miguel (Lima, Peru)
# Open source (MIT). No buy menu: weapons are pickups. LAN host/join by IP, no account.
# Potato friendly: low-poly boxes, 64px pixel textures, fog, GL Compatibility.

const PORT := 27015
const GRAVITY := 18.0

# --- Characters: Peruvian apodos (nicknames), differentiated by clothing/style ---
# skin/shirt/pants/hat colors, hat: 0 none 1 cap 2 cap-back 3 sunglasses 4 hi-vis vest stripe
var CHARACTERS := [
	# CHOLO - working-class Limeno
	{"arch":"CHOLO","name":"Mototaxista","desc":"Polo rojo, gorra, jean. Conoce cada atajo de Pando.","skin":Color(0.62,0.42,0.28),"shirt":Color(0.75,0.18,0.15),"pants":Color(0.16,0.22,0.42),"hat":1,"hatc":Color(0.15,0.15,0.18),"hair":Color(0.08,0.06,0.05)},
	{"arch":"CHOLO","name":"Del Mercado","desc":"Camisa a rayas, short cargo. Madruga en el mercado.","skin":Color(0.55,0.36,0.22),"shirt":Color(0.85,0.80,0.65),"pants":Color(0.42,0.38,0.28),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.05,0.04,0.04)},
	{"arch":"CHOLO","name":"Obrero","desc":"Chaleco reflectivo y botas. Construyo medio San Miguel.","skin":Color(0.48,0.30,0.18),"shirt":Color(0.95,0.55,0.10),"pants":Color(0.25,0.25,0.28),"hat":4,"hatc":Color(0.95,0.85,0.15),"hair":Color(0.06,0.05,0.04)},
	# PITUCO - affluent
	{"arch":"PITUCO","name":"De Miraflores","desc":"Polo pastel, chino, lentes en la cabeza.","skin":Color(0.88,0.66,0.50),"shirt":Color(0.65,0.82,0.90),"pants":Color(0.82,0.76,0.62),"hat":3,"hatc":Color(0.10,0.10,0.12),"hair":Color(0.25,0.16,0.08)},
	{"arch":"PITUCO","name":"Hoodie de Marca","desc":"Hoodie, jean slim, zapatillas blancas impecables.","skin":Color(0.80,0.58,0.42),"shirt":Color(0.20,0.20,0.24),"pants":Color(0.18,0.24,0.40),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.12,0.08,0.05)},
	{"arch":"PITUCO","name":"Del Club","desc":"Polo blanco de tenis, short, muniquera.","skin":Color(0.90,0.70,0.54),"shirt":Color(0.95,0.95,0.93),"pants":Color(0.90,0.90,0.88),"hat":1,"hatc":Color(0.95,0.95,0.95),"hair":Color(0.35,0.22,0.10)},
	# NEGRO - Afro-Peruvian (affectionate apodo)
	{"arch":"NEGRO","name":"Futbolista","desc":"Camiseta blanquirroja, short, chimpunes. De la cancha.","skin":Color(0.32,0.20,0.13),"shirt":Color(0.85,0.12,0.14),"pants":Color(0.95,0.95,0.95),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.04,0.03,0.03)},
	{"arch":"NEGRO","name":"Musico Criollo","desc":"Guayabera, pantalon oscuro. Cajon y guitarra.","skin":Color(0.38,0.24,0.15),"shirt":Color(0.92,0.88,0.76),"pants":Color(0.16,0.14,0.16),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.05,0.04,0.04)},
	{"arch":"NEGRO","name":"Surfer Costa Verde","desc":"Rashguard y boardshort. Baja a la Costa Verde.","skin":Color(0.42,0.27,0.17),"shirt":Color(0.10,0.45,0.55),"pants":Color(0.90,0.45,0.15),"hat":2,"hatc":Color(0.10,0.35,0.45),"hair":Color(0.05,0.04,0.03)},
	# CHINO - Asian-Peruvian (Nikkei / Tusan)
	{"arch":"CHINO","name":"Del Chifa","desc":"Polo simple y gorra. El chaufa sale en 5 minutos.","skin":Color(0.90,0.70,0.52),"shirt":Color(0.70,0.16,0.14),"pants":Color(0.18,0.18,0.20),"hat":1,"hatc":Color(0.70,0.16,0.14),"hair":Color(0.06,0.05,0.05)},
	{"arch":"CHINO","name":"Universitario","desc":"Hoodie, mochila, lentes. Estudia en la PUCP.","skin":Color(0.92,0.74,0.56),"shirt":Color(0.30,0.42,0.62),"pants":Color(0.22,0.26,0.36),"hat":3,"hatc":Color(0.12,0.12,0.14),"hair":Color(0.07,0.06,0.05)},
	{"arch":"CHINO","name":"De la Bodega","desc":"Camisa abotonada, pantalon de vestir. Fia a los vecinos.","skin":Color(0.86,0.64,0.46),"shirt":Color(0.78,0.84,0.88),"pants":Color(0.32,0.30,0.34),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.10,0.08,0.06)},
	# CHARAPA - from the Amazon (Iquitos)
	{"arch":"CHARAPA","name":"Guia del Rio","desc":"Camisa quick-dry, cargo, botas. Del Amazonas a Lima.","skin":Color(0.58,0.38,0.24),"shirt":Color(0.30,0.55,0.35),"pants":Color(0.45,0.42,0.30),"hat":1,"hatc":Color(0.30,0.45,0.28),"hair":Color(0.06,0.05,0.04)},
	{"arch":"CHARAPA","name":"Estudiante en Lima","desc":"Polo de colores, jean, mochila. Extrana el juane.","skin":Color(0.64,0.44,0.30),"shirt":Color(0.95,0.70,0.15),"pants":Color(0.20,0.28,0.48),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.05,0.04,0.04)},
	{"arch":"CHARAPA","name":"Hincha Verde","desc":"Camiseta verde y blanca, short, gorra.","skin":Color(0.52,0.34,0.21),"shirt":Color(0.14,0.55,0.28),"pants":Color(0.94,0.94,0.94),"hat":2,"hatc":Color(0.14,0.45,0.24),"hair":Color(0.06,0.05,0.04)},
	# CHOLA - Lima, barrio y cancha
	{"arch":"CHOLA","name":"La Casera","desc":"Casera, ¿qué va a llevar? Falda, trenzas y mandil del mercado.","skin":Color(0.60,0.40,0.26),"shirt":Color(0.85,0.35,0.55),"pants":Color(0.45,0.20,0.55),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.06,0.04,0.04),"style":"chola"},
	{"arch":"CHOLA","name":"La Cobradora","desc":"¡Sube, sube, al fondo hay sitio! Gorra y chaleco de combi.","skin":Color(0.55,0.36,0.22),"shirt":Color(0.95,0.75,0.15),"pants":Color(0.18,0.22,0.42),"hat":1,"hatc":Color(0.85,0.25,0.20),"hair":Color(0.07,0.05,0.04),"style":"chola"},
	{"arch":"CHOLA","name":"La Hincha","desc":"Camiseta blanquirroja y vincha. ¡Arriba Perú, carajo!","skin":Color(0.64,0.44,0.30),"shirt":Color(0.92,0.92,0.90),"pants":Color(0.80,0.14,0.16),"hat":2,"hatc":Color(0.80,0.14,0.16),"hair":Color(0.05,0.04,0.03),"style":"chola"},
	# ANDES - sierra peruana
	{"arch":"ANDES","name":"El del Chullo","desc":"Chullo de colores y poncho. Del Cusco a San Miguel, pe.","skin":Color(0.58,0.38,0.24),"shirt":Color(0.72,0.22,0.18),"pants":Color(0.30,0.24,0.20),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.06,0.05,0.04),"style":"andes"},
	{"arch":"ANDES","name":"La Andina","desc":"Pollera, manta y sombrero. Papa, quinua y puntería, causa.","skin":Color(0.62,0.42,0.28),"shirt":Color(0.85,0.30,0.45),"pants":Color(0.55,0.18,0.35),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.05,0.04,0.04),"style":"andina"},
	{"arch":"ANDES","name":"El Minero","desc":"Casco, chaleco y botas. Baja de la mina directo a la cabina.","skin":Color(0.52,0.34,0.21),"shirt":Color(0.90,0.55,0.12),"pants":Color(0.24,0.24,0.26),"hat":4,"hatc":Color(0.95,0.85,0.15),"hair":Color(0.06,0.05,0.04),"style":"andes"},
	# ESPECIALES - parodia meme de cabina (sin afiliación oficial)
	{"arch":"ESPECIAL","name":"El G-Man","desc":"Terno, corbata y maletín. Despierta, causa... despierta y huele la garúa.","skin":Color(0.86,0.68,0.54),"shirt":Color(0.22,0.28,0.42),"pants":Color(0.18,0.20,0.26),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.16,0.14,0.12),"style":"gman"},
	{"arch":"ESPECIAL","name":"Gordon el Físico","desc":"Traje naranja, lentes y pata de cabra. No habla, pero apunta.","skin":Color(0.88,0.66,0.50),"shirt":Color(0.92,0.45,0.10),"pants":Color(0.85,0.40,0.08),"hat":3,"hatc":Color(0.10,0.10,0.12),"hair":Color(0.30,0.18,0.08),"style":"gordon"},
	{"arch":"ESPECIAL","name":"Zombie de Cabina","desc":"Tres días sin dormir en la cabina. Cerebros... y chaufa.","skin":Color(0.45,0.62,0.38),"shirt":Color(0.42,0.44,0.40),"pants":Color(0.28,0.30,0.34),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.10,0.12,0.08),"style":"zombie"},
	{"arch":"ESPECIAL","name":"Barney el Guachimán","desc":"Guachimán de la cuadra, casco y chaleco. ¡Alto ahí, pe!","skin":Color(0.80,0.58,0.42),"shirt":Color(0.18,0.30,0.55),"pants":Color(0.14,0.18,0.30),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.12,0.08,0.05),"style":"barney"},
	{"arch":"ESPECIAL","name":"Policía PNP","desc":"Uniforme verde de la comisaría de San Miguel. ¡Documentos!","skin":Color(0.62,0.42,0.28),"shirt":Color(0.14,0.38,0.22),"pants":Color(0.12,0.32,0.19),"hat":1,"hatc":Color(0.12,0.34,0.20),"hair":Color(0.06,0.05,0.04),"style":"policia"},
	{"arch":"ESPECIAL","name":"Dino","desc":"Disfraz de dinosaurio de la Costa Verde. Ruge en español.","skin":Color(0.35,0.72,0.30),"shirt":Color(0.30,0.68,0.28),"pants":Color(0.26,0.60,0.24),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.20,0.55,0.20),"style":"dino"},
	{"arch":"ESPECIAL","name":"Keiko","desc":"Blazer naranja de campaña (parodia). ¡Vamos por el respawn!","skin":Color(0.90,0.70,0.54),"shirt":Color(0.95,0.48,0.10),"pants":Color(0.20,0.20,0.24),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.08,0.06,0.05),"style":"keiko"},
	{"arch":"ESPECIAL","name":"Alan","desc":"Terno y sonrisa de mitin (parodia). El respawn es aprista.","skin":Color(0.86,0.64,0.48),"shirt":Color(0.24,0.26,0.34),"pants":Color(0.20,0.22,0.28),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.55,0.52,0.50),"style":"alan"},
	{"arch":"ESPECIAL","name":"Papa León XIV","desc":"Sotana blanca y solideo (parodia con respeto). Bendice el servidor.","skin":Color(0.88,0.68,0.54),"shirt":Color(0.96,0.95,0.92),"pants":Color(0.94,0.93,0.90),"hat":0,"hatc":Color(0,0,0),"hair":Color(0.80,0.78,0.75),"style":"papa"},
]

# --- Weapons: PNP arsenal + molotov / crowbar / gravity gun / sniper ---
# dmg, rpm, mag, reserve, auto, pellets, spread(deg), recoil(deg/shot), reload(s), sound, move speed
var WEAPONS := {
	"knife":{"name":"Cuchillo (knife)","dmg":55,"rpm":130,"mag":0,"res":0,"auto":false,"pellets":1,"spread":0.0,"recoil":0.3,"reload":0.0,"sound":"knife_swing","speed":7.2,"melee":true},
	"crowbar":{"name":"Pata de Cabra (crowbar)","dmg":55,"rpm":110,"mag":0,"res":0,"auto":false,"pellets":1,"spread":0.0,"recoil":0.4,"reload":0.0,"sound":"crowbar","speed":7.0,"melee":true},
	"beretta":{"name":"Beretta 92FS 9mm","dmg":26,"rpm":400,"mag":15,"res":60,"auto":false,"pellets":1,"spread":0.45,"recoil":0.55,"reload":1.9,"sound":"shot_pistol","speed":6.7},
	"sig":{"name":"SIG Sauer 9mm","dmg":28,"rpm":420,"mag":15,"res":60,"auto":false,"pellets":1,"spread":0.4,"recoil":0.5,"reload":1.8,"sound":"shot_pistol","speed":6.7},
	"star":{"name":"Star 30M 9mm","dmg":25,"rpm":380,"mag":15,"res":45,"auto":false,"pellets":1,"spread":0.55,"recoil":0.6,"reload":2.1,"sound":"shot_pistol","speed":6.7},
	"revolver38":{"name":"Revolver .38 SPL","dmg":34,"rpm":200,"mag":6,"res":30,"auto":false,"pellets":1,"spread":0.5,"recoil":0.9,"reload":2.6,"sound":"shot_revolver","speed":6.7},
	"sw357":{"name":"S&W Modelo 19-5 .357","dmg":46,"rpm":170,"mag":6,"res":24,"auto":false,"pellets":1,"spread":0.45,"recoil":1.3,"reload":2.8,"sound":"shot_revolver","speed":6.6},
	"mp5":{"name":"HK MP5","dmg":26,"rpm":800,"mag":30,"res":90,"auto":true,"pellets":1,"spread":0.65,"recoil":0.32,"reload":2.2,"sound":"shot_smg","speed":6.4},
	"mgp":{"name":"MGP (subfusil peruano)","dmg":25,"rpm":750,"mag":32,"res":96,"auto":true,"pellets":1,"spread":0.75,"recoil":0.36,"reload":2.3,"sound":"shot_smg","speed":6.4},
	"arad":{"name":"IWI ARAD-5 5.56","dmg":33,"rpm":700,"mag":30,"res":90,"auto":true,"pellets":1,"spread":0.38,"recoil":0.58,"reload":2.4,"sound":"shot_rifle","speed":6.0},
	"akm":{"name":"AKM-65 7.62","dmg":36,"rpm":600,"mag":30,"res":90,"auto":true,"pellets":1,"spread":0.45,"recoil":0.80,"reload":2.5,"sound":"shot_rifle","speed":6.0},
	"m16":{"name":"Colt M16A2 5.56","dmg":32,"rpm":750,"mag":30,"res":90,"auto":true,"pellets":1,"spread":0.34,"recoil":0.52,"reload":2.3,"sound":"shot_rifle","speed":6.0},
	"g3":{"name":"HK G3 7.62x51","dmg":44,"rpm":550,"mag":20,"res":60,"auto":true,"pellets":1,"spread":0.36,"recoil":0.95,"reload":2.7,"sound":"shot_rifle","speed":5.7},
	"m60":{"name":"M60","dmg":38,"rpm":550,"mag":100,"res":100,"auto":true,"pellets":1,"spread":0.9,"recoil":0.7,"reload":4.5,"sound":"shot_rifle","speed":5.3},
	"rpd":{"name":"RPD","dmg":35,"rpm":650,"mag":75,"res":75,"auto":true,"pellets":1,"spread":0.85,"recoil":0.65,"reload":4.0,"sound":"shot_rifle","speed":5.4},
	"shotgun":{"name":"Escopeta 12 GA","dmg":9,"rpm":65,"mag":6,"res":24,"auto":false,"pellets":8,"spread":3.2,"recoil":2.2,"reload":3.0,"sound":"shot_shotgun","speed":6.2},
	"gl40":{"name":"Lanzagranadas 40mm","dmg":70,"rpm":60,"mag":1,"res":6,"auto":false,"pellets":1,"spread":0.3,"recoil":1.8,"reload":2.8,"sound":"shot_shotgun","speed":5.8,"proj":"grenade"},
	"paintball":{"name":"Paintball .68 (antimotines)","dmg":12,"rpm":500,"mag":40,"res":120,"auto":true,"pellets":1,"spread":1.0,"recoil":0.18,"reload":2.0,"sound":"paintball","speed":6.5,"proj":"paint"},
	"sniper":{"name":"Francotirador (sniper)","dmg":95,"rpm":40,"mag":5,"res":20,"auto":false,"pellets":1,"spread":0.05,"recoil":2.6,"reload":3.2,"sound":"shot_sniper","speed":5.6,"zoom":true},
	"he":{"name":"Granada HE","dmg":90,"rpm":50,"mag":1,"res":0,"auto":false,"pellets":1,"spread":0.5,"recoil":0.5,"reload":0.0,"sound":"grenade_throw","speed":6.6,"proj":"he"},
	"flash":{"name":"Flashbang","dmg":0,"rpm":50,"mag":1,"res":0,"auto":false,"pellets":1,"spread":0.5,"recoil":0.5,"reload":0.0,"sound":"grenade_throw","speed":6.6,"proj":"flash"},
	"molotov":{"name":"Molotov","dmg":14,"rpm":50,"mag":1,"res":0,"auto":false,"pellets":1,"spread":0.5,"recoil":0.5,"reload":1.2,"sound":"molotov","speed":6.4,"proj":"molotov"},
	"gravity":{"name":"Gravity Gun","dmg":40,"rpm":90,"mag":0,"res":0,"auto":false,"pellets":1,"spread":0.0,"recoil":0.3,"reload":0.0,"sound":"gravity","speed":6.4,"gravity":true},
}

# CS 1.6 slots: 1 primary, 2 secondary, 3 knife/crowbar, 4 ONE grenade, 5 special
const SLOT_OF := {"mp5":0,"mgp":0,"arad":0,"akm":0,"m16":0,"g3":0,"m60":0,"rpd":0,"shotgun":0,"gl40":0,"paintball":0,"sniper":0,
	"beretta":1,"sig":1,"star":1,"revolver38":1,"sw357":1,"knife":2,"crowbar":2,"he":3,"flash":3,"molotov":3,"gravity":4}
const SLOT_NAMES := ["Primaria","Secundaria","Cuchillo/Pata","Granada","Especial"]
# Random ground guns: weighted pool (common PNP guns often, power weapons rare)
# v0.6: gravity gun RARE/OP - NOT in random pool. One rooftop spawn (90s) + 5% NPC loot.
const RANDOM_POOL := ["beretta","sig","star","revolver38","mp5","mgp","mp5","mgp","arad","akm","m16","shotgun","shotgun",
	"sw357","g3","paintball","he","flash","molotov","he","flash","molotov","sniper","m60","rpd","gl40"]
# NPC street-food loot weights sum to 100 = exact %: armor 15%, gravity 5% (Percy 2026-12-18)
const NPC_LOOT := [["health",26],["armor",15],["he",7],["flash",7],["molotov",6],["mp5",6],["akm",5],["shotgun",5],["beretta",5],["sw357",4],["sniper",3],["mgp",3],["arad",3],["gravity",5]]
const MUSIC_OPTIONS := [
	{"name":"Cumbia","file":"music_cumbia"},{"name":"Salsa","file":"music_salsa"},
	{"name":"Reggaeton","file":"music_reggaeton"},{"name":"Peru Rock","file":"music_peru_rock"},
	{"name":"Peru Pop","file":"music_peru_pop"},{"name":"Sin musica","file":""}]
const MAP_OPTIONS := ["cs_sanmiguel","cs_miraflores (pronto)","cs_callao (pronto)"]

var DIFFICULTY := [
	{"name":"Novato","react":0.65,"aim_deg":3.2,"burst":4,"dmg_mul":0.55,"speed":4.6},
	{"name":"Casual","react":0.45,"aim_deg":2.0,"burst":6,"dmg_mul":0.75,"speed":5.2},
	{"name":"Regular","react":0.32,"aim_deg":1.2,"burst":8,"dmg_mul":0.9,"speed":5.7},
	{"name":"Veterano","react":0.22,"aim_deg":0.7,"burst":12,"dmg_mul":1.0,"speed":6.1},
	{"name":"PNP Elite","react":0.15,"aim_deg":0.4,"burst":16,"dmg_mul":1.1,"speed":6.4},
]
const BOT_NAMES := ["Causa","Chato","Flaco","Gordo","Loco","Tio","Primo","Vecino","Sereno","Motero","Bodeguero","Cancha","Pando","Costanera","Tottus","Sodimac","Comisaria","Arena1","Malecon","Brigida","Silva","Ochoa","RivaAguero","Liendo","Cuzco","Arica","Moore","Miramar","Venus","Tungasuca","Manco","Paz"]

var rng := RandomNumberGenerator.new()
var mats := {}
var selected_char := 0
var player_name := "MasterBruce"
var bot_count := 11
var difficulty := 2
var quality := 0 # 0 potato 1 low 2 medium
var in_game := false
var is_host := true
var net_mode := "single"

var player: CharacterBody3D
var camera: Camera3D
var viewmodel: Node3D
var health := 100.0
var armor := 0.0
var alive := true
var respawn_t := 0.0
var inventory: Array = ["","beretta","crowbar","",""] # slots 1..5
var melee_choice := "crowbar"
var music_idx := 0
var map_idx := 0
var step_dist := 0.0
var step_alt := false
var blind_t := 0.0
var hit_slow_t := 0.0
var hit_slow_factor := 1.0 # CS tagging: getting shot slows movement, shotgun most
var server_public := true
var room_name := "Cabina de MasterBruce"
var bots_enabled := true # false = host selected "sin bots": never fill/refill
var next_bot_i := 0
var ammo := {}
var cur := 1
var fire_cd := 0.0
var reload_t := 0.0
var recoil_pitch := 0.0
var spray := 0
var spray_idle := 0.0
var pitch := 0.0
var yaw := 0.0
var scoped := false
var held_prop: RigidBody3D = null
var kills := 0
var deaths := 0
var scores := {}

var bots: Array = []
var npcs: Array = []
var roof_spots: Array = []
var player_spawns: Array = []
var remotes := {}
var pickups: Array = []
var projectiles: Array = []
var fires: Array = []
var tracers: Array = []
var props: Array = []
var spawns: Array = []
var waypoints: Array = []
var time_in_game := 0.0
var voice_t := 8.0
var mouse_prev := false

var menu: Control
var hud: Control
var hud_label: Label
var feed_label: Label
var score_label: Label
var hitmarker: Label
var scope_rect: ColorRect
var char_desc: Label
var char_buttons: Array = []
var name_edit: LineEdit
var ip_edit: LineEdit
var bots_slider: HSlider
var bots_label: Label
var diff_opt: OptionButton
var qual_opt: OptionButton
var music_opt: OptionButton
var map_opt: OptionButton
var melee_opt: OptionButton
var server_opt: OptionButton
var bots_mode_opt: OptionButton
var room_edit: LineEdit
var flash_rect: ColorRect
var feed_lines: Array = []

var music_player: AudioStreamPlayer
var ambient_player: AudioStreamPlayer
var sfx_pool: Array = []
var sfx_i := 0
var audio_cache := {}

func _ready() -> void:
	rng.randomize()
	_load_username()
	_make_materials()
	_setup_audio()
	_build_environment()
	_build_map()
	_build_player()
	_build_menu()
	_build_hud()
	reset_ammo()
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)
	apply_music(-14.0)
	ambient_player.play()
	if "--autotest" in OS.get_cmdline_user_args():
		bot_count = 32; bots_slider.value = 32
		start_game("single")
		print("AUTOTEST started bots=", bots.size(), " pickups=", pickups.size(), " chars=", CHARACTERS.size(), " weapons=", WEAPONS.size())
		# slot/grenade/music assertions
		assert(inventory.size() == 5 and inventory[1] == "beretta" and inventory[2] in ["knife","crowbar"])
		_give_pickup("akm"); assert(inventory[0] == "akm")
		_give_pickup("mp5"); assert(inventory[0] == "mp5") # primary replaces, no dual primary
		_give_pickup("flash"); assert(inventory[3] == "flash")
		_give_pickup("molotov"); assert(inventory[3] == "molotov") # ONE grenade only
		_give_pickup("knife"); assert(inventory[2] == "knife")
		for i in MUSIC_OPTIONS.size():
			music_idx = i; apply_music(-30.0)
		music_idx = 0; apply_music(-22.0)
		var random_ids := {}
		for pk in pickups: random_ids[pk["id"]] = true
		print("AUTOTEST slots OK inventory=", inventory, " distinct_pickups=", random_ids.size(), " music_options=", MUSIC_OPTIONS.size())
		# v0.4 assertions: FFA rooftops, NPC vendors, rare armor/gravity, drop guns, username
		assert(not ("gravity" in RANDOM_POOL))
		assert(npcs.size() >= 8 and roof_spots.size() >= 5)
		var armor_fixed := 0; var gravity_fixed := 0
		for pk in pickups:
			if pk["id"] == "armor" and not pk.get("temp", false): armor_fixed += 1
			if pk["id"] == "gravity" and not pk.get("temp", false): gravity_fixed += 1
		assert(armor_fixed == 1 and gravity_fixed == 1)
		assert(_sanitize_username("  El Causa!!  ") == "El_Causa")
		assert(_sanitize_username("ab") == "Jugador")
		var before_pickups := pickups.size()
		_drop_weapon_at("akm", Vector3(0,0.8,0))
		assert(pickups.size() == before_pickups + 1 and pickups[pickups.size()-1].get("temp", false))
		var npc0: Dictionary = npcs[0]
		apply_damage(npc0["body"], 999.0, player_name)
		assert(not npc0["alive"] and pickups.size() > before_pickups + 1)
		print("AUTOTEST v0.4 OK npcs=", npcs.size(), " roofs=", roof_spots.size(), " armor_fixed=", armor_fixed, " gravity_fixed=", gravity_fixed, " username=", player_name)
		# v0.6: exact NPC loot %, hit-slow (shotgun most), bot fill/leave, 32 total
		var loot_total := 0; var loot_map := {}
		for e in NPC_LOOT: loot_total += int(e[1]); loot_map[e[0]] = int(e[1])
		assert(loot_total == 100 and loot_map["gravity"] == 5 and loot_map["armor"] == 15)
		assert(_hit_slow_for("shotgun").x < _hit_slow_for("akm").x and _hit_slow_for("akm").x < _hit_slow_for("beretta").x)
		assert(bots.size() == 31) # 32 players total incl. host
		_rebalance_bots(2); assert(bots.size() == 30) # human joins -> bot leaves
		_rebalance_bots(1); assert(bots.size() == 31) # human leaves -> bot rejoins
		bots_enabled = false; _rebalance_bots(1); assert(bots.size() == 0) # sin bots
		assert(spawns.size() >= 12 and waypoints.size() >= 20 and roof_spots.size() >= 8)
		print("AUTOTEST v0.7 map OK spawns=", spawns.size(), " waypoints=", waypoints.size())
		print("AUTOTEST v0.6 OK loot gravity=5% armor=15% shotgun_slow=", _hit_slow_for("shotgun"), " bot_fill OK")
		get_tree().create_timer(3.0).timeout.connect(func(): print("AUTOTEST done frames OK"); get_tree().quit())

func mat(color: Color) -> StandardMaterial3D:
	var key := color.to_html()
	if mats.has(key): return mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.roughness = 0.95
	mats[key] = m
	return m

func tex_mat(tex_name: String, uv := 6.0) -> StandardMaterial3D:
	var key := "tex_" + tex_name + str(uv)
	if mats.has(key): return mats[key]
	var m := StandardMaterial3D.new()
	var path := "res://assets/textures/" + tex_name + ".png"
	if ResourceLoader.exists(path):
		m.albedo_texture = load(path)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.uv1_scale = Vector3(uv, uv, uv)
	m.roughness = 1.0
	mats[key] = m
	return m

func _make_materials() -> void:
	pass

func _setup_audio() -> void:
	music_player = AudioStreamPlayer.new(); add_child(music_player)
	ambient_player = AudioStreamPlayer.new(); add_child(ambient_player)
	ambient_player.stream = load_audio("ambient_sanmiguel", true)
	ambient_player.volume_db = -20.0
	for i in 12:
		var p := AudioStreamPlayer.new(); add_child(p); sfx_pool.append(p)

func load_audio(a_name: String, loop := false) -> AudioStream:
	if audio_cache.has(a_name): return audio_cache[a_name]
	var path := "res://assets/audio/" + a_name + ".wav"
	var s: AudioStream = null
	if ResourceLoader.exists(path):
		s = load(path)
		if loop and s is AudioStreamWAV:
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_end = int(s.get_length() * s.mix_rate)
	audio_cache[a_name] = s
	return s

func play_music(a_name: String, vol := -14.0) -> void:
	var s := load_audio(a_name, true)
	if s:
		music_player.stream = s; music_player.volume_db = vol; music_player.play()

func apply_music(vol := -16.0) -> void:
	var f: String = MUSIC_OPTIONS[music_idx]["file"]
	if f == "":
		music_player.stop()
	else:
		play_music(f, vol)

func sfx(a_name: String, vol := -6.0, pitch_mul := 1.0) -> void:
	var s := load_audio(a_name)
	if not s: return
	var p: AudioStreamPlayer = sfx_pool[sfx_i]; sfx_i = (sfx_i + 1) % sfx_pool.size()
	p.stream = s; p.volume_db = vol; p.pitch_scale = pitch_mul * rng.randf_range(0.94, 1.06); p.play()

func sfx3d(a_name: String, pos: Vector3, vol := -8.0) -> void:
	var s := load_audio(a_name)
	if not s: return
	var p := AudioStreamPlayer3D.new()
	p.stream = s; p.volume_db = vol; p.max_distance = 70.0; p.unit_size = 6.0
	p.pitch_scale = rng.randf_range(0.94, 1.06)
	add_child(p); p.global_position = pos; p.play()
	p.finished.connect(p.queue_free)

func voice_line(idx := -1) -> void:
	if idx < 0: idx = rng.randi_range(1, 10)
	var s := load_audio("voice/voice_" + str(idx))
	if not s: return
	var p: AudioStreamPlayer = sfx_pool[sfx_i]; sfx_i = (sfx_i + 1) % sfx_pool.size()
	p.stream = s; p.volume_db = -10.0; p.pitch_scale = rng.randf_range(0.9, 1.1); p.play()

func _build_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.66, 0.70, 0.74) # Lima winter garua sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.78, 0.80)
	env.ambient_light_energy = 0.85
	env.fog_enabled = true
	env.fog_light_color = Color(0.66, 0.70, 0.74)
	env.set("fog_density", 0.012)
	env.set("fog_depth_begin", 35.0)
	env.set("fog_depth_end", 220.0)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = env
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -35, 0)
	sun.light_energy = 1.05
	sun.shadow_enabled = quality > 0
	sun.directional_shadow_max_distance = 90.0
	add_child(sun)

# ---------- map building helpers ----------
func box(pos: Vector3, size: Vector3, material: Material, collide := true, parent: Node = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = size; mi.mesh = bm
	mi.material_override = material
	mi.position = pos
	(parent if parent else self).add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		body.collision_layer = 1; body.collision_mask = 0
		var cs := CollisionShape3D.new()
		var shape := BoxShape3D.new(); shape.size = size; cs.shape = shape
		body.add_child(cs); body.position = pos
		(parent if parent else self).add_child(body)
	return mi

func sign3d(text: String, pos: Vector3, color: Color, size := 96, rot_y := 0.0) -> void:
	var l := Label3D.new()
	l.text = text; l.font_size = size; l.modulate = color
	l.outline_size = 12; l.outline_modulate = Color(0,0,0,0.85)
	l.position = pos; l.rotation_degrees.y = rot_y
	l.billboard = BaseMaterial3D.BILLBOARD_DISABLED
	add_child(l)

func tree(pos: Vector3, palm := false) -> void:
	box(pos + Vector3(0,1.4,0), Vector3(0.28,2.8,0.28), mat(Color(0.36,0.26,0.16)))
	var top := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 1.5 if not palm else 1.9; sm.height = 2.4 if not palm else 1.0
	sm.radial_segments = 7; sm.rings = 4
	top.mesh = sm; top.material_override = mat(Color(0.20,0.42,0.18))
	top.position = pos + Vector3(0,3.4,0)
	add_child(top)

func car(pos: Vector3, color: Color, rot_y := 0.0) -> void:
	var holder := Node3D.new(); holder.position = pos; holder.rotation_degrees.y = rot_y; add_child(holder)
	box(Vector3(0,0.55,0), Vector3(1.8,0.65,4.2), mat(color), true, holder)
	box(Vector3(0,1.05,-0.2), Vector3(1.6,0.55,2.0), mat(Color(0.12,0.16,0.20)), true, holder) # cabin collides: jump car->roof
	for wx in [-0.8,0.8]:
		for wz in [-1.35,1.35]:
			var w := MeshInstance3D.new()
			var cm := CylinderMesh.new(); cm.top_radius = 0.34; cm.bottom_radius = 0.34; cm.height = 0.24; cm.radial_segments = 8
			w.mesh = cm; w.material_override = mat(Color(0.08,0.08,0.08))
			w.rotation_degrees.z = 90; w.position = Vector3(wx,0.34,wz); holder.add_child(w)

func crate(pos: Vector3, s := 1.0) -> void:
	var rb := RigidBody3D.new()
	rb.collision_layer = 1; rb.collision_mask = 1
	rb.mass = 8.0 * s
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = Vector3.ONE * s; mi.mesh = bm
	mi.material_override = tex_mat("wood", 1.0)
	rb.add_child(mi)
	var cs := CollisionShape3D.new()
	var shape := BoxShape3D.new(); shape.size = Vector3.ONE * s; cs.shape = shape
	rb.add_child(cs)
	rb.position = pos
	add_child(rb)
	props.append(rb)

# --- v0.4 FFA verticality: stairs/platforms/hide spots (static, potato) ---
func _platform(pos: Vector3, size: Vector3, color: Color) -> void:
	box(pos, size, mat(color))

func _stairs(from: Vector3, dir: Vector3, steps: int, rise := 1.05, run := 1.25, width := 1.7) -> Vector3:
	# crate-steps a player can jump (jump height ~1.07m): car -> crates -> roof
	for i in steps:
		var h := rise * float(i + 1)
		var pos := from + dir * (run * float(i)) + Vector3(0, h * 0.5, 0)
		var sz := Vector3(width, h, run) if absf(dir.z) > 0.5 else Vector3(run, h, width)
		box(pos, sz, tex_mat("wood", 1.0))
	return from + dir * (run * float(steps)) + Vector3(0, rise * float(steps), 0)

func _dumpster(pos: Vector3, rot_y := 0.0) -> void:
	var holder := Node3D.new(); holder.position = pos; holder.rotation_degrees.y = rot_y; add_child(holder)
	box(Vector3(0,0.65,0), Vector3(2.2,1.3,1.25), mat(Color(0.16,0.38,0.24)), true, holder)
	box(Vector3(0,1.38,-0.18), Vector3(2.25,0.14,0.95), mat(Color(0.12,0.30,0.19)), true, holder) # lid: step up
	box(Vector3(0,0.65,0.64), Vector3(1.8,0.5,0.04), mat(Color(0.92,0.78,0.22)), false, holder)

func _sandbags(pos: Vector3, rot_y := 0.0) -> void:
	var holder := Node3D.new(); holder.position = pos; holder.rotation_degrees.y = rot_y; add_child(holder)
	for row in 3:
		for i in 4:
			box(Vector3(-1.05 + i*0.7 + (0.18 if row==1 else 0.0), 0.22 + row*0.36, 0), Vector3(0.66,0.34,0.55), mat(Color(0.62,0.55,0.40)), true, holder)

func _bush(pos: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 1.15; sm.height = 1.7; sm.radial_segments = 7; sm.rings = 4
	mi.mesh = sm; mi.material_override = mat(Color(0.16,0.38,0.16)); mi.position = pos + Vector3(0,0.85,0)
	add_child(mi) # no collide: hide inside, shoot out (meme FFA)

func _food_cart(pos: Vector3, title: String, color: Color, rot_y := 0.0) -> void:
	var holder := Node3D.new(); holder.position = pos; holder.rotation_degrees.y = rot_y; add_child(holder)
	box(Vector3(0,0.95,0), Vector3(2.6,1.1,1.3), mat(Color(0.88,0.84,0.76)), true, holder)      # cart body
	box(Vector3(0,1.62,0), Vector3(2.7,0.14,1.45), mat(Color(0.55,0.58,0.60)), true, holder)     # counter (stand on it)
	box(Vector3(-1.15,2.25,0), Vector3(0.09,1.35,0.09), mat(Color(0.30,0.30,0.32)), false, holder)
	box(Vector3(1.15,2.25,0), Vector3(0.09,1.35,0.09), mat(Color(0.30,0.30,0.32)), false, holder)
	box(Vector3(0,2.98,0), Vector3(3.3,0.14,2.1), mat(color), true, holder)                       # umbrella/roof: sniper perch
	for wx in [-0.95,0.95]:
		var w := MeshInstance3D.new()
		var cm := CylinderMesh.new(); cm.top_radius = 0.30; cm.bottom_radius = 0.30; cm.height = 0.16; cm.radial_segments = 8
		w.mesh = cm; w.material_override = mat(Color(0.10,0.10,0.11)); w.rotation_degrees.x = 90
		w.position = Vector3(wx,0.30,0.62); holder.add_child(w)
	# grill/food blocks + jars (anticuchos/emoliente look)
	for i in 5:
		box(Vector3(-0.95 + i*0.42, 1.78, 0.32), Vector3(0.30,0.14,0.42), mat(Color(0.45,0.22,0.12) if i%2==0 else Color(0.92,0.72,0.30)), false, holder)
	for i in 3:
		box(Vector3(0.72 + i*0.34, 1.88, -0.38), Vector3(0.26,0.42,0.26), mat([Color(0.92,0.55,0.15),Color(0.85,0.25,0.30),Color(0.55,0.75,0.30)][i]), false, holder)
	var l := Label3D.new()
	l.text = title; l.font_size = 52; l.modulate = Color(1,0.92,0.55); l.outline_size = 10
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position = Vector3(0,3.55,0); holder.add_child(l)


func _road(a: Vector2, b: Vector2, width: float, material: Material) -> void:
	# flat rotated road strip between two map points (x,z), no collision
	var mid := (a + b) * 0.5
	var length := a.distance_to(b)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = Vector3(width, 0.06, length); mi.mesh = bm
	mi.material_override = material
	mi.position = Vector3(mid.x, 0.03, mid.y)
	mi.rotation.y = atan2(b.x - a.x, b.y - a.y)
	add_child(mi)

func _street_sign(text: String, pos: Vector3, rot_y := 0.0) -> void:
	box(pos + Vector3(0,1.5,0), Vector3(0.12,3.0,0.12), mat(Color(0.35,0.37,0.40)), false)
	sign3d(text, pos + Vector3(0,3.3,0), Color(0.15,0.45,0.25), 44, rot_y)

func _houses(x0: float, x1: float, z0: float, z1: float, seed_off: int) -> void:
	# Pando/Miramar residential blocks: 3-floor houses, garages, awnings, barred windows
	var cols := ["brick_pink","brick_blue","stucco","brick_pink","stucco","brick_blue"]
	var hi := seed_off
	var hx := x0
	while hx <= x1:
		var hz := z0
		while hz <= z1:
			if (hi * 7) % 5 != 0: # gaps = parques/pasajes, not solid walls
				var h := 7.0 + float((hi * 7) % 3) * 1.4
				box(Vector3(hx,h/2,hz), Vector3(7.6,h,7.2), tex_mat(cols[hi % 6], 4.0))
				box(Vector3(hx,h+0.3,hz), Vector3(8.3,0.6,7.9), tex_mat("roof", 4.0))
				box(Vector3(hx-1.8,1.5,hz+3.68), Vector3(3.2,3.0,0.16), mat(Color(0.32,0.17,0.12)), false)
				box(Vector3(hx,h*0.52,hz+4.0), Vector3(7.8,0.22,1.0), mat(Color(0.72,0.48,0.34)), false)
				for wy in [0.62,0.85]:
					box(Vector3(hx-1.9,h*wy,hz+3.68), Vector3(2.1,1.5,0.14), mat(Color(0.13,0.17,0.21)), false)
					box(Vector3(hx+1.9,h*wy,hz+3.68), Vector3(2.1,1.5,0.14), mat(Color(0.13,0.17,0.21)), false)
			hi += 1; hz += 10.5
		hx += 10.0

func _build_map() -> void:
	# cs_sanmiguel v0.7 REBUILD from real geography (geocoded 2026-12-18, compressed ~1u=12m,
	# north = -Z, east = +X). Origin = Av. Brigida Silva de Ochoa x Av. La Marina.
	# Real anchors: Tottus/Sodimac Av. La Marina 2355 SW of that corner; Plaza San Miguel
	# Av. La Marina 2000 NE (between La Marina/Universitaria/Riva Aguero), Cineplanet on
	# Jr. Mantaro NW side, Wong east/Universitaria side; Arca Parro 271 + Manuel Estacio 175
	# south in Urb. Pando/Miramar; Libreria San Miguel Jr. Francisco Bolognesi 887 far east;
	# Comisaria PNP Av. Costanera 400; Arena 1 Costa Verde below the cliff, SW.
	box(Vector3(32,-0.5,42), Vector3(165,1,150), tex_mat("concrete", 34.0)) # city ground, z -33..117
	# --- street grid (real relative positions/intersections) ---
	_road(Vector2(-42,-16), Vector2(78,14), 11, tex_mat("asphalt",20.0))      # Av. La Marina (diagonal NW-SE)
	_road(Vector2(0,-6), Vector2(-9,102), 10, tex_mat("asphalt",18.0))        # Av. Brigida Silva de Ochoa (N-S, leve SW)
	_road(Vector2(9,30), Vector2(7,100), 7, tex_mat("asphalt",14.0))          # Ca. Manuel Estacio
	_road(Vector2(-12,32), Vector2(-14,92), 7, tex_mat("asphalt",14.0))       # Ca. Alberto Arca Parro
	_road(Vector2(-30,28), Vector2(62,34), 8, tex_mat("asphalt",16.0))        # Av. Jose de la Riva Aguero
	_road(Vector2(-28,50), Vector2(100,54), 7, tex_mat("asphalt",16.0))       # Av. Lima / Prol. Lima
	_road(Vector2(-26,70), Vector2(58,72), 6, tex_mat("asphalt",14.0))        # Prol. Cuzco
	_road(Vector2(-30,90), Vector2(70,96), 9, tex_mat("asphalt",18.0))        # Av. La Paz
	_road(Vector2(-44,106), Vector2(108,106), 10, tex_mat("asphalt",22.0))    # Av. Costanera (malecon)
	_road(Vector2(56,-30), Vector2(50,104), 11, tex_mat("asphalt",20.0))      # Av. Universitaria (east of Plaza)
	_road(Vector2(87,26), Vector2(87,92), 7, tex_mat("asphalt",14.0))         # Jr. Francisco Bolognesi
	_road(Vector2(58,66), Vector2(104,66), 6, tex_mat("asphalt",12.0))        # Prol. Ayacucho (cruza Bolognesi)
	_road(Vector2(24,-24), Vector2(58,-18), 6, tex_mat("asphalt",12.0))       # Jr. Mantaro (Cineplanet)
	_road(Vector2(-24,34), Vector2(-26,100), 6, tex_mat("asphalt",12.0))      # Ca. Diego Quispe Tito / Pando oeste
	_road(Vector2(20,34), Vector2(18,98), 6, tex_mat("asphalt",12.0))         # pasaje Pando este
	_road(Vector2(70,30), Vector2(70,96), 6, tex_mat("asphalt",12.0))         # San Miguelito
	# median + yellow curbs on Brigida Silva
	_road(Vector2(-1,2), Vector2(-8,98), 1.8, tex_mat("grass",16.0))
	_street_sign("Av. Brigida Silva de Ochoa", Vector3(4,0,4), 90)
	_street_sign("Av. La Marina", Vector3(-6,0,-8))
	_street_sign("Ca. Manuel Estacio", Vector3(12,0,36), 90)
	_street_sign("Ca. Alberto Arca Parro", Vector3(-8,0,38), 90)
	_street_sign("Av. Jose de la Riva Aguero", Vector3(14,0,27))
	_street_sign("Av. Universitaria", Vector3(60,0,20), 90)
	_street_sign("Jr. Francisco Bolognesi", Vector3(91,0,60), 90)
	_street_sign("Av. Costanera", Vector3(-18,0,101))
	_street_sign("Av. La Paz", Vector3(24,0,88))
	sign3d("URB. PANDO", Vector3(-2,7,44), Color(1,0.92,0.6), 80)
	sign3d("SAN MIGUEL - LIMA", Vector3(30,9,-28), Color(1,1,1), 72)

	# === OPEN PLAZA LA MARINA: TOTTUS + SODIMAC = ONE BUILDING (SW of La Marina x Brigida) ===
	box(Vector3(-16,5.5,15), Vector3(25,11,27), tex_mat("metal_gray", 12.0))   # ONE building
	for i in range(-6,7):
		box(Vector3(-3.4,4.6,15+i*2.0), Vector3(0.14,7.4,0.28), mat(Color(0.52,0.55,0.58)), false) # corrugated ribs, east facade
	box(Vector3(-16,11.35,15), Vector3(28,0.7,30), mat(Color(0.30,0.31,0.33))) # flat overhang roof
	box(Vector3(-3.3,9.6,15), Vector3(0.35,2.0,26), mat(Color(0.42,0.52,0.56)), false) # upper glass band
	box(Vector3(-3.4,2.4,8), Vector3(0.3,4.8,10), mat(Color(0.14,0.20,0.22)), false)    # Tottus entrance (north)
	box(Vector3(-3.4,2.4,22), Vector3(0.3,4.8,10), mat(Color(0.14,0.20,0.22)), false)   # Sodimac entrance (south)
	box(Vector3(-2.4,5.1,8), Vector3(2.2,0.25,11), mat(Color(0.25,0.65,0.32)), false)
	box(Vector3(-2.4,5.1,22), Vector3(2.2,0.25,11), mat(Color(0.85,0.30,0.22)), false)
	sign3d("TOTTUS", Vector3(-3.0,7.6,8), Color(0.30,0.85,0.38), 170, 90)
	sign3d("SODIMAC", Vector3(-3.0,7.9,22), Color(0.92,0.34,0.26), 160, 90)
	sign3d("HOMECENTER", Vector3(-3.0,6.2,22), Color(0.22,0.48,0.95), 100, 90)
	sign3d("OPEN PLAZA LA MARINA - Av. La Marina 2355", Vector3(-16,13,1), Color(1,1,1), 52)
	for i in range(-6,7): # black iron fence + hedge + parking east side
		if i in [-1,0,1]: continue
		box(Vector3(-1.2,1.35,15+i*2.0), Vector3(0.10,2.7,0.10), mat(Color(0.07,0.07,0.08)), false)
	box(Vector3(-0.4,0.55,15), Vector3(0.9,1.1,25), mat(Color(0.20,0.42,0.20)), false)
	car(Vector3(1.5,0,6), Color(0.78,0.72,0.62), 4); car(Vector3(1.5,0,15), Color(0.88,0.88,0.90), -2); car(Vector3(1.5,0,24), Color(0.32,0.36,0.42), 2)
	# hostal/chifa/bodega across Brigida (east side, Street View)
	box(Vector3(8,4.5,14), Vector3(9,9,11), tex_mat("stucco", 6.0))
	box(Vector3(8,9.3,14), Vector3(10,0.6,12), tex_mat("roof", 6.0))
	sign3d("HOSTAL DORADO VIP", Vector3(3.4,7.5,14), Color(0.95,0.75,0.25), 52, -90)
	sign3d("CHIFA", Vector3(3.4,4.2,10), Color(0.92,0.30,0.22), 72, -90)
	sign3d("BODEGA - MENU", Vector3(3.4,3.0,18), Color(1,1,1), 48, -90)
	car(Vector3(4.5,0,26), Color(0.94,0.94,0.94), 0)

	# === PLAZA SAN MIGUEL (NE, Av. La Marina 2000, La Marina x Universitaria) ===
	box(Vector3(38,6,-8), Vector3(34,12,24), tex_mat("stucco", 10.0))
	box(Vector3(38,12.4,-8), Vector3(36,0.8,26), tex_mat("roof", 10.0))
	box(Vector3(21.2,3,-8), Vector3(0.4,6,16), mat(Color(0.30,0.42,0.50)), false) # glass front to La Marina/Brigida side
	sign3d("PLAZA SAN MIGUEL", Vector3(20.8,10,-8), Color(0.95,0.55,0.15), 110, -90)
	sign3d("WONG", Vector3(55.4,9,-4), Color(0.85,0.15,0.18), 130, 90)          # Wong east, Universitaria side
	sign3d("Cineplanet", Vector3(32,9,-20.4), Color(0.65,0.4,0.95), 96, 180)    # Cineplanet Jr. Mantaro, NW
	sign3d("Jr. Mantaro 356", Vector3(32,6.5,-20.4), Color(1,1,1), 44, 180)
	for i in 4: car(Vector3(26+i*7,0,7), [Color(0.8,0.3,0.25),Color(0.9,0.9,0.9),Color(0.3,0.4,0.6),Color(0.6,0.6,0.62)][i], 90)
	# combi on La Marina + mototaxis
	box(Vector3(12,1.7,2), Vector3(9,3.0,2.6), mat(Color(0.92,0.88,0.80)))
	box(Vector3(12,2.35,2), Vector3(8.6,0.9,2.65), mat(Color(0.16,0.30,0.45)), false)
	sign3d("COMBI - TODO SAN MIGUEL S/1.50", Vector3(12,3.8,0.6), Color(1,1,1), 40, 180)
	for i in 3:
		var mp := Vector3(-4 + i*6, 0, 34 + (i%2)*4)
		box(mp+Vector3(0,0.75,0), Vector3(1.4,1.5,2.4), mat([Color(0.9,0.75,0.15),Color(0.2,0.55,0.85),Color(0.85,0.3,0.25)][i]))
		box(mp+Vector3(0,1.65,0), Vector3(1.45,0.35,2.0), mat(Color(0.15,0.15,0.17)), false)

	# === URB. PANDO / MIRAMAR blocks between Brigida, Manuel Estacio, Arca Parro ===
	_houses(-21, -17, 40, 82, 0)          # west of Arca Parro
	_houses(-5, 3, 40, 82, 3)             # between Arca Parro and Manuel Estacio (el barrio)
	_houses(14, 42, 40, 82, 6)            # east of Manuel Estacio to Universitaria
	_houses(62, 80, 36, 84, 9)            # San Miguelito, west of Bolognesi
	_houses(94, 98, 36, 84, 12)           # east of Bolognesi
	box(Vector3(24,11,62), Vector3(11,22,11), tex_mat("stucco", 10.0)) # torre Manuel Estacio/Pando
	sign3d("PANDO ETAPA 2", Vector3(-2,6,58), Color(1,0.92,0.6), 56)
	box(Vector3(-2,0.06,46), Vector3(13,0.1,9), tex_mat("grass", 6.0), false)  # parque
	box(Vector3(-2,0.12,46), Vector3(10,0.06,6.5), mat(Color(0.22,0.55,0.30)), false) # cancha
	sign3d("CANCHA PANDO", Vector3(-2,4.2,41), Color(1,1,1), 56)
	# mercado stalls near Riva Aguero
	for i in 5:
		var sx := 16.0 + i * 5.5
		box(Vector3(sx,1.1,24), Vector3(3.4,2.2,2.2), tex_mat("wood", 2.0))
		box(Vector3(sx,2.55,24), Vector3(3.9,0.18,2.8), mat([Color(0.85,0.25,0.2),Color(0.2,0.5,0.85),Color(0.95,0.75,0.2),Color(0.3,0.7,0.35),Color(0.9,0.5,0.15)][i]), false)
	sign3d("MERCADO", Vector3(27,4.2,24), Color(1,0.9,0.5), 72)

	# === LIBRERIA SAN MIGUEL - Jr. Francisco Bolognesi 887 (grandpa's shop, Agente BBVA) ===
	box(Vector3(92,3.2,59), Vector3(8,6.4,9), tex_mat("stucco", 5.0))
	box(Vector3(92,6.7,59), Vector3(9,0.6,10), tex_mat("roof", 5.0))
	box(Vector3(87.9,1.8,59), Vector3(0.3,3.6,6), mat(Color(0.20,0.35,0.55)), false) # storefront to Bolognesi
	sign3d("LIBRERIA SAN MIGUEL", Vector3(87.6,5.4,59), Color(0.15,0.45,0.85), 64, -90)
	sign3d("Agente BBVA - Jr. Francisco Bolognesi 887", Vector3(87.6,4.1,59), Color(1,1,1), 36, -90)
	sign3d("Aqui toda tu lista escolar", Vector3(87.6,2.9,59), Color(1,0.9,0.5), 36, -90)

	# === COMISARIA PNP SAN MIGUEL - Av. Costanera 400 (north side, by La Paz) ===
	box(Vector3(-8,4,97), Vector3(17,8,13), tex_mat("stucco", 6.0))
	box(Vector3(-8,8.3,97), Vector3(18,0.6,14), mat(Color(0.16,0.34,0.22)))
	box(Vector3(-8,5.6,103.7), Vector3(13,1.6,0.3), mat(Color(0.16,0.42,0.26)), false)
	sign3d("COMISARIA PNP SAN MIGUEL - Av. Costanera 400", Vector3(-8,7.2,104), Color(0.35,0.95,0.45), 56)
	box(Vector3(2,3.2,102), Vector3(0.18,6.4,0.18), mat(Color(0.85,0.85,0.85)), false)
	box(Vector3(2.9,5.9,102), Vector3(1.7,1.0,0.06), mat(Color(0.85,0.12,0.16)), false)
	box(Vector3(2.9,5.9,102.02), Vector3(0.55,1.0,0.06), mat(Color(0.96,0.96,0.96)), false)
	car(Vector3(4,0,104), Color(0.16,0.34,0.22), 90); car(Vector3(-20,0,104), Color(0.92,0.92,0.92), 90)
	sign3d("PNP", Vector3(4,2.4,102.6), Color(1,1,1), 56)

	# === MALECON COSTANERA -> cliff -> COSTA VERDE sand -> Pacific, ends Magdalena del Mar (east) ===
	box(Vector3(32,0.06,112), Vector3(165,0.12,5), tex_mat("grass", 28.0), false)
	for i in range(-4,11): tree(Vector3(i*11,0,112), true)
	box(Vector3(32,0.55,114.5), Vector3(165,1.1,0.5), tex_mat("concrete", 28.0)) # malecon wall
	for step in 6: # cliff terraces down to the sand
		box(Vector3(32,-1.2-step*1.25,117+step*1.8), Vector3(165,1.2,2.2), tex_mat("sand", 28.0))
	box(Vector3(32,-8.4,132), Vector3(175,0.8,18), tex_mat("sand", 30.0))       # playa (walkable)
	box(Vector3(32,-8.8,148), Vector3(190,0.6,16), tex_mat("ocean", 24.0), false) # Pacifico
	# bajadas (stairs) malecon -> arena: Bertolotto west + east ramp
	_stairs(Vector3(-22,0,115), Vector3(0,0,1), 8, 1.0, 1.7, 4.0)
	_stairs(Vector3(44,0,115), Vector3(0,0,1), 8, 1.0, 1.7, 4.0)
	sign3d("BAJADA A LA COSTA VERDE", Vector3(-22,4,114), Color(0.7,0.95,1), 52)
	# Arena 1 on the sand below the cliff (SW, real position)
	box(Vector3(-22,-4.5,130), Vector3(26,7,12), tex_mat("metal_gray", 10.0))
	box(Vector3(-22,-0.8,130), Vector3(28,0.7,14), mat(Color(0.25,0.27,0.30)))
	sign3d("ARENA 1 - COSTA VERDE", Vector3(-22,1.2,123.8), Color(0.7,0.95,1), 84)
	sign3d("MAGDALENA DEL MAR ->", Vector3(96,3,118), Color(1,0.92,0.6), 72)
	sign3d("<- SAN MIGUEL", Vector3(96,0.5,118), Color(1,1,1), 56)
	# boundaries
	box(Vector3(32,3,-34), Vector3(170,6,1), tex_mat("brick_pink", 24.0))
	box(Vector3(-52,3,50), Vector3(1,6,170), tex_mat("brick_blue", 24.0))
	box(Vector3(112,3,50), Vector3(1,6,170), tex_mat("metal_gray", 24.0))
	# utility poles + wires along Brigida Silva
	for i in 10:
		box(Vector3(3-i*0.9,4.5,6+i*10), Vector3(0.22,9,0.22), mat(Color(0.45,0.43,0.40)), false)
		box(Vector3(-7-i*0.9,4.5,10+i*10), Vector3(0.22,9,0.22), mat(Color(0.45,0.43,0.40)), false)
	for tp in [Vector3(-30,0,20),Vector3(16,0,44),Vector3(34,0,58),Vector3(66,0,44),Vector3(-18,0,86),Vector3(80,0,78)]: tree(tp)
	for i in 6: crate(Vector3(-28 + (i%3)*2.0, 0.6, 34 + (i/3)*2.0), 1.1)
	crate(Vector3(14,0.6,60), 1.2); crate(Vector3(84,0.6,70), 1.0); crate(Vector3(0,0.6,84), 1.1)

	# === FFA rooftops/hide spots on the real layout ===
	_stairs(Vector3(0.5,0,2.5), Vector3(0,0,1), 4)                       # fence crates -> Tottus canopy
	_platform(Vector3(-2.4,5.45,8), Vector3(2.2,0.3,10), Color(0.25,0.65,0.32))
	_stairs(Vector3(-2.6,5.6,13), Vector3(0,0,1), 2, 0.95, 1.2, 1.6)
	_platform(Vector3(-2.8,7.7,16), Vector3(2.0,0.35,3.4), Color(0.50,0.52,0.55)) # AC ledge nest
	sign3d("TECHO TOTTUS", Vector3(-2.8,9.2,16), Color(0.6,1,0.7), 40, 90)
	_dumpster(Vector3(13,0,8), 90); _stairs(Vector3(12.5,0,10), Vector3(0,0,1), 6, 1.05, 1.3, 1.8) # hostal roof
	_stairs(Vector3(18,0,16), Vector3(0,0,-1), 8, 1.4, 1.4, 2.0)         # Plaza roof route (east)
	_dumpster(Vector3(2,0,97), 0); _stairs(Vector3(0,0,94), Vector3(-1,0,0), 6, 1.05, 1.35, 1.8) # comisaria roof
	_platform(Vector3(-8,8.75,97), Vector3(7,0.3,6), Color(0.20,0.40,0.26))
	car(Vector3(-1,0,52), Color(0.75,0.25,0.22), 0)                      # car -> Pando roof
	_stairs(Vector3(-3.5,0,50), Vector3(0,0,-1), 6, 1.05, 1.3, 1.8)
	_sandbags(Vector3(0,0,44), 0); _sandbags(Vector3(30,0,30), 90); _sandbags(Vector3(87,0,72), 0)
	_sandbags(Vector3(-8,0,80), 45); _sandbags(Vector3(52,0,66), 90)
	for bp in [Vector3(5,0,52),Vector3(-16,0,60),Vector3(36,0,76),Vector3(74,0,58),Vector3(-2,0,110),Vector3(60,0,110)]: _bush(bp)
	box(Vector3(44,1.35,88), Vector3(6,2.7,2.5), mat(Color(0.20,0.45,0.65)))
	_dumpster(Vector3(48,0,88), 90)
	# street-food carts at real corners (NPC vendors spawn behind these)
	_food_cart(Vector3(-18,0,110), "ANTICUCHOS - Dona Rosa", Color(0.85,0.30,0.22))
	_food_cart(Vector3(8,0,110), "ANTICUCHOS Y PANCITA", Color(0.95,0.70,0.18))
	_food_cart(Vector3(52,0,110), "EMOLIENTE - S/2", Color(0.25,0.60,0.35))
	_food_cart(Vector3(5,0,34), "SALCHIPAPA - Causa", Color(0.90,0.50,0.15), 90)
	_food_cart(Vector3(24,0,27), "PICARONES", Color(0.75,0.30,0.55))
	_food_cart(Vector3(-16,0,52), "CEVICHE DE CARRETILLA", Color(0.25,0.55,0.80), 90)
	_food_cart(Vector3(84,0,63), "CHICHA MORADA Y MENU", Color(0.55,0.25,0.65), -90)
	_food_cart(Vector3(38,0,12), "JUGOS Y SANDWICHES", Color(0.95,0.80,0.25))
	roof_spots = [Vector3(-2.8,8.4,16),Vector3(8,10.2,14),Vector3(-8,9.4,97),Vector3(38,13.4,-8),Vector3(92,7.6,59),Vector3(12,4.0,2),Vector3(-22,0.6,130),Vector3(24,23.4,62)]

	spawns = [Vector3(0,1,6),Vector3(38,1,10),Vector3(-2,1,46),Vector3(8,1,64),Vector3(-13,1,64),Vector3(84,1,59),
		Vector3(-8,1,104),Vector3(52,1,60),Vector3(24,1,30),Vector3(-22,1,122),Vector3(70,1,84),Vector3(16,1,92)]
	waypoints = spawns + [Vector3(0,1,30),Vector3(-4,1,60),Vector3(8,1,88),Vector3(30,1,52),Vector3(52,1,30),
		Vector3(87,1,80),Vector3(20,1,104),Vector3(-22,1,114),Vector3(44,1,114),Vector3(66,1,52)]
	var pickup_spots := [Vector3(0,0.8,12),Vector3(20,0.8,4),Vector3(-2,0.8,46),Vector3(8,0.8,52),Vector3(-13,0.8,76),
		Vector3(84,0.8,66),Vector3(87,0.8,44),Vector3(-8,0.8,90),Vector3(38,0.8,16),Vector3(52,0.8,84),
		Vector3(24,0.8,66),Vector3(-22,0.8,110),Vector3(60,0.8,110),Vector3(70,0.8,40),Vector3(14,0.8,80),
		Vector3(-24,0.8,64),Vector3(44,0.8,40),Vector3(96,0.8,72),Vector3(4,0.8,96),Vector3(30,0.8,92),
		Vector3(-16,0.8,30),Vector3(64,0.8,92),Vector3(18,0.8,18),Vector3(80,0.8,88)]
	for spot in pickup_spots:
		_add_pickup(RANDOM_POOL[rng.randi_range(0, RANDOM_POOL.size()-1)], spot)
	_add_pickup("health", Vector3(2,0.8,104)); _add_pickup("health", Vector3(84,0.8,56))
	_add_pickup("armor", Vector3(-8,9.6,97))       # rare: comisaria roof 90s; NPC loot 15%
	_add_pickup("gravity", Vector3(-2.8,8.6,16))   # rare OP: Tottus ledge 90s; NPC loot 5%
	_add_pickup(RANDOM_POOL[rng.randi_range(0, RANDOM_POOL.size()-1)], Vector3(8,10.4,14))
	_add_pickup(RANDOM_POOL[rng.randi_range(0, RANDOM_POOL.size()-1)], Vector3(38,13.6,-8))
	player_spawns = spawns + roof_spots

func _add_pickup(id: String, pos: Vector3, temp := false) -> void:
	var holder := Node3D.new(); holder.position = pos; add_child(holder)
	var col := Color(0.2,0.9,0.3) if id == "health" else (Color(0.3,0.5,1) if id == "armor" else (Color(1,0.55,0.1) if id == "molotov" else (Color(0.4,0.9,1) if id == "gravity" else Color(0.16,0.16,0.18))))
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.18,0.22,0.95) if id not in ["health","armor","molotov"] else Vector3(0.5,0.5,0.5)
	mi.mesh = bm; mi.material_override = mat(col); holder.add_child(mi)
	var glow := MeshInstance3D.new()
	var gm := BoxMesh.new(); gm.size = Vector3(0.7,0.06,0.7); glow.mesh = gm
	glow.material_override = mat(Color(1,0.85,0.25)); glow.position.y = -0.55; holder.add_child(glow)
	var l := Label3D.new()
	l.text = "SALUD" if id == "health" else ("CHALECO" if id == "armor" else WEAPONS[id]["name"])
	l.font_size = 40; l.modulate = Color(1,0.95,0.7); l.outline_size = 8
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position.y = 0.75; holder.add_child(l)
	var respawn := 20.0
	if id in ["sniper","molotov","he","flash"]: respawn = 35.0
	elif id == "gravity": respawn = 90.0 # rare OP
	elif id == "armor": respawn = 90.0 # rare
	elif id == "health": respawn = 30.0
	pickups.append({"id":id,"node":holder,"pos":pos,"timer":0.0,"respawn":respawn,"active":true,"mesh":mi,"label":l,"random":id not in ["health","armor","gravity"],"temp":temp,"expire":45.0})

func _drop_weapon_at(id: String, pos: Vector3) -> void:
	if id == "" or id in ["knife","crowbar"]: return # melee never drops (CS)
	_add_pickup(id, pos + Vector3(rng.randf_range(-0.7,0.7), 0.15, rng.randf_range(-0.7,0.7)), true)

func _drop_inventory(pos: Vector3) -> void:
	for slot in [0,1,3,4]:
		_drop_weapon_at(inventory[slot], pos)

func _npc_loot(pos: Vector3) -> String:
	var total := 0
	for e in NPC_LOOT: total += int(e[1])
	var roll := rng.randi_range(1, total)
	for e in NPC_LOOT:
		roll -= int(e[1])
		if roll <= 0:
			if e[0] in ["health","armor"]:
				_add_pickup(e[0], pos + Vector3(0,0.2,0), true)
			else:
				_drop_weapon_at(e[0], pos)
			return e[0]
	_add_pickup("health", pos + Vector3(0,0.2,0), true)
	return "health"

# --- v0.4 street-food NPC vendors (killable, drop loot, respawn) ---
var NPC_VENDORS := [
	{"name":"Dona Rosa","food":"Anticuchos","pos":Vector3(-18,0,108.4),"char":15,"line":"¡Anticuchos, anticuchos! ¡Con papa y choclo, casero!"},
	{"name":"Don Lucho","food":"Pancita","pos":Vector3(8,0,108.4),"char":1,"line":"¡Pancita y rachi, recien salido, causa!"},
	{"name":"La Emolientera","food":"Emoliente","pos":Vector3(52,0,108.4),"char":16,"line":"¡Emoliente calientito, para la garua!"},
	{"name":"El Causa","food":"Salchipapa","pos":Vector3(3.4,0,34),"char":0,"line":"¡Salchipapa con todas las cremas, pe!"},
	{"name":"Dona Maria","food":"Picarones","pos":Vector3(24,0,25.4),"char":15,"line":"¡Picarones con miel de chancaca, caserita!"},
	{"name":"El Chino","food":"Ceviche","pos":Vector3(-17.6,0,52),"char":9,"line":"¡Ceviche de carretilla, leche de tigre gratis!"},
	{"name":"La Casera","food":"Menu y chicha","pos":Vector3(85.6,0,63),"char":15,"line":"¡Menu completo con chicha morada, joven!"},
	{"name":"Don Pepe","food":"Jugos","pos":Vector3(38,0,10.4),"char":13,"line":"¡Jugo de papaya y sandwich de pollo!"},
]

func _spawn_npcs() -> void:
	if npcs.size() > 0: return
	for v in NPC_VENDORS:
		var body := make_body(int(v["char"]), v["name"] + " - " + v["food"])
		body.position = v["pos"]
		body.rotation.y = rng.randf_range(0, TAU)
		var npc := {"body":body,"name":v["name"],"food":v["food"],"line":v["line"],"home":v["pos"],"hp":60.0,"alive":true,"respawn":0.0,"shout":rng.randf_range(4,14),"bob":rng.randf_range(0,TAU)}
		body.set_meta("npc", npc); body.set_meta("display_name", npc["name"])
		npcs.append(npc)

func _update_npcs(delta: float) -> void:
	for npc in npcs:
		var body: CharacterBody3D = npc["body"]
		if not npc["alive"]:
			npc["respawn"] -= delta
			if npc["respawn"] <= 0:
				npc["alive"] = true; npc["hp"] = 60.0; body.visible = true; body.position = npc["home"]
				feed(npc["name"] + " volvio a su puesto (" + npc["food"] + ")")
			continue
		npc["bob"] += delta * 2.2
		body.position = npc["home"] + Vector3(sin(npc["bob"]*0.5)*0.35, absf(sin(npc["bob"]))*0.05, 0) # serving shuffle
		if alive and body.global_position.distance_to(player.global_position) < 9.0:
			body.look_at(Vector3(player.global_position.x, body.global_position.y, player.global_position.z), Vector3.UP)
			npc["shout"] -= delta
			if npc["shout"] <= 0:
				npc["shout"] = rng.randf_range(14, 30)
				feed(npc["name"] + ": " + npc["line"])

func build_humanoid(char_idx: int, display_name: String) -> Node3D:
	var c: Dictionary = CHARACTERS[char_idx % CHARACTERS.size()]
	var root := Node3D.new()
	# legs / torso / arms / head (low-poly boxes, CS 1.6 style)
	box(Vector3(-0.16,0.45,0), Vector3(0.26,0.9,0.30), mat(c["pants"]), false, root)
	box(Vector3(0.16,0.45,0), Vector3(0.26,0.9,0.30), mat(c["pants"]), false, root)
	box(Vector3(-0.16,0.06,0.06), Vector3(0.28,0.12,0.42), mat(Color(0.92,0.92,0.92)), false, root)
	box(Vector3(0.16,0.06,0.06), Vector3(0.28,0.12,0.42), mat(Color(0.92,0.92,0.92)), false, root)
	box(Vector3(0,1.22,0), Vector3(0.62,0.72,0.36), mat(c["shirt"]), false, root)
	if c["hat"] == 4: # hi-vis vest stripes
		box(Vector3(0,1.30,0.19), Vector3(0.64,0.14,0.03), mat(Color(0.85,0.95,0.25)), false, root)
		box(Vector3(0,1.05,0.19), Vector3(0.64,0.14,0.03), mat(Color(0.85,0.95,0.25)), false, root)
	box(Vector3(-0.44,1.18,0), Vector3(0.22,0.68,0.26), mat(c["skin"]), false, root)
	box(Vector3(0.44,1.18,0.18), Vector3(0.22,0.62,0.26), mat(c["skin"]), false, root)
	var head := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 0.24; sm.height = 0.48; sm.radial_segments = 8; sm.rings = 5
	head.mesh = sm; head.material_override = mat(c["skin"]); head.position = Vector3(0,1.82,0); root.add_child(head)
	box(Vector3(0,1.99,-0.03), Vector3(0.46,0.16,0.46), mat(c["hair"]), false, root) # hair
	if c["hat"] in [1,2]:
		box(Vector3(0,2.06,0), Vector3(0.5,0.14,0.5), mat(c["hatc"]), false, root)
		box(Vector3(0,1.99,0.38 if c["hat"] == 1 else -0.38), Vector3(0.44,0.06,0.30), mat(c["hatc"]), false, root)
	elif c["hat"] == 3:
		box(Vector3(0,1.86,0.22), Vector3(0.42,0.10,0.06), mat(Color(0.08,0.08,0.10)), false, root) # sunglasses
	# --- special style extras (parodia meme, misma hitbox) ---
	var style: String = c.get("style", "")
	if style in ["chola","andina"]:
		box(Vector3(0,0.72,0), Vector3(0.78,0.62,0.62), mat(c["pants"]), false, root) # falda/pollera
		box(Vector3(-0.30,1.55,-0.10), Vector3(0.13,0.62,0.13), mat(c["hair"]), false, root) # trenzas
		box(Vector3(0.30,1.55,-0.10), Vector3(0.13,0.62,0.13), mat(c["hair"]), false, root)
		if style == "andina":
			box(Vector3(0,2.10,0), Vector3(0.72,0.08,0.72), mat(Color(0.92,0.88,0.78)), false, root) # sombrero
			box(Vector3(0,1.28,0.20), Vector3(0.66,0.55,0.05), mat(Color(0.80,0.25,0.40)), false, root) # manta
	if style == "andes":
		box(Vector3(0,2.02,0), Vector3(0.54,0.30,0.54), mat(Color(0.80,0.25,0.30)), false, root) # chullo
		box(Vector3(-0.30,1.78,0), Vector3(0.12,0.34,0.30), mat(Color(0.90,0.60,0.15)), false, root)
		box(Vector3(0.30,1.78,0), Vector3(0.12,0.34,0.30), mat(Color(0.90,0.60,0.15)), false, root)
		box(Vector3(0,1.30,0), Vector3(0.84,0.55,0.58), mat(Color(0.65,0.20,0.22)), false, root) # poncho
	if style in ["gman","alan"]:
		box(Vector3(0,1.30,0.19), Vector3(0.30,0.62,0.04), mat(Color(0.95,0.95,0.93)), false, root) # camisa
		box(Vector3(0,1.28,0.22), Vector3(0.11,0.58,0.04), mat(Color(0.55,0.12,0.18) if style=="alan" else Color(0.15,0.25,0.45)), false, root) # corbata
		if style == "gman":
			box(Vector3(-0.55,0.78,0.10), Vector3(0.42,0.34,0.14), mat(Color(0.35,0.22,0.12)), false, root) # maletin
	if style == "gordon":
		box(Vector3(0,1.66,0.20), Vector3(0.34,0.20,0.08), mat(c["hair"]), false, root) # barba
		box(Vector3(0,1.30,0.19), Vector3(0.34,0.40,0.04), mat(Color(0.20,0.20,0.22)), false, root) # pecho HEV
	if style == "zombie":
		box(Vector3(-0.44,1.42,0.42), Vector3(0.22,0.22,0.72), mat(c["skin"]), false, root) # brazos al frente
		box(Vector3(0.44,1.42,0.42), Vector3(0.22,0.22,0.72), mat(c["skin"]), false, root)
		box(Vector3(0,1.25,0.19), Vector3(0.40,0.34,0.04), mat(Color(0.55,0.18,0.16)), false, root)
	if style in ["barney","policia"]:
		box(Vector3(0,2.04,0), Vector3(0.54,0.20,0.54), mat(Color(0.16,0.28,0.50) if style=="barney" else Color(0.12,0.34,0.20)), false, root) # casco/gorra
		box(Vector3(0,1.28,0.19), Vector3(0.58,0.52,0.05), mat(Color(0.12,0.14,0.18)), false, root) # chaleco
		box(Vector3(-0.18,1.44,0.23), Vector3(0.14,0.14,0.03), mat(Color(0.95,0.80,0.25)), false, root) # placa
	if style == "dino":
		box(Vector3(0,1.86,0.34), Vector3(0.42,0.26,0.42), mat(Color(0.40,0.78,0.34)), false, root) # hocico
		box(Vector3(0,0.85,-0.62), Vector3(0.30,0.30,0.95), mat(Color(0.28,0.62,0.26)), false, root) # cola
		box(Vector3(0,1.35,0.19), Vector3(0.42,0.62,0.04), mat(Color(0.92,0.90,0.70)), false, root) # panza
		for sy in [1.15,1.45,1.75]:
			box(Vector3(0,sy,-0.24), Vector3(0.16,0.24,0.10), mat(Color(0.95,0.85,0.30)), false, root)
	if style == "keiko":
		box(Vector3(0,1.62,-0.16), Vector3(0.52,0.78,0.16), mat(c["hair"]), false, root) # pelo largo
	if style == "papa":
		box(Vector3(0,2.08,0), Vector3(0.40,0.13,0.40), mat(Color(0.97,0.96,0.94)), false, root) # solideo
		box(Vector3(0,0.78,0), Vector3(0.72,0.95,0.56), mat(Color(0.96,0.95,0.92)), false, root) # sotana
		box(Vector3(0,1.38,0.21), Vector3(0.07,0.30,0.03), mat(Color(0.90,0.72,0.20)), false, root) # cruz
		box(Vector3(0,1.42,0.21), Vector3(0.20,0.07,0.03), mat(Color(0.90,0.72,0.20)), false, root)
	# gun in hands
	box(Vector3(0.30,1.32,0.45), Vector3(0.10,0.14,0.75), mat(Color(0.12,0.12,0.14)), false, root)
	var l := Label3D.new()
	l.text = display_name; l.font_size = 48; l.modulate = Color(1,1,1); l.outline_size = 10
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.position.y = 2.45; root.add_child(l)
	return root

func make_body(char_idx: int, display_name: String) -> CharacterBody3D:
	var body := CharacterBody3D.new()
	body.collision_layer = 2; body.collision_mask = 1
	var cs := CollisionShape3D.new()
	var shape := CapsuleShape3D.new(); shape.radius = 0.38; shape.height = 1.8
	cs.shape = shape; cs.position.y = 0.95; body.add_child(cs)
	body.add_child(build_humanoid(char_idx, display_name))
	add_child(body)
	return body

func _build_player() -> void:
	player = CharacterBody3D.new()
	player.collision_layer = 2; player.collision_mask = 1
	var cs := CollisionShape3D.new()
	var shape := CapsuleShape3D.new(); shape.radius = 0.38; shape.height = 1.8
	cs.shape = shape; cs.position.y = 0.95; player.add_child(cs)
	camera = Camera3D.new()
	camera.position = Vector3(0,1.62,0); camera.fov = 90.0; camera.far = 340.0
	player.add_child(camera)
	viewmodel = Node3D.new(); camera.add_child(viewmodel)
	_update_viewmodel()
	player.position = spawns[0]
	add_child(player)
	player.set_meta("is_player", true)
	player.set_meta("display_name", player_name)

func _update_viewmodel() -> void:
	for ch in viewmodel.get_children(): ch.queue_free()
	var id: String = inventory[cur] if cur < inventory.size() and inventory[cur] != "" else "crowbar"
	var col := Color(0.75,0.78,0.82) if id == "knife" else (Color(0.25,0.38,0.22) if id in ["he","flash"] else (Color(0.45,0.10,0.08) if id == "crowbar" else (Color(0.25,0.65,0.85) if id == "gravity" else (Color(0.30,0.45,0.20) if id == "molotov" else Color(0.13,0.13,0.15)))))
	var len_ := 0.55
	if id in ["sniper","m60","g3","arad","akm","m16","rpd"]: len_ = 0.95
	elif id in ["beretta","sig","star","revolver38","sw357","molotov","knife","he","flash"]: len_ = 0.34
	var gun := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = Vector3(0.07,0.11,len_); gun.mesh = bm
	gun.material_override = mat(col)
	gun.position = Vector3(0.24,-0.22,-0.55)
	gun.rotation_degrees = Vector3(0,0,18) if id == "crowbar" else Vector3.ZERO
	viewmodel.add_child(gun)
	var grip := MeshInstance3D.new()
	var gm := BoxMesh.new(); gm.size = Vector3(0.06,0.18,0.08); grip.mesh = gm
	grip.material_override = mat(Color(0.30,0.20,0.12))
	grip.position = Vector3(0.24,-0.33,-0.38); grip.rotation_degrees.x = 18
	viewmodel.add_child(grip)

func reset_ammo() -> void:
	ammo.clear()
	for id in WEAPONS:
		ammo[id] = [WEAPONS[id]["mag"], WEAPONS[id]["res"]]

# ---------- menu / HUD ----------
func _lbl(text: String, size := 18, color := Color(1,1,1)) -> Label:
	var l := Label.new(); l.text = text; l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color); return l

func _sanitize_username(raw: String) -> String:
	var out := ""
	for ch in raw.strip_edges():
		if ch == " " or ch == "-": out += "_"
		elif ch.is_valid_identifier() or ch.is_valid_int(): out += ch
	out = out.substr(0, 16).strip_edges()
	while out.begins_with("_"): out = out.substr(1)
	return out if out.length() >= 3 else "Jugador"

func _load_username() -> void:
	var cfg := ConfigFile.new()
	if cfg.load("user://cabinas_strike.cfg") == OK:
		player_name = _sanitize_username(str(cfg.get_value("player", "username", player_name)))

func _save_username() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("player", "username", player_name)
	cfg.save("user://cabinas_strike.cfg")

func _build_menu() -> void:
	menu = PanelContainer.new()
	menu.set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := StyleBoxFlat.new(); bg.bg_color = Color(0.08,0.10,0.09,0.94); menu.add_theme_stylebox_override("panel", bg)
	add_child(menu)
	var scroll := ScrollContainer.new(); menu.add_child(scroll)
	var vb := VBoxContainer.new(); vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(vb)
	vb.add_child(_lbl("Cabinas Strike 1.6  v0.7", 52, Color(1,0.85,0.3)))
	vb.add_child(_lbl("San Miguel, Lima - Tottus/Sodimac, Pando, Comisaria, Costanera. Sin comprar armas: estan tiradas en el mapa. LAN sin cuenta.", 16, Color(0.85,0.9,0.85)))
	var row := HBoxContainer.new(); vb.add_child(row)
	row.add_child(_lbl("Nombre de usuario: "))
	name_edit = LineEdit.new(); name_edit.text = player_name; name_edit.max_length = 16; name_edit.placeholder_text = "Tu usuario (ej. El_Causa)"; name_edit.custom_minimum_size.x = 220; row.add_child(name_edit)
	row.add_child(_lbl("  Bots de relleno (0-31, total 32): "))
	bots_slider = HSlider.new(); bots_slider.min_value = 0; bots_slider.max_value = 31; bots_slider.value = bot_count
	bots_slider.custom_minimum_size.x = 180; row.add_child(bots_slider)
	bots_label = _lbl(str(bot_count)); row.add_child(bots_label)
	bots_slider.value_changed.connect(func(v): bot_count = int(v); bots_label.text = str(bot_count))
	row.add_child(_lbl("  Dificultad: "))
	diff_opt = OptionButton.new()
	for d in DIFFICULTY: diff_opt.add_item(d["name"])
	diff_opt.selected = difficulty; row.add_child(diff_opt)
	row.add_child(_lbl("  Graficos: "))
	qual_opt = OptionButton.new()
	for q in ["Papa (potato)","Bajo","Medio"]: qual_opt.add_item(q)
	qual_opt.selected = 0; row.add_child(qual_opt)
	var row2 := HBoxContainer.new(); vb.add_child(row2)
	row2.add_child(_lbl("Mapa: "))
	map_opt = OptionButton.new()
	for mname in MAP_OPTIONS: map_opt.add_item(mname)
	map_opt.set_item_disabled(1, true); map_opt.set_item_disabled(2, true)
	map_opt.selected = 0; row2.add_child(map_opt)
	row2.add_child(_lbl("   Musica: "))
	music_opt = OptionButton.new()
	for mo in MUSIC_OPTIONS: music_opt.add_item(mo["name"])
	music_opt.selected = music_idx; row2.add_child(music_opt)
	music_opt.item_selected.connect(func(i): music_idx = i; apply_music(-14.0))
	var row3 := HBoxContainer.new(); vb.add_child(row3)
	row3.add_child(_lbl("Servidor: "))
	server_opt = OptionButton.new(); server_opt.add_item("Publico"); server_opt.add_item("Privado"); server_opt.selected = 0; row3.add_child(server_opt)
	row3.add_child(_lbl("   Nombre de sala: "))
	room_edit = LineEdit.new(); room_edit.text = room_name; room_edit.max_length = 32; room_edit.custom_minimum_size.x = 220; row3.add_child(room_edit)
	row3.add_child(_lbl("   Bots en servidor: "))
	bots_mode_opt = OptionButton.new(); bots_mode_opt.add_item("Rellenar con bots (salen/entran)"); bots_mode_opt.add_item("Sin bots"); bots_mode_opt.selected = 0; row3.add_child(bots_mode_opt)
	row2.add_child(_lbl("   Melee [3]: "))
	melee_opt = OptionButton.new()
	melee_opt.add_item("Pata de cabra"); melee_opt.add_item("Cuchillo")
	melee_opt.selected = 0; row2.add_child(melee_opt)
	vb.add_child(_lbl("Elige tu personaje, causa: Cholo/Chola, Andes, Chino, Negro, Pituco, Charapa + Especiales meme:", 20, Color(1,0.9,0.6)))
	var grid := GridContainer.new(); grid.columns = 6; vb.add_child(grid)
	for i in CHARACTERS.size():
		var c: Dictionary = CHARACTERS[i]
		var b := Button.new()
		b.text = c["arch"] + "\n" + c["name"]
		b.custom_minimum_size = Vector2(158,56)
		b.toggle_mode = true
		var idx := i
		b.pressed.connect(func(): _select_char(idx))
		grid.add_child(b); char_buttons.append(b)
	char_desc = _lbl("", 17, Color(0.9,0.95,0.9)); vb.add_child(char_desc)
	_select_char(0)
	var btns := HBoxContainer.new(); vb.add_child(btns)
	var b_single := Button.new(); b_single.text = "▶  JUGAR SOLO (con bots)"; b_single.custom_minimum_size = Vector2(300,54)
	b_single.pressed.connect(func(): start_game("single")); btns.add_child(b_single)
	var b_host := Button.new(); b_host.text = "🌐  CREAR SERVIDOR LAN (host)"; b_host.custom_minimum_size = Vector2(330,54)
	b_host.pressed.connect(func(): start_game("host")); btns.add_child(b_host)
	var join_row := HBoxContainer.new(); vb.add_child(join_row)
	join_row.add_child(_lbl("IP del host (ej. 192.168.1.20): "))
	ip_edit = LineEdit.new(); ip_edit.text = "127.0.0.1"; ip_edit.custom_minimum_size.x = 220; join_row.add_child(ip_edit)
	var b_join := Button.new(); b_join.text = "UNIRSE (join)"; b_join.custom_minimum_size = Vector2(200,44)
	b_join.pressed.connect(func(): start_game("join")); join_row.add_child(b_join)
	vb.add_child(_lbl("Controles CS 1.6: WASD mover | Mouse apuntar | Click disparar | R recargar | 1 primaria 2 secundaria 3 cuchillo/pata 4 granada (una) 5 especial | rueda/Q cambiar | G soltar | Shift caminar silencioso | Ctrl agacharse | Espacio saltar | Click derecho mira (sniper) / lanzar (gravity) | Tab puntaje | Esc menu\nHost: abre el puerto UDP 27015 en tu router/firewall para que tus primos entren por internet; en LAN solo necesitan tu IP local. Sin cuenta, open source MIT.", 15, Color(0.75,0.82,0.75)))

func _select_char(idx: int) -> void:
	selected_char = idx
	for i in char_buttons.size(): char_buttons[i].button_pressed = (i == idx)
	var c: Dictionary = CHARACTERS[idx]
	char_desc.text = c["arch"] + " - " + c["name"] + ": " + c["desc"]

func _build_hud() -> void:
	hud = Control.new(); hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE; hud.visible = false; add_child(hud)
	var cross := _lbl("+", 28, Color(0.4,1,0.4))
	cross.set_anchors_preset(Control.PRESET_CENTER); cross.position = Vector2(-8,-20); hud.add_child(cross)
	hitmarker = _lbl("X", 26, Color(1,0.3,0.2))
	hitmarker.set_anchors_preset(Control.PRESET_CENTER); hitmarker.position = Vector2(-9,-20)
	hitmarker.visible = false; hud.add_child(hitmarker)
	hud_label = _lbl("", 24, Color(1,0.92,0.6))
	hud_label.position = Vector2(18,650); hud.add_child(hud_label)
	feed_label = _lbl("", 17, Color(1,1,1))
	feed_label.position = Vector2(880,16); hud.add_child(feed_label)
	score_label = _lbl("", 20, Color(1,1,1))
	score_label.position = Vector2(430,120); score_label.visible = false; hud.add_child(score_label)
	scope_rect = ColorRect.new(); scope_rect.color = Color(0,0,0,0.55)
	scope_rect.set_anchors_preset(Control.PRESET_FULL_RECT); scope_rect.visible = false
	scope_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE; hud.add_child(scope_rect)
	flash_rect = ColorRect.new(); flash_rect.color = Color(1,1,1,0)
	flash_rect.set_anchors_preset(Control.PRESET_FULL_RECT); flash_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(flash_rect)

func start_game(mode: String) -> void:
	player_name = _sanitize_username(name_edit.text)
	name_edit.text = player_name
	_save_username() # username persists between sessions, no account
	difficulty = diff_opt.selected
	map_idx = map_opt.selected
	melee_choice = "knife" if melee_opt.selected == 1 else "crowbar"
	quality = qual_opt.selected
	server_public = server_opt.selected == 0
	room_name = room_edit.text.strip_edges() if room_edit.text.strip_edges() != "" else "Cabina"
	bots_enabled = bots_mode_opt.selected == 0
	get_viewport().scaling_3d_scale = [0.65,0.85,1.0][quality]
	net_mode = mode
	is_host = mode != "join"
	if mode == "host":
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_server(PORT, 31) # +host = 32 players total
		if err != OK:
			feed("No se pudo crear servidor (puerto %d ocupado?)" % PORT); return
		multiplayer.multiplayer_peer = peer
		feed(("Servidor PUBLICO" if server_public else "Servidor PRIVADO") + " \"" + room_name + "\" - UDP %d. Pasa tu IP a tus primos." % PORT)
	elif mode == "join":
		var peer := ENetMultiplayerPeer.new()
		var err := peer.create_client(ip_edit.text.strip_edges(), PORT)
		if err != OK:
			feed("No se pudo conectar a " + ip_edit.text); return
		multiplayer.multiplayer_peer = peer
		feed("Conectando a " + ip_edit.text + " ...")
	in_game = true
	menu.visible = false; hud.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	player.set_meta("display_name", player_name)
	scores[player_name] = [0,0]
	_spawn_npcs()
	if is_host:
		_rebalance_bots(1)
	respawn_player()
	apply_music(-22.0)
	voice_line(1)
	feed("Cabinas Strike 1.6 v0.7 FFA - " + player_name + " - " + MAP_OPTIONS[map_idx] + ". Techos por carros/cajas, vendedores con botin, chaleco y gravity raros. ¡Vamos causa!")

func spawn_bot(i: int) -> void:
	var char_idx := rng.randi_range(0, CHARACTERS.size()-1)
	var bname: String = BOT_NAMES[i % BOT_NAMES.size()] + ("_" + str(i) if i >= BOT_NAMES.size() else "")
	var body := make_body(char_idx, bname)
	body.position = spawns[i % spawns.size()] + Vector3(rng.randf_range(-2,2),0.5,rng.randf_range(-2,2))
	body.set_meta("is_bot", true); body.set_meta("display_name", bname)
	var bot_weapons := ["beretta","mp5","akm","arad","mgp","shotgun","m16","sig"]
	var bot := {"body":body,"name":bname,"char":char_idx,"hp":100.0,"alive":true,"respawn":0.0,
		"weapon":bot_weapons[rng.randi_range(0,bot_weapons.size()-1)],"target_pos":waypoints[rng.randi_range(0,waypoints.size()-1)],
		"blind":0.0,"slow_t":0.0,"slow_factor":1.0,"think":rng.randf_range(0,0.3),"fire":rng.randf_range(0.5,1.5),"react":0.0,"strafe":1.0,"strafe_t":0.0,"kills":0,"deaths":0}
	body.set_meta("bot", bot)
	bots.append(bot)
	scores[bname] = [0,0]

func _desired_bots(human_count: int) -> int:
	if not bots_enabled: return 0
	return clampi(mini(bot_count, 32 - human_count), 0, 31)

func _rebalance_bots(human_count: int = -1) -> void:
	if not is_host: return
	if human_count < 0: human_count = 1 + multiplayer.get_peers().size()
	var want := _desired_bots(human_count)
	while bots.size() > want:
		var bot: Dictionary = bots.pop_back()
		feed(bot["name"] + " (bot) salio - entro un jugador")
		bot["body"].queue_free()
	while bots.size() < want:
		spawn_bot(next_bot_i); next_bot_i += 1
		feed(bots[bots.size()-1]["name"] + " (bot) entro de relleno")

func respawn_player() -> void:
	health = 100.0; armor = 0.0; alive = true; hit_slow_t = 0.0; hit_slow_factor = 1.0
	inventory = ["","beretta",melee_choice,"",""]; reset_ammo(); cur = 1
	blind_t = 0.0
	var pool: Array = player_spawns if player_spawns.size() > 0 else spawns
	player.position = pool[rng.randi_range(0,pool.size()-1)] + Vector3(0,0.6,0)
	player.velocity = Vector3.ZERO
	_update_viewmodel()

func feed(text: String) -> void:
	feed_lines.append(text)
	if feed_lines.size() > 6: feed_lines.pop_front()
	if feed_label: feed_label.text = "\n".join(feed_lines)

func _unhandled_input(event: InputEvent) -> void:
	if not in_game: return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= event.relative.x * 0.0022
		pitch = clamp(pitch - event.relative.y * 0.0022, -1.45, 1.45)
	if event is InputEventMouseButton and event.pressed:
		if Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED; return
		if event.button_index == MOUSE_BUTTON_WHEEL_UP: switch_weapon(1)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN: switch_weapon(-1)
		elif event.button_index == MOUSE_BUTTON_RIGHT:
			var id: String = inventory[cur]
			if WEAPONS[id].get("zoom", false):
				scoped = not scoped
				camera.fov = 28.0 if scoped else 90.0
				scope_rect.visible = scoped
			elif WEAPONS[id].get("gravity", false):
				gravity_launch()
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			menu.visible = true; hud.visible = false; in_game = false
			apply_music(-14.0)
		elif event.keycode == KEY_R: start_reload()
		elif event.keycode == KEY_Q: switch_weapon(1)
		elif event.keycode >= KEY_1 and event.keycode <= KEY_5:
			var n = event.keycode - KEY_1
			if n < inventory.size() and inventory[n] != "":
				cur = n; scoped = false; camera.fov = 90; scope_rect.visible = false; _update_viewmodel()
		elif event.keycode == KEY_G:
			drop_current()

func drop_current() -> void:
	var id: String = inventory[cur]
	if id == "" or cur == 2: return # melee never drops (CS knife)
	inventory[cur] = ""
	_add_pickup(id, player.global_position + -camera.global_transform.basis.z * 1.6 + Vector3(0,0.4,0), true)
	cur = 2 if inventory[1] == "" else 1
	_update_viewmodel(); feed("Soltaste: " + WEAPONS[id]["name"])

func switch_weapon(dir: int) -> void:
	for step in range(1, inventory.size()+1):
		var n = (cur + dir*step) % inventory.size()
		if n < 0: n += inventory.size()
		if inventory[n] != "":
			cur = n; break
	scoped = false; camera.fov = 90.0; scope_rect.visible = false
	reload_t = 0.0
	_update_viewmodel()
	sfx("pickup", -18.0, 1.3)

func start_reload() -> void:
	var id: String = cur_id()
	var w: Dictionary = WEAPONS[id]
	if w["mag"] == 0 or reload_t > 0: return
	if ammo[id][0] >= w["mag"] or ammo[id][1] <= 0: return
	reload_t = w["reload"]; sfx("reload", -10.0)

func cur_id() -> String: return inventory[cur] if inventory[cur] != "" else "crowbar"
func cur_weapon() -> Dictionary: return WEAPONS[cur_id()]

func _physics_process(delta: float) -> void:
	if not in_game:
		_update_pickups(delta, false)
		return
	time_in_game += delta
	voice_t -= delta
	if voice_t <= 0:
		voice_t = rng.randf_range(18, 40)
		if rng.randf() < 0.6: voice_line()
	_player_move(delta)
	_player_fire(delta)
	if is_host:
		for bot in bots: _bot_update(bot, delta)
	_update_npcs(delta)
	_update_pickups(delta, true)
	_update_projectiles(delta)
	_update_fires(delta)
	_update_tracers(delta)
	_update_hud()
	if multiplayer.multiplayer_peer and multiplayer.get_peers().size() > 0:
		rpc("sync_transform", player.position, yaw, selected_char, player_name)

func _player_move(delta: float) -> void:
	if not alive:
		respawn_t -= delta
		if respawn_t <= 0: respawn_player()
		return
	var w := cur_weapon()
	hit_slow_t = maxf(0.0, hit_slow_t - delta)
	if hit_slow_t <= 0.0: hit_slow_factor = 1.0
	var speed: float = w["speed"] * hit_slow_factor # tagging slow
	if Input.is_key_pressed(KEY_SHIFT): speed *= 0.52
	if Input.is_key_pressed(KEY_CTRL): speed *= 0.45
	if scoped: speed *= 0.35
	var input_dir := Vector3.ZERO
	if Input.is_key_pressed(KEY_W): input_dir.z -= 1
	if Input.is_key_pressed(KEY_S): input_dir.z += 1
	if Input.is_key_pressed(KEY_A): input_dir.x -= 1
	if Input.is_key_pressed(KEY_D): input_dir.x += 1
	input_dir = input_dir.normalized().rotated(Vector3.UP, yaw)
	var accel := 14.0 if player.is_on_floor() else 2.2 # CS: low air control
	player.velocity.x = move_toward(player.velocity.x, input_dir.x * speed, accel * delta * speed * 0.35)
	player.velocity.z = move_toward(player.velocity.z, input_dir.z * speed, accel * delta * speed * 0.35)
	if not player.is_on_floor():
		player.velocity.y -= GRAVITY * delta
	elif Input.is_key_pressed(KEY_SPACE):
		player.velocity.y = 6.2
	else:
		player.velocity.y = -1.0
	player.rotation.y = yaw
	camera.rotation.x = pitch + recoil_pitch
	camera.position.y = 1.15 if Input.is_key_pressed(KEY_CTRL) else 1.62
	player.move_and_slide()
	# footsteps (CS: shift-walk is silent)
	var hspeed := Vector2(player.velocity.x, player.velocity.z).length()
	if player.is_on_floor() and hspeed > 1.2 and not Input.is_key_pressed(KEY_SHIFT):
		step_dist += hspeed * delta
		if step_dist > 2.6:
			step_dist = 0.0; step_alt = not step_alt
			var surf := "grass" if absf(player.global_position.z - 46.0) < 3.5 or absf(player.global_position.x - 16.0) < 1.4 else ("asphalt" if absf(player.global_position.x - 16.0) < 7.0 or absf(player.global_position.z - 38.0) < 6.0 else "concrete")
			sfx("footstep_" + surf + ("2" if step_alt else ""), -17.0)
	# recoil recovery (CS 1.6 style)
	recoil_pitch = move_toward(recoil_pitch, 0.0, delta * 0.14)
	spray_idle += delta
	if spray_idle > 0.4: spray = 0
	# held gravity prop follows crosshair
	if held_prop and is_instance_valid(held_prop):
		var target := camera.global_position + -camera.global_transform.basis.z * 3.2
		held_prop.global_position = held_prop.global_position.lerp(target, 0.35)
		held_prop.linear_velocity = Vector3.ZERO

func _player_fire(delta: float) -> void:
	fire_cd -= delta
	if reload_t > 0:
		reload_t -= delta
		if reload_t <= 0:
			var id: String = cur_id(); var w := cur_weapon()
			var need: int = w["mag"] - ammo[id][0]
			var take: int = mini(need, ammo[id][1])
			ammo[id][0] += take; ammo[id][1] -= take
		return
	if not alive or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED: return
	var id: String = cur_id(); var w := cur_weapon()
	var want := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	var just_pressed := want and not mouse_prev
	mouse_prev = want
	if not want: return
	if not w["auto"] and not just_pressed: return
	if fire_cd > 0: return
	if w["mag"] > 0 and ammo[id][0] <= 0:
		sfx("empty", -12.0); fire_cd = 0.3; start_reload(); return
	fire_cd = 60.0 / float(w["rpm"])
	if w["mag"] > 0: ammo[id][0] -= 1
	spray += 1; spray_idle = 0.0
	# CS recoil: vertical kick + spray pattern drift, worse moving/jumping
	recoil_pitch += deg_to_rad(w["recoil"]) * 0.55
	yaw += deg_to_rad(sin(spray * 0.55) * w["recoil"] * 0.22) if spray > 4 else 0.0
	sfx(w["sound"], -7.0)
	viewmodel.position = Vector3(0, 0.03, 0.09)
	var tween := create_tween(); tween.tween_property(viewmodel, "position", Vector3.ZERO, 0.09)
	var from := camera.global_position
	var dir := -camera.global_transform.basis.z
	if w.get("melee", false):
		_hitscan(from, dir, 2.1, w["dmg"], player_name, 0.0, id)
	elif w.has("proj"):
		if cur == 3: sfx("grenade_pin", -10.0)
		_spawn_projectile(w["proj"], from + dir * 0.8, dir * (24.0 if w["proj"] in ["he","flash"] else (26.0 if w["proj"] != "molotov" else 15.0)) + Vector3.UP * 3.5, player_name)
		if cur == 3:
			inventory[3] = "" # only ONE grenade carried
			cur = 0 if inventory[0] != "" else 1
			_update_viewmodel()
	elif w.get("gravity", false):
		gravity_grab()
	else:
		var moving := Vector2(player.velocity.x, player.velocity.z).length()
		var spread_deg: float = w["spread"] * (1.0 + spray * 0.16)
		if moving > 1.0: spread_deg *= 2.6
		if not player.is_on_floor(): spread_deg *= 4.0
		if Input.is_key_pressed(KEY_CTRL): spread_deg *= 0.55
		if w.get("zoom", false) and not scoped: spread_deg = 5.0
		for p in int(w["pellets"]):
			var d := dir
			d = d.rotated(camera.global_transform.basis.x, deg_to_rad(rng.randf_range(-spread_deg, spread_deg)))
			d = d.rotated(camera.global_transform.basis.y, deg_to_rad(rng.randf_range(-spread_deg, spread_deg)))
			_hitscan(from, d.normalized(), 160.0, w["dmg"], player_name, spread_deg, id)
	if multiplayer.multiplayer_peer and multiplayer.get_peers().size() > 0:
		rpc("shoot_event", from, dir, id)

func _hitscan(from: Vector3, dir: Vector3, range_: float, dmg: float, attacker: String, _spread: float, weapon_id: String = "") -> void:
	var to := from + dir * range_
	var query := PhysicsRayQueryParameters3D.create(from, to, 3)
	var exclude: Array[RID] = []
	if attacker == player_name: exclude.append(player.get_rid())
	query.exclude = exclude
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var end := to
	if hit:
		end = hit["position"]
		var collider: Object = hit["collider"]
		var dist := from.distance_to(end)
		var final_dmg := dmg
		if dist > 25.0: final_dmg *= 0.65
		if dist > 55.0: final_dmg *= 0.75
		if collider is CharacterBody3D:
			var rel_y: float = end.y - collider.global_position.y
			if rel_y > 1.55: final_dmg *= 4.0 # headshot
			elif rel_y < 0.75: final_dmg *= 0.75 # legs
			apply_damage(collider, final_dmg, attacker, weapon_id)
			if attacker == player_name:
				hitmarker.visible = true; sfx("knife_hit" if cur_id() == "knife" else "hit", -12.0)
				get_tree().create_timer(0.12).timeout.connect(func(): hitmarker.visible = false)
	_tracer(from + dir * 1.2 + Vector3(0,-0.12,0), end)

func _tracer(a: Vector3, b: Vector3) -> void:
	if a.distance_to(b) < 1.0: return
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new(); bm.size = Vector3(0.025,0.025,a.distance_to(b)); mi.mesh = bm
	mi.material_override = mat(Color(1,0.85,0.4))
	add_child(mi)
	mi.global_position = (a + b) * 0.5
	mi.look_at(b, Vector3.UP)
	tracers.append({"node":mi,"t":0.06})

func _update_tracers(delta: float) -> void:
	for i in range(tracers.size()-1, -1, -1):
		tracers[i]["t"] -= delta
		if tracers[i]["t"] <= 0:
			tracers[i]["node"].queue_free(); tracers.remove_at(i)

func _hit_slow_for(weapon_id: String) -> Vector2: # (speed factor, seconds); shotgun slows MOST
	match weapon_id:
		"shotgun": return Vector2(0.35, 1.2)
		"sniper", "gl40", "he": return Vector2(0.50, 0.8)
		"g3", "sw357", "m60", "rpd": return Vector2(0.58, 0.7)
		"akm", "arad", "m16", "mp5", "mgp": return Vector2(0.65, 0.6)
		"knife", "crowbar", "molotov": return Vector2(0.70, 0.5)
		"paintball": return Vector2(0.90, 0.25)
		"flash", "gravity": return Vector2(1.0, 0.0)
		_: return Vector2(0.80, 0.35) # pistols / default

func apply_damage(target: CharacterBody3D, dmg: float, attacker: String, weapon_id: String = "") -> void:
	if target == player:
		if not alive: return
		var remaining := dmg
		if armor > 0:
			var absorbed := minf(armor, dmg * 0.5); armor -= absorbed; remaining -= absorbed
		health -= remaining
		var hs := _hit_slow_for(weapon_id)
		if hs.y > 0.0: hit_slow_factor = minf(hit_slow_factor if hit_slow_t > 0 else 1.0, hs.x); hit_slow_t = maxf(hit_slow_t, hs.y); player.velocity.x *= hs.x; player.velocity.z *= hs.x
		sfx("hit", -10.0, 0.8)
		if health <= 0:
			_drop_inventory(player.global_position + Vector3(0,0.5,0)) # CS: drop guns on death
			alive = false; deaths += 1; respawn_t = 10.0 # player respawn 10s random anywhere
			if scores.has(player_name): scores[player_name][1] += 1
			if scores.has(attacker): scores[attacker][0] += 1
			feed(attacker + "  ✚  " + player_name)
			voice_line(5)
			player.position = Vector3(0,-20,0)
		return
	if target.has_meta("bot"):
		var bot: Dictionary = target.get_meta("bot")
		if not bot["alive"]: return
		bot["hp"] -= dmg
		var bhs := _hit_slow_for(weapon_id)
		if bhs.y > 0.0: bot["slow_factor"] = minf(bot.get("slow_factor",1.0) if bot.get("slow_t",0.0) > 0 else 1.0, bhs.x); bot["slow_t"] = maxf(bot.get("slow_t",0.0), bhs.y); target.velocity.x *= bhs.x; target.velocity.z *= bhs.x
		bot["react"] = minf(bot["react"], 0.15)
		if bot["hp"] <= 0:
			_drop_weapon_at(bot["weapon"], target.global_position + Vector3(0,0.5,0)) # drop gun on death
			bot["alive"] = false; bot["respawn"] = 10.0; bot["deaths"] += 1
			target.visible = false; target.position = Vector3(0,-20,0)
			if scores.has(bot["name"]): scores[bot["name"]][1] += 1
			if scores.has(attacker): scores[attacker][0] += 1
			if attacker == player_name: kills += 1; voice_line(4)
			feed(attacker + "  ✚  " + bot["name"])
		return
	if target.has_meta("npc"):
		var npc: Dictionary = target.get_meta("npc")
		if not npc["alive"]: return
		npc["hp"] -= dmg
		if npc["hp"] <= 0:
			npc["alive"] = false; npc["respawn"] = 60.0 # NPC respawn 60s same spot
			var loot := _npc_loot(target.global_position + Vector3(0,0.5,0))
			target.visible = false; target.position = Vector3(0,-20,0)
			feed(attacker + "  ✚  " + npc["name"] + " (" + npc["food"] + ") - botin: " + ("CHALECO" if loot=="armor" else ("SALUD" if loot=="health" else WEAPONS[loot]["name"])))
		return
	if target.has_meta("peer_id"):
		rpc_id(int(target.get_meta("peer_id")), "take_damage", dmg, attacker, weapon_id)

func gravity_grab() -> void:
	if held_prop:
		gravity_launch(); return
	var from := camera.global_position
	var dir := -camera.global_transform.basis.z
	var query := PhysicsRayQueryParameters3D.create(from, from + dir * 26.0, 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit and hit["collider"] is RigidBody3D:
		held_prop = hit["collider"]
		held_prop.freeze = true
		feed("Gravity gun: objeto agarrado (click / click derecho para lanzar)")

func gravity_launch() -> void:
	if not held_prop or not is_instance_valid(held_prop): return
	var prop := held_prop; held_prop = null
	prop.freeze = false
	prop.linear_velocity = -camera.global_transform.basis.z * 24.0 + Vector3.UP * 3.0
	sfx("gravity", -6.0, 0.7)

func _spawn_projectile(kind: String, pos: Vector3, vel: Vector3, owner: String) -> void:
	if kind in ["he","flash","molotov"]: sfx3d("grenade_throw", pos, -12.0)
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 0.14; sm.height = 0.28; sm.radial_segments = 7; sm.rings = 4
	mi.mesh = sm
	mi.material_override = mat(Color(1,0.5,0.1) if kind == "molotov" else (Color(0.9,0.3,0.7) if kind == "paint" else (Color(0.85,0.85,0.8) if kind == "flash" else Color(0.25,0.35,0.2))))
	add_child(mi); mi.global_position = pos
	projectiles.append({"kind":kind,"node":mi,"vel":vel,"owner":owner,"t":1.6 if kind in ["he","flash"] else 4.0,"bounces":0})

func _update_projectiles(delta: float) -> void:
	for i in range(projectiles.size()-1, -1, -1):
		var p: Dictionary = projectiles[i]
		p["t"] -= delta
		p["vel"].y -= (12.0 if p["kind"] != "paint" else 5.0) * delta
		p["node"].global_position += p["vel"] * delta
		var pos: Vector3 = p["node"].global_position
		var boom = p["t"] <= 0
		if pos.y <= 0.25:
			if p["kind"] == "molotov" or p["kind"] == "paint":
				boom = true
			elif p["bounces"] < 3 and absf(p["vel"].y) > 2.0:
				p["bounces"] += 1
				p["node"].global_position.y = 0.26
				p["vel"].y = -p["vel"].y * 0.42; p["vel"].x *= 0.72; p["vel"].z *= 0.72
				sfx3d("grenade_bounce", pos, -14.0)
			else:
				p["node"].global_position.y = 0.25; p["vel"] = Vector3.ZERO
		if p["kind"] == "paint":
			# direct hit check vs bots/player
			for bot in bots:
				if bot["alive"] and pos.distance_to(bot["body"].global_position + Vector3(0,1.2,0)) < 0.8:
					apply_damage(bot["body"], 12.0, p["owner"], "paintball"); boom = true
		if boom:
			if p["kind"] == "molotov":
				sfx3d("molotov", pos, -6.0)
				fires.append({"pos":Vector3(pos.x,0.3,pos.z),"t":4.5,"owner":p["owner"],"node":_fire_visual(pos)})
			elif p["kind"] in ["grenade","he"]:
				sfx3d("explosion", pos, -4.0)
				_aoe(pos, 6.0, 95.0, p["owner"])
			elif p["kind"] == "flash":
				sfx3d("flashbang", pos, -5.0)
				_flash_blind(pos, p["owner"])
			p["node"].queue_free(); projectiles.remove_at(i)

func _flash_blind(pos: Vector3, owner: String) -> void:
	if alive:
		var d := pos.distance_to(camera.global_position)
		var facing := -camera.global_transform.basis.z
		var to_flash := (pos - camera.global_position).normalized()
		if d < 26.0 and _los(camera.global_position, pos, player):
			var strength := clampf(1.0 - d/26.0, 0.15, 1.0) * (1.0 if facing.dot(to_flash) > 0.2 else 0.45)
			blind_t = maxf(blind_t, 2.8 * strength)
			feed("¡FLASHBANG! (" + owner + ")")
	for bot in bots:
		if bot["alive"] and pos.distance_to(bot["body"].global_position) < 24.0:
			bot["blind"] = 2.2
			bot["react"] = 0.0

func _fire_visual(pos: Vector3) -> Node3D:
	var holder := Node3D.new(); holder.position = Vector3(pos.x,0.35,pos.z); add_child(holder)
	for i in 7:
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new(); bm.size = Vector3(0.55,1.1,0.55); mi.mesh = bm
		mi.material_override = mat(Color(1,0.45,0.08) if i % 2 == 0 else Color(1,0.75,0.15))
		mi.position = Vector3(rng.randf_range(-1.4,1.4),0.4,rng.randf_range(-1.4,1.4))
		mi.rotation_degrees.y = rng.randf_range(0,180)
		holder.add_child(mi)
	var light := OmniLight3D.new(); light.light_color = Color(1,0.55,0.2); light.light_energy = 1.6
	light.omni_range = 7.0; holder.add_child(light)
	return holder

func _aoe(pos: Vector3, radius: float, dmg: float, attacker: String) -> void:
	if alive and pos.distance_to(player.global_position + Vector3(0,1,0)) < radius:
		apply_damage(player, dmg * (1.0 - pos.distance_to(player.global_position) / (radius * 1.6)), attacker, "he")
	for bot in bots:
		if bot["alive"]:
			var d := pos.distance_to(bot["body"].global_position + Vector3(0,1,0))
			if d < radius: apply_damage(bot["body"], dmg * (1.0 - d / (radius * 1.6)), attacker, "he")
	for npc in npcs:
		if npc["alive"]:
			var d2 := pos.distance_to(npc["body"].global_position + Vector3(0,1,0))
			if d2 < radius: apply_damage(npc["body"], dmg * (1.0 - d2 / (radius * 1.6)), attacker)

func _update_fires(delta: float) -> void:
	for i in range(fires.size()-1, -1, -1):
		var f: Dictionary = fires[i]
		f["t"] -= delta
		f["node"].scale = Vector3.ONE * (0.9 + 0.18 * sin(Time.get_ticks_msec() * 0.02 + i))
		if alive and f["pos"].distance_to(player.global_position) < 3.4:
			apply_damage(player, 14.0 * delta, f["owner"], "molotov")
		for bot in bots:
			if bot["alive"] and f["pos"].distance_to(bot["body"].global_position) < 3.4:
				apply_damage(bot["body"], 14.0 * delta, f["owner"], "molotov")
		for npc in npcs:
			if npc["alive"] and f["pos"].distance_to(npc["body"].global_position) < 3.4:
				apply_damage(npc["body"], 14.0 * delta, f["owner"])
		if f["t"] <= 0:
			f["node"].queue_free(); fires.remove_at(i)

func _update_pickups(delta: float, can_pick: bool) -> void:
	var t := Time.get_ticks_msec() * 0.003
	for pi in range(pickups.size()-1, -1, -1):
		var pk: Dictionary = pickups[pi]
		if pk.get("temp", false) and pk["active"]:
			pk["expire"] -= delta
			if pk["expire"] <= 0:
				pk["node"].queue_free(); pickups.remove_at(pi); continue
		if not pk["active"]:
			pk["timer"] -= delta
			if pk["timer"] <= 0:
				if pk.get("random", false):
					pk["id"] = RANDOM_POOL[rng.randi_range(0, RANDOM_POOL.size()-1)]
					pk["label"].text = WEAPONS[pk["id"]]["name"]
					pk["mesh"].material_override = mat(Color(1,0.55,0.1) if pk["id"] == "molotov" else (Color(0.4,0.9,1) if pk["id"] == "gravity" else (Color(0.85,0.85,0.8) if pk["id"] == "flash" else Color(0.16,0.16,0.18))))
				pk["active"] = true; pk["node"].visible = true
			continue
		pk["node"].rotation.y += delta * 1.6
		pk["node"].position.y = pk["pos"].y + sin(t + pk["pos"].x) * 0.12
		if can_pick and alive and player.global_position.distance_to(pk["pos"]) < 1.7:
			if _give_pickup(pk["id"]):
				sfx("pickup", -8.0)
				if pk.get("temp", false):
					pk["node"].queue_free(); pickups.remove_at(pi) # dropped/loot: gone once taken
				else:
					pk["active"] = false; pk["timer"] = pk["respawn"]; pk["node"].visible = false

func _give_pickup(id: String) -> bool:
	if id == "health":
		if health >= 100: return false
		health = minf(100, health + 50); feed("+50 SALUD"); return true
	if id == "armor":
		if armor >= 100: return false
		armor = 100; feed("CHALECO puesto"); return true
	var slot: int = SLOT_OF.get(id, 0)
	if inventory[slot] == id:
		if slot == 3: return false # already carrying that grenade (only one)
		ammo[id][1] += WEAPONS[id]["res"] / 2
		feed("Municion: " + WEAPONS[id]["name"]); return true
	var replaced: String = inventory[slot]
	if replaced != "" and replaced != id and in_game and alive:
		_drop_weapon_at(replaced, player.global_position + Vector3(0,0.4,0))
	inventory[slot] = id
	ammo[id] = [WEAPONS[id]["mag"], WEAPONS[id]["res"]]
	cur = slot
	_update_viewmodel()
	feed("[" + str(slot+1) + " " + SLOT_NAMES[slot] + "] " + WEAPONS[id]["name"] + ((" (reemplaza " + WEAPONS[replaced]["name"] + ")") if replaced != "" else ""))
	return true

func _los(a: Vector3, b: Vector3, exclude_body: CharacterBody3D) -> bool:
	var query := PhysicsRayQueryParameters3D.create(a, b, 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	return hit.is_empty()

func _bot_update(bot: Dictionary, delta: float) -> void:
	var body: CharacterBody3D = bot["body"]
	if not bot["alive"]:
		bot["respawn"] -= delta
		if bot["respawn"] <= 0:
			bot["alive"] = true; bot["hp"] = 100.0
			bot["weapon"] = ["beretta","mp5","akm","arad","mgp","shotgun","m16","sig"][rng.randi_range(0,7)]
			body.visible = true
			body.position = spawns[rng.randi_range(0,spawns.size()-1)] + Vector3(0,0.6,0)
		return
	var diff: Dictionary = DIFFICULTY[difficulty]
	var eye := body.global_position + Vector3(0,1.6,0)
	# find nearest visible enemy: player or other bots (FFA deathmatch)
	var enemy_pos := Vector3.INF
	var enemy_body: CharacterBody3D = null
	var best := 65.0
	if alive:
		var d := eye.distance_to(player.global_position + Vector3(0,1.3,0))
		if d < best and _los(eye, player.global_position + Vector3(0,1.3,0), body):
			best = d; enemy_pos = player.global_position; enemy_body = player
	for other in bots:
		if other == bot or not other["alive"]: continue
		var op: Vector3 = other["body"].global_position
		var d2 := eye.distance_to(op + Vector3(0,1.3,0))
		if d2 < best and _los(eye, op + Vector3(0,1.3,0), body):
			best = d2; enemy_pos = op; enemy_body = other["body"]
	bot["think"] -= delta; bot["fire"] -= delta; bot["strafe_t"] -= delta
	bot["blind"] = maxf(0.0, bot.get("blind",0.0) - delta)
	if bot["strafe_t"] <= 0:
		bot["strafe_t"] = rng.randf_range(0.7,1.8); bot["strafe"] = 1.0 if rng.randf() < 0.5 else -1.0
	var move_target: Vector3 = bot["target_pos"]
	if enemy_body:
		bot["react"] += delta
		if Vector2(enemy_pos.x-body.global_position.x, enemy_pos.z-body.global_position.z).length() > 0.5: body.look_at(Vector3(enemy_pos.x, body.global_position.y, enemy_pos.z), Vector3.UP)
		# keep preferred range + strafe like CS bots
		var to_enemy := enemy_pos - body.global_position; to_enemy.y = 0
		var dist := to_enemy.length()
		var dir := to_enemy.normalized()
		var side = Vector3(-dir.z,0,dir.x) * bot["strafe"]
		var desired = side * 0.8
		if dist > 22.0: desired += dir
		elif dist < 7.0: desired -= dir * 0.7
		body.velocity.x = desired.normalized().x * diff["speed"] * 0.75
		body.velocity.z = desired.normalized().z * diff["speed"] * 0.75
		# shoot after reaction time, bursts by difficulty
		if bot["react"] > diff["react"] and bot["fire"] <= 0 and bot.get("blind",0.0) <= 0.0:
			var w: Dictionary = WEAPONS[bot["weapon"]]
			bot["fire"] = (60.0 / float(w["rpm"])) * rng.randf_range(1.0, 2.2) + (0.55 if rng.randf() < 0.25 else 0.0)
			sfx3d(w["sound"], eye, -11.0)
			var aim := (enemy_pos + Vector3(0,1.25,0) - eye).normalized()
			var err := deg_to_rad(diff["aim_deg"]) * clampf(dist / 18.0, 0.5, 1.8)
			aim = aim.rotated(Vector3.RIGHT, rng.randf_range(-err,err)).rotated(Vector3.UP, rng.randf_range(-err,err))
			_bot_hitscan(bot, eye, aim.normalized(), w["dmg"] * diff["dmg_mul"])
	else:
		bot["react"] = 0.0
		if bot["think"] <= 0:
			bot["think"] = rng.randf_range(1.5,3.5)
			if body.global_position.distance_to(move_target) < 4.0 or rng.randf() < 0.35:
				bot["target_pos"] = waypoints[rng.randi_range(0,waypoints.size()-1)]
				move_target = bot["target_pos"]
		var to_t := move_target - body.global_position; to_t.y = 0
		if to_t.length() > 1.2:
			var dir2 := to_t.normalized()
			body.velocity.x = dir2.x * diff["speed"]
			body.velocity.z = dir2.z * diff["speed"]
			if dir2.length() > 0.1: body.look_at(body.global_position + dir2, Vector3.UP)
		else:
			body.velocity.x = 0; body.velocity.z = 0
	bot["slow_t"] = maxf(0.0, bot.get("slow_t",0.0) - delta)
	if bot["slow_t"] <= 0.0: bot["slow_factor"] = 1.0
	body.velocity.x *= bot.get("slow_factor",1.0); body.velocity.z *= bot.get("slow_factor",1.0)
	if not body.is_on_floor(): body.velocity.y -= GRAVITY * delta
	else: body.velocity.y = -1.0
	body.move_and_slide()

func _bot_hitscan(bot: Dictionary, from: Vector3, dir: Vector3, dmg: float) -> void:
	var to := from + dir * 120.0
	var query := PhysicsRayQueryParameters3D.create(from, to, 3)
	query.exclude = [bot["body"].get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	var end := to
	if hit:
		end = hit["position"]
		if hit["collider"] is CharacterBody3D:
			var rel_y: float = end.y - hit["collider"].global_position.y
			var final_dmg := dmg * (2.2 if rel_y > 1.55 else (0.75 if rel_y < 0.75 else 1.0))
			apply_damage(hit["collider"], final_dmg, bot["name"], bot["weapon"])
	_tracer(from + dir * 1.0, end)

func _update_hud() -> void:
	if blind_t > 0.0:
		blind_t = maxf(0.0, blind_t - get_physics_process_delta_time())
		flash_rect.color = Color(1,1,1, clampf(blind_t/1.6, 0.0, 1.0))
	else:
		flash_rect.color = Color(1,1,1,0)
	var id: String = cur_id(); var w := cur_weapon()
	var slots := ""
	for i in inventory.size():
		slots += ("[" + str(i+1) + "]" + (WEAPONS[inventory[i]]["name"].split(" ")[0] if inventory[i] != "" else "-") + "  ")
	var ammo_text := "∞" if w["mag"] == 0 else str(ammo[id][0]) + " / " + str(ammo[id][1])
	var state := "" if alive else "  MUERTO - respawn en %.1f" % respawn_t
	hud_label.text = "%s   ❤ %d   🛡 %d   |   %s   %s%s%s\n%s" % [player_name, maxi(0,int(health)), int(armor), w["name"], ammo_text, "  RECARGANDO..." if reload_t > 0 else "", state, slots]
	score_label.visible = Input.is_key_pressed(KEY_TAB)
	if score_label.visible:
		var lines := ["PUNTAJE - Cabinas Strike 1.6 / cs_sanmiguel (FFA)"]
		var names := scores.keys()
		names.sort_custom(func(a,b): return scores[a][0] > scores[b][0])
		for n in names.slice(0, 18):
			lines.append("%s   %d kills / %d muertes" % [n, scores[n][0], scores[n][1]])
		score_label.text = "\n".join(lines)

# ---------- LAN multiplayer (ENet, no account) ----------
func _on_peer_connected(id: int) -> void:
	feed("Jugador conectado: " + str(id))
	if is_host and in_game: _rebalance_bots() # bot leaves for the human
	rpc_id(id, "register_player", player_name, selected_char)

func _on_peer_disconnected(id: int) -> void:
	if remotes.has(id):
		remotes[id].queue_free(); remotes.erase(id)
	feed("Jugador desconectado: " + str(id))
	if is_host and in_game: _rebalance_bots(1 + multiplayer.get_peers().size()) # bot rejoins

@rpc("any_peer","reliable")
func register_player(rname: String, char_idx: int) -> void:
	var id := multiplayer.get_remote_sender_id()
	if remotes.has(id): return
	var body := make_body(char_idx, rname)
	body.position = spawns[0]
	body.set_meta("peer_id", id); body.set_meta("display_name", rname)
	remotes[id] = body
	scores[rname] = [0,0]
	feed(rname + " entro a Cabinas Strike 1.6")

@rpc("any_peer","unreliable")
func sync_transform(pos: Vector3, ryaw: float, char_idx: int, rname: String) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not remotes.has(id):
		register_player(rname, char_idx)
	if remotes.has(id):
		remotes[id].position = pos
		remotes[id].rotation.y = ryaw + PI

@rpc("any_peer","unreliable")
func shoot_event(from: Vector3, dir: Vector3, weapon_id: String) -> void:
	if WEAPONS.has(weapon_id):
		sfx3d(WEAPONS[weapon_id]["sound"], from, -9.0)
	_tracer(from + dir, from + dir * 60.0)

@rpc("any_peer","reliable")
func take_damage(dmg: float, attacker: String, weapon_id: String = "") -> void:
	apply_damage(player, dmg, attacker, weapon_id)
