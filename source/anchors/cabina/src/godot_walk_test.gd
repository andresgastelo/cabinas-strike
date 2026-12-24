# Loads cabina.glb in Godot, builds trimesh collision for BLD_/PROP_ meshes and walks the real player capsule along a route.
# Godot_console.exe --headless --path <any empty project> --script godot_walk_test.gd -- <path to cabina.glb>
extends SceneTree
const ROUTE := {"counter": [Vector2(1.6, 1.0), Vector2(-.35, 1.5)], "left row": [Vector2(-.3, 3.3), Vector2(-1.95, 3.5), Vector2(-1.95, 6.9)], "behind island": [Vector2(-1.9, 7.5), Vector2(1.9, 7.6)],
	"right row and island east": [Vector2(1.95, 4.2), Vector2(1.95, 7.6)], "owner side": [Vector2(1.95, 3.6), Vector2(-1.85, 3.3), Vector2(-1.9, 1.6), Vector2(-1.85, 3.3), Vector2(1.7, 3.6), Vector2(1.95, 7.6)], "back exit": [Vector2(1.6, 8.3), Vector2(1.6, 12.8)], "back in and out to the street": [Vector2(1.6, 8.0), Vector2(1.95, 7.0), Vector2(1.9, 3.6), Vector2(1.6, -1.2)]}
func _initialize() -> void:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); var e := doc.append_from_file(OS.get_cmdline_user_args()[0], st)
	if e != OK: print("LOAD ERROR ", e); quit(1); return
	var world := doc.generate_scene(st); root.add_child(world); await physics_frame
	var solids := 0
	for mi: MeshInstance3D in world.find_children("*", "MeshInstance3D", true, false):
		if not (mi.name.begins_with("BLD_") or mi.name.begins_with("PROP_")): continue
		var sh := mi.mesh.create_trimesh_shape(); sh.backface_collision = true; var b := StaticBody3D.new(); var c := CollisionShape3D.new(); c.shape = sh; b.add_child(c); root.add_child(b); b.global_transform = mi.global_transform; solids += 1
	for y in [-6.0, 17.0]:      # flat street in front, flat yard behind
		var b := StaticBody3D.new(); var c := CollisionShape3D.new(); var bx := BoxShape3D.new(); bx.size = Vector3(20, 1, 10 if y > 0 else 12); c.shape = bx; b.add_child(c); root.add_child(b); b.global_position = Vector3(0, -.5, -y)
	var p := CharacterBody3D.new(); var cs := CollisionShape3D.new(); var cap := CapsuleShape3D.new(); cap.radius = .32; cap.height = 1.76; cs.shape = cap; cs.position.y = .88; p.add_child(cs); root.add_child(p)
	var sp := world.find_child("SPAWN_PLAYER_01", true, false) as Node3D; p.global_position = sp.global_position + Vector3(0, .05, 0); print("solids ", solids, "  SPAWN_PLAYER_01 forward ", (-sp.global_basis.z).round())
	var ok := true
	for leg in ROUTE:
		for w: Vector2 in ROUTE[leg]:
			var t := Vector3(w.x, 0, -w.y); var n := 0
			while Vector2(p.position.x - t.x, p.position.z - t.z).length() > .08 and n < 400:
				var d := (t - p.position); d.y = 0; d = d.normalized() * 3.0; p.velocity = Vector3(d.x, p.velocity.y - 9.8 / 60.0, d.z); p.move_and_slide(); n += 1; await physics_frame
			if n >= 400: ok = false; print("STUCK on ", leg, " at ", p.position.snapped(Vector3.ONE * .01), " going to ", w); break
		print(leg, "  now at ", p.position.snapped(Vector3.ONE * .01))
	print("GODOT WALK ", "PASS" if ok else "FAIL"); quit(0 if ok else 1)
