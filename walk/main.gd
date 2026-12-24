extends Node3D
# Cabinas Strike, walkable San Miguel: all streets of the agreed map.
# Ground, collision and far shapes are always there; detailed houses and street props load in 60 m cells around the player.
# Built at load from walk/zone.json. Map metres: x east, y north. Godot: (x, height, -y).
# Tests: godot --path . -- --walktest | --shots=DIR | --fps
const ROAD_Y := -0.12          # sidewalk top is 0, the level the hero buildings were made for
const PLATE := Vector3(0.435, 2.37, 0.0)   # centre of the blank plate on PROP_STREET_SIGN
const CELL := 60.0
const NEAR := 170.0             # detailed cells up to here; cheap far shapes beyond
const NO_COLLIDE := ["cable", "leaf", "glass", "net", "grime", "streak", "dry", "yucca", "curt", "frond", "flower"]
var Z: Dictionary
var player: CharacterBody3D
var cam: Camera3D
var hud: Label
var yaw := 0.0
var pitch := 0.0
var auto := false
var only := ""
var auto_dir := Vector3.ZERO

func g(p, h := 0.0) -> Vector3: return Vector3(p[0], h, -p[1])
func v2(p) -> Vector2: return Vector2(p[0], p[1])
func pv(a) -> PackedVector2Array:
	var r := PackedVector2Array()
	for p in a: r.append(v2(p))
	return r

func tex_mat(file: String, metres: float, tint := Color.WHITE) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	var im: Image = (load("res://walk/tex/" + file) as Texture2D).get_image()
	if im.is_compressed(): im.decompress()
	im.generate_mipmaps()
	m.albedo_texture = ImageTexture.create_from_image(im)
	m.albedo_color = tint
	m.roughness = 0.95
	m.uv1_scale = Vector3(1.0 / metres, 1.0 / metres, 1)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

var noise: Texture2D
func make_noise() -> void:
	var f := FastNoiseLite.new()
	f.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	f.frequency = 0.012
	f.fractal_octaves = 5
	f.seed = 5
	var im := f.get_seamless_image(512, 512)
	im.generate_mipmaps()
	noise = ImageTexture.create_from_image(im)

func surf(albedo: Texture2D, normal: Texture2D, rough: float, metal: float, dirt: float, ground := 0.0, uv_mul := 1.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://walk/surface.gdshader")
	if albedo: m.set_shader_parameter("albedo_tex", albedo)
	if normal:
		m.set_shader_parameter("normal_tex", normal)
		m.set_shader_parameter("normal_on", 1.0)
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("rough", rough)
	m.set_shader_parameter("metal", metal)
	m.set_shader_parameter("dirt", dirt)
	m.set_shader_parameter("ground", ground)
	m.set_shader_parameter("uv_mul", uv_mul)
	return m

func ground_mat(file: String, metres: float, kind: float) -> ShaderMaterial:
	return surf(tex_mat(file, metres).albedo_texture, null, 0.93, 0.0, 1.0, kind, 1.0 / metres)

func flat_mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.95
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m

func add_flat(st: SurfaceTool, poly: PackedVector2Array, h: float) -> void:
	var t := Geometry2D.triangulate_polygon(poly)
	for i in range(0, t.size(), 3):
		var a := poly[t[i]]
		var b := poly[t[i + 1]]
		var c := poly[t[i + 2]]
		if (b - a).cross(c - a) > 0.0:   # Godot fronts are clockwise, seen from above
			var s := b
			b = c
			c = s
		for p in [a, b, c]:
			st.set_normal(Vector3.UP)
			st.set_uv(p)
			st.add_vertex(Vector3(p.x, h, -p.y))

func commit(st: SurfaceTool, mat: Material, nm: String, parent: Node3D, solid: bool) -> void:
	var me := st.commit()
	if me == null or me.get_surface_count() == 0: return
	var mi := MeshInstance3D.new()
	mi.mesh = me
	mi.name = nm
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	if solid: solid_mesh(mi)

func solid_mesh(mi: MeshInstance3D) -> void:
	var sh := mi.mesh.create_trimesh_shape()
	if sh == null: return
	sh.backface_collision = true
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	c.shape = sh
	b.add_child(c)
	mi.add_child(b)

func new_st() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st

# ---------- merging: few big pieces instead of thousands of small ones ----------
var far_mat: ShaderMaterial
var cells := {}              # Vector2i -> {lots, props, signs, far, node}
var jobs := []               # small steps of the cell being built
var here := Vector2i(99999, 0)
var want := []
var house := {}
var prop := {}
var HM: Array
var grime := {}
var flat: ShaderMaterial     # every plain colour becomes a vertex colour in this one material
var src_cache := {}
var mat_cache := {}
const TINTS := [Color(1, 1, 1), Color(0.90, 0.93, 0.98), Color(1.0, 0.94, 0.86), Color(0.86, 0.84, 0.82), Color(0.97, 0.90, 0.88), Color(0.88, 0.93, 0.86)]
var batches := {}
func pieces(mesh: Mesh, tint: int) -> Array:
	var key := [mesh, tint]
	if src_cache.has(key): return src_cache[key]
	var out := []
	for i in mesh.get_surface_count():
		var m := mesh.surface_get_material(i) as BaseMaterial3D
		var a := mesh.surface_get_arrays(i)
		for k in [Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS, Mesh.ARRAY_COLOR]: a[k] = null
		var plain := m.albedo_texture == null and m.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and m.roughness > 0.15
		if plain or not m.normal_enabled: a[Mesh.ARRAY_TANGENT] = null
		if a[Mesh.ARRAY_TEX_UV] == null:
			var uv := PackedVector2Array()
			uv.resize(a[Mesh.ARRAY_VERTEX].size())
			a[Mesh.ARRAY_TEX_UV] = uv
		var solid := m.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED and not plain and m.albedo_texture != null and not m.emission_enabled
		var use: Material = m
		if plain or solid:
			var c := PackedColorArray()
			c.resize(a[Mesh.ARRAY_VERTEX].size())
			c.fill(m.albedo_color if plain else (TINTS[tint] if m.resource_name.begins_with("w_") or m.resource_name == "brick" else Color.WHITE))
			a[Mesh.ARRAY_COLOR] = c
		if plain: use = flat
		elif solid:
			if not mat_cache.has(m): mat_cache[m] = surf(m.albedo_texture, m.normal_texture if m.normal_enabled else null, m.roughness, m.metallic, 1.0)
			use = mat_cache[m]
		elif m.albedo_texture != null: m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		var am := ArrayMesh.new()
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		out.append([use, am])
	src_cache[key] = out
	return out

func batch(cell: String, mesh: Mesh, t: Transform3D, tint := 0) -> void:
	for p in pieces(mesh, tint):
		var k := [cell, p[0]]
		if not batches.has(k): batches[k] = SurfaceTool.new()
		batches[k].append_from(p[1], 0, t)

func flush_batches(parent: Node3D, reach: float) -> void:
	for k in batches:
		var mi := MeshInstance3D.new()
		mi.mesh = batches[k].commit()
		mi.material_override = k[1]
		mi.name = k[0]
		if reach > 0.0: mi.visibility_range_end = reach
		parent.add_child(mi)
	batches.clear()

func layer(nm: String) -> Node3D:
	var n := Node3D.new()
	n.name = nm
	add_child(n)
	return n

func build_ground() -> void:
	var land := pv(Z.land)
	var roads := layer("ROADS_replaceable")
	var st := new_st()
	add_flat(st, land, ROAD_Y)
	commit(st, ground_mat("road.jpg", 4.0, 1.0), "Base", roads, true)
	var bufs := []
	for r in Z.roads:
		if r.cls == "pedestrian": continue
		for b in Geometry2D.offset_polyline(pv(r.pts), r.w / 2.0, Geometry2D.JOIN_ROUND, Geometry2D.END_ROUND):
			if Geometry2D.is_polygon_clockwise(b): continue
			var bb := Rect2(b[0], Vector2.ZERO)
			for p in b: bb = bb.expand(p)
			bufs.append([bb, b])
	var paint := flat_mat(Color(0.62, 0.60, 0.54))
	var yellow := flat_mat(Color(0.66, 0.47, 0.10))
	for r in Z.roads:                      # worn centre dashes, one node per street way
		if r.cls in ["service", "living_street", "pedestrian"] or r.cls.ends_with("_link"): continue
		var s := new_st()
		var acc := 0.0
		for i in range(r.pts.size() - 1):
			var a := v2(r.pts[i])
			var b := v2(r.pts[i + 1])
			var n := (b - a).normalized().orthogonal() * 0.06
			var l := a.distance_to(b)
			var x := 0.0
			while x < l:
				if fmod(acc + x, 7.0) < 3.0 and x + 1.0 <= l:
					var p := a.lerp(b, x / l)
					var q := a.lerp(b, (x + 1.0) / l)
					add_flat(s, PackedVector2Array([p - n, q - n, q + n, p + n]), ROAD_Y + 0.012)
				x += 1.0
			acc += l
		commit(s, yellow if r.cls == "residential" else paint, "%s_%s" % [r.id if r.id != "" else "ST_x", String(r.name).replace(" ", "_")], roads, false)
	var walks := layer("SIDEWALKS")
	var smat := ground_mat("sidewalk.jpg", 3.0, 2.0)
	var cmat := ground_mat("conc.jpg", 2.0, 2.0)
	var T := 20.0
	var full := Rect2(land[0], Vector2.ZERO)
	for p in land: full = full.expand(p)
	var bx := floori(full.position.x / T)
	var by := floori(full.position.y / T)
	for cx in range(0, ceili(full.size.x / T / 6.0) + 1):       # 120 m chunks, clipped in 20 m tiles
		for cy in range(0, ceili(full.size.y / T / 6.0) + 1):
			var top := new_st()
			var curb := new_st()
			var zone := Rect2(Vector2(bx + cx * 6, by + cy * 6) * T, Vector2(T, T) * 6.0)
			var close := bufs.filter(func(b): return zone.intersects(b[0]))
			for i in range(6):
				for j in range(6):
					var o := Vector2(bx + cx * 6 + i, by + cy * 6 + j) * T
					var rect := Rect2(o, Vector2(T, T))
					if not rect.intersects(full): continue
					var polys: Array = Geometry2D.intersect_polygons(PackedVector2Array([o, o + Vector2(T, 0), o + Vector2(T, T), o + Vector2(0, T)]), land)
					for b in close:
						if polys.is_empty(): break
						if not rect.intersects(b[0]): continue
						var nx := []
						for p in polys:
							for q in Geometry2D.clip_polygons(p, b[1]):
								if not Geometry2D.is_polygon_clockwise(q): nx.append(q)
						polys = nx
					for p in polys:
						add_flat(top, p, 0.0)
						for k in range(p.size()):
							var a: Vector2 = p[k]
							var b2: Vector2 = p[(k + 1) % p.size()]
							var on := false
							for ax in 2:
								for e in [o[ax], o[ax] + T]:
									if absf(a[ax] - e) < 0.01 and absf(b2[ax] - e) < 0.01: on = true
							if on or a.distance_to(b2) < 0.01: continue
							var nn := (b2 - a).normalized().orthogonal()
							var qd := [Vector3(a.x, 0, -a.y), Vector3(b2.x, 0, -b2.y), Vector3(b2.x, ROAD_Y, -b2.y), Vector3(a.x, 0, -a.y), Vector3(b2.x, ROAD_Y, -b2.y), Vector3(a.x, ROAD_Y, -a.y)]
							for q in qd:
								curb.set_normal(Vector3(nn.x, 0, -nn.y))
								curb.set_uv(Vector2(q.x + q.z, q.y * 2.0))
								curb.add_vertex(q)
			commit(top, smat, "Walk_%d_%d" % [cx, cy], walks, true)
			commit(curb, cmat, "Curb_%d_%d" % [cx, cy], walks, true)
	var grass := ground_mat("grass.jpg", 5.0, 3.0)
	var i := 0
	for p in Z.parks:                      # grass, cut out where streets cross it
		var gs := new_st()
		var pp := pv(p)
		if Geometry2D.is_polygon_clockwise(pp): pp.reverse()
		var bb := Rect2(pp[0], Vector2.ZERO)
		for q in pp: bb = bb.expand(q)
		var polys: Array = Geometry2D.intersect_polygons(pp, land)
		for b in bufs:
			if not bb.intersects(b[0]): continue
			var nx := []
			for q in polys:
				for w in Geometry2D.clip_polygons(q, b[1]):
					if not Geometry2D.is_polygon_clockwise(w): nx.append(w)
			polys = nx
		for q in polys: add_flat(gs, q, 0.03)
		commit(gs, grass, "Park_%d" % i, walks, false)
		i += 1
	var ps := new_st()
	for p in Z.paths:
		var a := Vector2(p[0], p[1])
		var b := Vector2(p[2], p[3])
		var n := (b - a).normalized()
		add_flat(ps, PackedVector2Array([a - n * 0.8 - n.orthogonal(), b + n * 0.8 - n.orthogonal(), b + n * 0.8 + n.orthogonal(), a - n * 0.8 + n.orthogonal()]), 0.045)
	commit(ps, cmat, "Park_paths", walks, false)

func box(parent: Node3D, a: Vector3, b: Vector3, h: float, th: float, mat: Material, solid_h: float) -> void:
	var d := b - a
	var body := StaticBody3D.new()
	body.position = (a + b) / 2.0
	body.rotation.y = atan2(-d.z, d.x)
	var c := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = Vector3(d.length() + th, solid_h, th)
	c.shape = bs
	c.position.y = solid_h / 2.0
	body.add_child(c)
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(d.length() + th, h, th)
	mi.mesh = bm
	mi.position.y = h / 2.0
	mi.material_override = mat
	body.add_child(mi)
	parent.add_child(body)

func build_edges() -> void:
	var e := layer("EDGES")
	var wall := flat_mat(Color(0.55, 0.52, 0.47))
	for i in range(Z.land.size()):
		var a := g(Z.land[i], ROAD_Y)
		var b := g(Z.land[(i + 1) % Z.land.size()], ROAD_Y)
		var south: bool = i < Z.edge.size() - 1
		box(e, a, b, 1.0 if south else 3.6, 0.25, wall, 8.0)
		if south:                         # cliff face down to the beach
			var st := new_st()
			for q in [a, b, b + Vector3(0, -45, 25), a, b + Vector3(0, -45, 25), a + Vector3(0, -45, 25)]:
				st.set_normal(Vector3(0, 0.4, 0.9).normalized())
				st.set_uv(Vector2(q.x, q.y) / 6.0)
				st.add_vertex(q)
			commit(st, flat_mat(Color(0.40, 0.34, 0.26)), "Cliff_%d" % i, e, false)
	var sea := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(9000, 9000)
	sea.mesh = pm
	sea.position = Vector3(0, -45, 4250)
	var sm := flat_mat(Color(0.20, 0.27, 0.30))
	sm.roughness = 0.25
	sea.material_override = sm
	e.add_child(sea)

func build_heroes() -> void:
	var h := layer("HEROES")
	for n in Z.heroes:
		for part in [n[1], n[2]]:
			var s: Node3D = (load("res://" + part) as PackedScene).instantiate()
			h.add_child(s)
			for mi in s.find_children("*", "MeshInstance3D", true, false):
				var skip := false
				var low := String(mi.name).to_lower()
				for w in NO_COLLIDE:
					if low.contains(w): skip = true
				if not skip: solid_mesh(mi)
				batch(n[0], mi.mesh, mi.global_transform)
				mi.mesh = null
	flush_batches(h, 900.0)

func build_fill() -> void:
	HM = JSON.parse_string(FileAccess.get_file_as_string("res://walk/houses.json"))
	var f := layer("FILL_placeholder_houses")
	var src: Node3D = (load("res://walk/houses.glb") as PackedScene).instantiate()
	var meshes := {}
	for mi in src.find_children("*", "MeshInstance3D", true, false): meshes[String(mi.name)] = [mi.mesh, mi.get_aabb()]
	var groups := {}
	far_mat = far_material(0.0)
	var walls := []
	for i in HM.size():
		house[i] = meshes["HOUSE_%02d" % i][0]
		walls.append(wall_colour(house[i]))
	var one := BoxMesh.new()
	one.size = Vector3.ONE
	for l in Z.lots:
		cell_at(l).lots.append(l)
		var body: StaticBody3D = cell_at(l).body
		var c := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = Vector3(8.0 * l[3], 14.0, 12.0 * l[4])
		c.shape = bs
		c.transform = Transform3D(Basis(Vector3.UP, l[2]), g(l, 7.0)) * Transform3D(Basis(), Vector3(0, 0, -6.0 * l[4]))
		body.add_child(c)
	for k in cells:                          # far shapes: one draw per cell, swapped for the detailed houses nearby
		var c: Dictionary = cells[k]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = one
		mm.instance_count = c.lots.size()
		var o := Vector3((k.x + 0.5) * CELL, 0, -(k.y + 0.5) * CELL)
		for i in c.lots.size():
			var l: Array = c.lots[i]
			var info: Dictionary = HM[int(l[5])]
			var back: float = info.back * l[4]
			var h: float = info.top - 0.95
			var t := Transform3D(Basis(Vector3.UP, l[2]), g(l, h / 2.0) - o) * Transform3D(Basis.from_scale(Vector3(8.0 * l[3], h, 12.0 * l[4] - back)), Vector3(0, 0, -6.0 * l[4] - back / 2.0))
			mm.set_instance_transform(i, t)
			mm.set_instance_color(i, walls[int(l[5])] * TINTS[tint_of(l)])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.position = o
		mi.material_override = far_mat
		mi.name = "Far_%d_%d" % [k.x, k.y]
		f.add_child(mi)
		c.far = mi
	build_blocks(f)
	for p in Z.trees: put(groups, "PROP_TREE" if absi(hash(p[0])) % 3 else "PROP_TREE2", Transform3D(Basis(Vector3.UP, p[2]).scaled(Vector3.ONE * p[3]), g(p)))
	for p in Z.poles:
		put(groups, "PROP_POLE", Transform3D(Basis(Vector3.UP, p[2]), g(p)))
		var c := CollisionShape3D.new()
		var cs := CylinderShape3D.new()
		cs.radius = 0.17
		cs.height = 9.0
		c.shape = cs
		c.position = g(p, 4.5)
		cell_at(p).body.add_child(c)
	for nm in ["PROP_TREE", "PROP_TREE2"]:       # leaf cards: crisp cut-outs lit from both sides
		var me: Mesh = meshes[nm][0]
		for i in me.get_surface_count():
			var m := me.surface_get_material(i) as BaseMaterial3D
			if m.albedo_texture == null: continue
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
			m.alpha_scissor_threshold = 0.4
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
			m.backlight_enabled = true
			m.backlight = Color(0.22, 0.28, 0.08)
			m.roughness = 0.8
	for k in groups:
		var nm: String = k[0]
		var arr: Array = groups[k]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = meshes[nm][0]
		mm.instance_count = arr.size()
		var mid := Vector3.ZERO
		for t in arr: mid += t.origin / arr.size()
		for i in arr.size(): mm.set_instance_transform(i, arr[i].translated(-mid))
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.position = mid
		mi.name = "%s_%d_%d" % [nm, k[1], k[2]]
		mi.visibility_range_end = 220.0
		f.add_child(mi)
	var lines := SurfaceTool.new()          # sagging wires between neighbouring poles
	lines.begin(Mesh.PRIMITIVE_LINES)
	for i in range(Z.poles.size() - 1):
		var a = Z.poles[i]
		var b = Z.poles[i + 1]
		if a[3] != b[3] or v2(a).distance_to(v2(b)) > 42.0: continue
		for w in 5:
			var o := Vector3(0.18 * w - 0.4, 8.4 - 0.55 * w, 0)
			for s in 10:
				for t in [s / 10.0, (s + 1) / 10.0]: lines.add_vertex(g(a).lerp(g(b), t) + o - Vector3(0, (0.7 + 0.15 * w) * 4.0 * t * (1.0 - t), 0))
	var lm := StandardMaterial3D.new()
	lm.albedo_color = Color(0.03, 0.03, 0.03)
	lm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	commit(lines, lm, "Wires", f, false)
	src.free()

func cell_at(p) -> Dictionary:
	var k := Vector2i(floori(p[0] / CELL), floori(p[1] / CELL))
	if not cells.has(k):
		var b := StaticBody3D.new()
		add_child(b)
		cells[k] = {lots = [], props = [], signs = [], far = null, node = null, body = b}
	return cells[k]

func tint_of(l) -> int: return absi(hash([l[0], l[1]])) % TINTS.size()

func far_material(sides: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://walk/facade.gdshader")
	m.set_shader_parameter("noise_tex", noise)
	m.set_shader_parameter("all_sides", sides)
	return m

func wall_colour(mesh: Mesh) -> Color:           # average colour of the painted front, so near and far match
	var best := Color(0.55, 0.50, 0.44)
	for i in mesh.get_surface_count():
		var m := mesh.surface_get_material(i) as BaseMaterial3D
		if m.albedo_texture == null or not m.resource_name.begins_with("w_"): continue
		if not grime.has(m):
			var im := m.albedo_texture.get_image()
			if im.is_compressed(): im.decompress()
			im.resize(1, 1, Image.INTERPOLATE_TRILINEAR)
			grime[m] = im.get_pixel(0, 0)
		best = grime[m]
	return best

func build_blocks(f: Node3D) -> void:            # real outlines from OpenStreetMap, invented fronts
	var cols := [Color(0.72, 0.68, 0.60), Color(0.62, 0.60, 0.57), Color(0.74, 0.62, 0.46), Color(0.55, 0.60, 0.63), Color(0.70, 0.50, 0.40), Color(0.78, 0.76, 0.72)]
	var m := far_material(1.0)
	for q in Z.blocks:
		var P := pv(q[0])
		if Geometry2D.is_polygon_clockwise(P): P.reverse()
		var o: Vector2 = P[0]
		var c: Color = cols[absi(hash(o)) % cols.size()]
		var st := new_st()
		st.set_color(c)
		for i in P.size():
			var a := P[i]
			var b := P[(i + 1) % P.size()]
			var n := (b - a).normalized().orthogonal() * -1.0
			for w in [[a, 0.0], [a, q[1]], [b, q[1]], [a, 0.0], [b, q[1]], [b, 0.0]]:
				st.set_normal(Vector3(n.x, 0, -n.y))
				st.set_uv(Vector2.ZERO)
				st.add_vertex(Vector3(w[0].x, w[1], -w[0].y))
		add_flat(st, P, q[1] - 0.4)
		commit(st, m, "Block", f, true)
		var mi: MeshInstance3D = f.get_child(f.get_child_count() - 1)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var wm := ground_mat("brick_dusty.jpg", 2.4, 0.0)
	var groups := {}
	for w in Z.walls:                               # perimeter walls of schools and clubs
		var k := Vector2i(floori(w[0] / 240.0), floori(w[1] / 240.0))
		if not groups.has(k): groups[k] = new_st()
		var a := Vector3(w[0], 0, -w[1])
		var b := Vector3(w[2], 0, -w[3])
		var d := (b - a).normalized()
		var n := Vector3(-d.z, 0, d.x) * 0.09
		var l := a.distance_to(b)
		for s in [1.0, -1.0]:
			for v in [[a, 0.0, 0.0], [a, 2.7, 0.0], [b, 2.7, l], [a, 0.0, 0.0], [b, 2.7, l], [b, 0.0, l]]:
				groups[k].set_normal(n.normalized() * s)
				groups[k].set_color(Color.WHITE)
				groups[k].set_uv(Vector2(v[2], v[1]))
				groups[k].add_vertex(v[0] + n * s + Vector3(0, v[1], 0))
		for v in [a - n, a + n, b + n, a - n, b + n, b - n]:
			groups[k].set_normal(Vector3.UP)
			groups[k].set_color(Color.WHITE)
			groups[k].set_uv(Vector2(v.x, v.z))
			groups[k].add_vertex(v + Vector3(0, 2.7, 0))
	for k in groups: commit(groups[k], wm, "Walls_%d_%d" % [k.x, k.y], f, true)

# ---------- loading around the player ----------
func plan_cell(k: Vector2i) -> void:             # queue the cell as many small steps
	var c: Dictionary = cells[k]
	var n := Node3D.new()
	n.name = "Cell_%d_%d" % [k.x, k.y]
	c.node = n
	for l in c.lots: jobs.append(func():
		batch("H", house[int(l[5])], Transform3D(Basis(Vector3.UP, l[2]) * Basis.from_scale(Vector3(l[3], 1, l[4])), g(l)), tint_of(l))
		var info: Dictionary = HM[int(l[5])]
		var back: float = info.back * l[4]
		var h: float = info.top - 1.0      # hides what stands behind the house
		var oc := OccluderInstance3D.new()
		var ob := BoxOccluder3D.new()
		ob.size = Vector3(8.0 * l[3] - 0.1, h, 12.0 * l[4] - back - 0.8)
		oc.occluder = ob
		oc.transform = Transform3D(Basis(Vector3.UP, l[2]), g(l, h / 2.0)) * Transform3D(Basis(), Vector3(0, 0, -6.0 * l[4] - back / 2.0))
		n.add_child(oc))
	for i in range(0, c.props.size(), 6): jobs.append(func():
		for p in c.props.slice(i, i + 6): batch("P", prop[p[0]], Transform3D(Basis(Vector3.UP, p[3]), g([p[1], p[2]], p[4]))))
	jobs.append(func():
		var all := batches
		batches = {}
		var rest := []
		for q in all: rest.append(func():
			var mi := MeshInstance3D.new()
			mi.mesh = all[q].commit()
			mi.material_override = q[1]
			mi.name = q[0]
			if q[0] == "P": mi.visibility_range_end = 160.0
			n.add_child(mi))
		for s in c.signs: rest.append(func(): add_sign(n, s))
		rest.append(func():
			add_child(n)
			if c.far: c.far.visible = false)
		jobs = rest + jobs)

func stream(budget_us: int) -> void:
	var k := Vector2i(floori(player.position.x / CELL), floori(-player.position.z / CELL))
	if k != here:
		here = k
		want.clear()
		var r := ceili(NEAR / CELL)
		for i in range(-r, r + 1):
			for j in range(-r, r + 1):
				var q := k + Vector2i(i, j)
				if cells.has(q) and Vector2(i, j).length() * CELL <= NEAR: want.append(q)
		want.sort_custom(func(a, b): return (a - k).length_squared() < (b - k).length_squared())
		for q in cells:
			var c: Dictionary = cells[q]
			if c.node and c.node.is_inside_tree() and Vector2(q - k).length() * CELL > NEAR + 80.0:
				c.node.queue_free()
				c.node = null
				if c.far: c.far.visible = true
	var t := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t < budget_us:
		if jobs.is_empty():
			var nx = null
			for q in want:
				if cells[q].node == null:
					nx = q
					break
			if nx == null: return
			plan_cell(nx)
		(jobs.pop_front() as Callable).call()

func settle() -> void: stream(60000000)          # everything around the player at once, after a jump

func _process(_dt: float) -> void:
	if player: stream(2500)

func build_props() -> void:
	var f := layer("STREET_PROPS")
	var src: Node3D = (load("res://street_props/street_props.glb") as PackedScene).instantiate()
	for mi in src.find_children("*", "MeshInstance3D", true, false): prop[String(mi.name)] = mi.mesh
	for p in Z.props:
		var t := Transform3D(Basis(Vector3.UP, p[3]), g([p[1], p[2]], p[4]))
		var home := cell_at([p[1], p[2]])
		home.props.append(p)
		if p[0] in ["PROP_SPEED_BUMP", "PROP_MANHOLE", "PROP_CONES"]: continue
		var bb: AABB = prop[p[0]].get_aabb()
		if p[0].ends_with("_SIGN"): bb = AABB(Vector3(-0.06, 0, -0.06), Vector3(0.12, 2.5, 0.12))
		if p[0] == "PROP_HELADERO_CART": bb = AABB(Vector3(-0.5, 0, -0.95), Vector3(1.0, 1.2, 1.9))
		if p[0] == "PROP_BUS_STOP": bb = AABB(Vector3(-1.65, 0, -0.7), Vector3(3.3, 2.7, 0.7))
		var c := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = bb.size
		c.shape = bs
		c.transform = t * Transform3D(Basis(), bb.get_center())
		home.body.add_child(c)
	for n in Z.signs: cell_at(n).signs.append(n)
	src.free()

func add_sign(f: Node3D, n: Array) -> void:   # real street names on both faces of the corner plates
		for side in [1.0, -1.0]:
			var l := Label3D.new()
			l.text = String(n[3]).replace("Avenida ", "Av. ").replace("Calle ", "Ca. ").replace("Pasaje ", "Psje. ")
			l.font_size = 64
			l.outline_size = 0
			l.width = 1500
			l.pixel_size = minf(0.0016, 0.021 / maxf(l.text.length(), 1.0))
			l.double_sided = false
			l.visibility_range_end = 45.0
			var o := Transform3D(Basis(Vector3.UP, 0.0 if side > 0.0 else PI), Vector3(PLATE.x, PLATE.y, PLATE.z + 0.014 * side))
			l.transform = Transform3D(Basis(Vector3.UP, n[2]), g(n)) * o
			f.add_child(l)

func cab(x: float, y: float, h := 0.0) -> Vector3:      # cabina floor plan: x along the front, y into the shop
	return Transform3D(Basis(Vector3.UP, Z.cabina[2]), g(Z.cabina, 0.006)) * Vector3(x, h, -y)

func build_cabina() -> void:
	var f := layer("CABINA_walk_in")
	var s: Node3D = (load("res://cabina/cabina.glb") as PackedScene).instantiate()
	s.transform = Transform3D(Basis(Vector3.UP, Z.cabina[2]), g(Z.cabina, 0.006))      # 6 mm above the sidewalk
	f.add_child(s)
	for mi in s.find_children("*", "MeshInstance3D", true, false):
		if not String(mi.name).begins_with("DECO"): solid_mesh(mi)
		batch("Cabina", mi.mesh, mi.global_transform)
		mi.mesh = null
	flush_batches(f, 0.0)
	for n in s.find_children("LIGHT_*", "", true, false):
		var l := OmniLight3D.new()
		l.light_color = Color(0.86, 0.95, 1.0)
		l.light_energy = 1.3
		l.omni_range = 5.5
		l.omni_attenuation = 1.3
		l.distance_fade_enabled = true
		l.distance_fade_begin = 40.0
		f.add_child(l)
		l.global_position = n.global_position - Vector3(0, 0.15, 0)

func put(d: Dictionary, nm: String, t: Transform3D) -> void:
	var k := [nm, floori(t.origin.x / 120.0), floori(t.origin.z / 120.0)]
	if not d.has(k): d[k] = []
	d[k].append(t)

func build_sky() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()      # bright, hazy Lima overcast
	sm.sky_top_color = Color(0.55, 0.62, 0.70)
	sm.sky_horizon_color = Color(0.80, 0.82, 0.83)
	sm.ground_bottom_color = Color(0.45, 0.45, 0.44)
	sm.ground_horizon_color = Color(0.78, 0.80, 0.81)
	sky.sky_material = sm
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.85
	if RenderingServer.get_rendering_device() != null:      # Forward+: contact shadows and bounced light
		e.ssao_enabled = true
		e.ssao_radius = 1.6
		e.ssao_intensity = 3.2
		e.ssao_power = 1.6
		e.ssao_light_affect = 0.25
		e.ssil_enabled = true
		e.ssil_intensity = 0.8
	e.adjustment_enabled = true
	e.adjustment_saturation = 0.90
	e.adjustment_contrast = 1.06
	e.set("tonemap_mode", 4 if Engine.get_version_info().hex >= 0x040400 else 2)   # AgX where the engine has it
	e.tonemap_exposure = 1.15
	e.fog_enabled = true
	e.fog_light_color = Color(0.78, 0.80, 0.82)
	e.fog_density = 0.0016
	e.fog_sky_affect = 0.2
	we.environment = e
	add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, 35, 0)
	sun.light_color = Color(1, 0.96, 0.88)
	sun.light_energy = 1.05
	sun.light_angular_distance = 2.5          # hazy sun, soft shadow edges
	sun.shadow_blur = 1.6
	RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
	RenderingServer.directional_shadow_atlas_set_size(8192, true)
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 70.0
	add_child(sun)

func build_player() -> void:
	player = CharacterBody3D.new()
	var c := CollisionShape3D.new()
	var cs := CapsuleShape3D.new()
	cs.radius = 0.32
	cs.height = 1.76
	c.shape = cs
	c.position.y = 0.88
	player.add_child(c)
	player.floor_max_angle = deg_to_rad(56)       # lets the capsule roll over 12 cm curbs
	player.floor_snap_length = 0.3
	cam = Camera3D.new()
	cam.position.y = 1.64
	cam.fov = 72
	cam.near = 0.06
	cam.far = 1500
	player.add_child(cam)
	add_child(player)
	go("estacio")
	var cl := CanvasLayer.new()
	hud = Label.new()
	hud.position = Vector2(24, 20)
	hud.add_theme_font_size_override("font_size", 22)
	hud.add_theme_color_override("font_outline_color", Color.BLACK)
	hud.add_theme_constant_override("outline_size", 6)
	cl.add_child(hud)
	add_child(cl)

func go(stop: String) -> void:
	player.position = g(Z.stops[stop], 0.3)
	player.velocity = Vector3.ZERO
	settle()
	var c: Array = Z.centres.get(stop, Z.stops[stop])
	yaw = atan2(-(c[0] - Z.stops[stop][0]), c[1] - Z.stops[stop][1])

func street() -> String:
	var p := Vector2(player.position.x, -player.position.z)
	var best := 25.0
	var nm := ""
	for r in Z.roads:
		if r.name == "": continue
		for i in range(r.pts.size() - 1):
			var d := p.distance_to(Geometry2D.get_closest_point_to_segment(p, v2(r.pts[i]), v2(r.pts[i + 1])))
			if d < best:
				best = d
				nm = r.name
	return nm

func _ready() -> void:
	var t := Time.get_ticks_msec()
	Z = JSON.parse_string(FileAccess.get_file_as_string("res://walk/zone.json"))
	make_noise()
	flat = surf(null, null, 0.7, 0.0, 0.75)
	build_sky()
	if OS.has_feature("editor"): print("T build_sky ", Time.get_ticks_msec() - t)
	build_ground()
	if OS.has_feature("editor"): print("T build_ground ", Time.get_ticks_msec() - t)
	build_edges()
	if OS.has_feature("editor"): print("T build_edges ", Time.get_ticks_msec() - t)
	build_heroes()
	if OS.has_feature("editor"): print("T build_heroes ", Time.get_ticks_msec() - t)
	build_fill()
	if OS.has_feature("editor"): print("T build_fill ", Time.get_ticks_msec() - t)
	build_props()
	if OS.has_feature("editor"): print("T build_props ", Time.get_ticks_msec() - t)
	build_cabina()
	if OS.has_feature("editor"): print("T build_cabina ", Time.get_ticks_msec() - t)
	build_player()
	if OS.has_feature("editor"): print("T build_player ", Time.get_ticks_msec() - t)
	print("BUILT in %d ms, lots %d" % [Time.get_ticks_msec() - t, Z.lots.size()])
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="): only = a.trim_prefix("--only=")
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--walktest"): walktest(int(a.trim_prefix("--walktest=")) if "=" in a else -1)
		elif a.begins_with("--shots="): shots(a.trim_prefix("--shots="))
		elif a == "--fps": fps()
		elif a == "--no-occlusion": get_viewport().use_occlusion_culling = false
	if not auto: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _unhandled_input(ev: InputEvent) -> void:
	if auto: return
	if ev is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		yaw -= ev.relative.x * 0.0022
		pitch = clampf(pitch - ev.relative.y * 0.0022, -1.5, 1.5)
	elif ev is InputEventMouseButton and ev.pressed: Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	elif ev is InputEventKey and ev.pressed and not ev.echo:
		match ev.keycode:
			KEY_ESCAPE: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_1: go("estacio")
			KEY_2: go("comisaria")
			KEY_3: go("mercado")
			KEY_4:
				player.position = cab(1.6, -3.5, 0.3)
				settle()
			KEY_5: go("open_plaza")
			KEY_6: go("plaza_west")
			KEY_7: go("plaza_east")
			KEY_8: go("libreria_block_887")
			KEY_9: go("media_luna")
			KEY_0: go("hostal_dorado")

func _physics_process(dt: float) -> void:
	if player == null: return
	var v := auto_dir
	if not auto:
		var k := func(x): return 1.0 if Input.is_physical_key_pressed(x) else 0.0
		var i := Vector3(k.call(KEY_D) - k.call(KEY_A), 0, k.call(KEY_S) - k.call(KEY_W))
		v = (Basis(Vector3.UP, yaw) * i).normalized() * (7.5 if Input.is_physical_key_pressed(KEY_SHIFT) else 4.2)
		player.rotation.y = yaw
		cam.rotation.x = pitch
	player.velocity.x = v.x
	player.velocity.z = v.z
	if player.is_on_floor():
		if not auto and Input.is_physical_key_pressed(KEY_SPACE): player.velocity.y = 4.6
	else: player.velocity.y -= 12.0 * dt
	player.move_and_slide()
	if player.position.y < -20.0: go("estacio")
	if not auto and Engine.get_physics_frames() % 20 == 0:
		hud.text = "%s\n%d FPS   WASD move, Shift run, Space jump, 0 to 9 places, Esc mouse" % [street(), Engine.get_frames_per_second()]

# ---------- automatic checks ----------
func walktest(part: int) -> void:          # -1 everything, 0.. one route, 99 only walls, cabina and houses
	auto = true
	var fast := 8
	Engine.time_scale = fast
	Engine.physics_ticks_per_second = 60 * fast      # same step size as normal play
	Engine.max_physics_steps_per_frame = 64
	for i in 60: await get_tree().physics_frame
	var ok := true
	for r in Z.route.size():
		if part >= 0 and r != part: continue
		player.position = g(Z.route[r][0], 0.3)
		var low := 9.0
		var high := -9.0
		var steps := 0
		var stuck := 0
		var dist := 0.0
		for p in Z.route[r]:
			var n := 0
			while Vector2(player.position.x - p[0], player.position.z + p[1]).length() > 1.2:
				var d := g(p) - player.position
				d.y = 0
				auto_dir = d.normalized() * 6.0
				var b := player.position
				await get_tree().physics_frame
				dist += b.distance_to(player.position)
				low = minf(low, player.position.y)
				high = maxf(high, player.position.y)
				steps += 1
				n += 1
				if n > 240:
					stuck += 1
					print("STUCK near ", player.position)
					player.position = g(p, 0.3)
					break
		ok = ok and stuck == 0 and low > -0.3
		print("ROUTE %s: %d m, %d s of walking, height %.2f to %.2f, stuck %d" % [Z.route_names[r], dist, steps / 60.0, low, high, stuck])
	if part >= 0 and part != 99:
		print("WALKTEST ", "PASS" if ok else "FAIL")
		get_tree().quit()
		return
	# walk from the street over the curb into each hero facade: must climb and must stop
	for t in [["estacio", Vector2(-0.446, -0.895), 8.3], ["comisaria", Vector2(-0.883, 0.469), 7.5], ["mercado", Vector2(0.375, 0.927), 0.0]]:
		go(t[0])
		auto_dir = Vector3.ZERO
		for i in 40: await get_tree().physics_frame
		var a := player.position
		auto_dir = Vector3(t[1].x, 0, -t[1].y) * 5.0
		for i in 360: await get_tree().physics_frame
		var d := Vector2(player.position.x - a.x, player.position.z - a.z).length()
		ok = ok and d < 29.0 and player.position.y > -0.05
		print("WALL %s: started %.2f, stopped after %.1f m (30 m if nothing stops it), height %.2f, facade expected at %.1f m" % [t[0], a.y, d, player.position.y, t[2]])
	for k in ["hostal_dorado", "open_plaza", "plaza_west", "plaza_east"]:       # new blocks: a fence or wall must stop the player before the middle
		if not Z.stops.has(k): continue
		auto_dir = Vector3.ZERO
		player.position = g(Z.stops[k], 0.3)
		for i in 40: await get_tree().physics_frame
		var a := player.position
		auto_dir = (g(Z.centres[k]) - g(Z.stops[k])).normalized() * 6.0
		for i in 60 * 30: await get_tree().physics_frame
		var gone := Vector2(player.position.x - a.x, player.position.z - a.z).length()
		var whole := v2(Z.centres[k]).distance_to(v2(Z.stops[k]))
		ok = ok and gone < whole - 1.0 and player.position.y > -0.3
		print("WALL %s: stopped after %.1f m, middle of the building at %.1f m" % [k, gone, whole])
	# in through the cabina front door, past the counter and every row, out of the back and in again
	auto_dir = Vector3.ZERO
	player.position = cab(1.6, -3.5, 0.3)
	var bad := 0
	for w in [[1.6, 1.0], [-0.35, 1.5], [-0.3, 3.3], [-1.95, 3.5], [-1.95, 6.9], [-1.9, 7.5], [1.9, 7.6], [1.6, 8.3], [1.6, 14.0], [1.6, 8.3], [1.95, 7.6], [1.95, 4.2], [1.6, 1.0], [1.6, -3.5]]:
		var n := 0
		while n < 300:
			var d := cab(w[0], w[1]) - player.position
			d.y = 0
			if d.length() < 0.15: break
			auto_dir = d.normalized() * 3.0
			await get_tree().physics_frame
			n += 1
		if n >= 300:
			bad += 1
			print("CABINA stuck going to ", w, " at ", player.position)
			player.position = cab(w[0], w[1], 0.1)
	ok = ok and bad == 0
	print("CABINA front door to back yard and back: stuck %d" % bad)
	# push against 60 random filler houses
	var through := 0
	for i in 60:
		var l = Z.lots[(i * 37) % Z.lots.size()]
		var back := Basis(Vector3.UP, l[2]) * Vector3(0, 0, -1)
		player.position = g(l, 0.1) - back * 1.2
		auto_dir = back * 6.0
		for k in 60: await get_tree().physics_frame
		if (player.position - g(l)).dot(back) > 0.3: through += 1
	print("HOUSES walked through: %d of 60" % through)
	print("WALKTEST ", "PASS" if ok and through == 0 else "FAIL")
	get_tree().quit()

func look(p: Vector2, dir: Vector2, up := 0.0) -> void:
	player.position = Vector3(p.x, 0.0, -p.y)
	settle()
	player.rotation.y = atan2(-dir.x, dir.y)
	cam.rotation.x = up

func views() -> Array:
	var r := []
	var m1: Array = Z.route[0]
	var m2: Array = Z.route[1]
	r.append(["estacio", v2(Z.stops.estacio) + Vector2(3, 1.4), Vector2(-0.80, -0.60)])
	r.append(["estacio_w", v2(Z.stops.estacio) + Vector2(-34, 15.5), Vector2(-0.906, 0.423)])
	r.append(["estacio_e", v2(Z.stops.estacio) + Vector2(40, -20.0), Vector2(0.906, -0.423)])
	for q in [[m1, 0.35], [m1, 0.7], [m2, 0.45]]:
		var i := int(q[0].size() * q[1])
		var a := v2(q[0][i])
		r.append(["route%d" % r.size(), a, (v2(q[0][i + 8]) - a).normalized()])
	r.append(["comisaria", v2(Z.stops.comisaria) + Vector2(6, -3), Vector2(-0.8, 0.6)])
	r.append(["mercado", v2(Z.stops.mercado) + Vector2(-6, -1), Vector2(0.8, 0.6)])
	for k in ["hostal_dorado", "open_plaza", "plaza_west", "plaza_east", "libreria_block_887", "media_luna"]:
		if Z.stops.has(k): r.append([k, v2(Z.stops[k]), (v2(Z.centres[k]) - v2(Z.stops[k])).normalized()])
	r.append(["libreria", Vector2(1206 - 12, -93 - 22), Vector2(0.72, 0.69)])
	r.append(["ripley", Vector2(612, 612), Vector2(0.05, 1)])
	r.append(["wong", Vector2(806, 700), Vector2(-0.81, 0.59)])
	r.append(["zara", Vector2(775, 645), Vector2(-0.85, 0.5)])
	r.append(["tottus", Vector2(85, 430), Vector2(-0.92, 0.39)])
	r.append(["cineplanet", Vector2(462, 885), Vector2(0.75, -0.6)])
	r.append(["medialuna", Vector2(945, -962), Vector2(-0.6, -0.8)])
	r.append(["huaca", Vector2(-355.6, 216.0), Vector2(0.21, -0.98)])
	r.append(["huaca_far", Vector2(-200, 330), Vector2(-0.45, -0.9)])
	r.append(["shopping", Vector2(674, 933), Vector2(1.0, -0.07)])
	r.append(["maestro", Vector2(876, 836), Vector2(0.21, -0.98)])
	r.append(["marina", Vector2(300, 615), Vector2(1, 0.02)])
	r.append(["marina_w", Vector2(-300, 640), Vector2(-1, 0.12)])
	r.append(["costanera", Vector2(-500, -396), Vector2(0.9, -0.42)])
	for q in [["cabina_street", cab(4.5, -6.5), cab(0, 2)], ["cabina_in", cab(1.7, 0.6), cab(-1.2, 7)], ["cabina_back", cab(-1.9, 7.6), cab(1.0, 0)]]:
		r.append([q[0], Vector2(q[1].x, -q[1].z), Vector2(q[2].x - q[1].x, -(q[2].z - q[1].z)).normalized()])
	for k in ["PROP_KIOSK", "PROP_BUS_STOP"]:        # street props, seen from about 6 m
		for p in Z.props:
			if p[0] == k and v2([p[1], p[2]]).distance_to(v2(Z.stops.mercado)) < 260.0:
				var c := v2([p[1], p[2]])
				var along := Vector2(cos(p[3]), sin(p[3]))
				r.append([k.to_lower(), c - along * 6.0 + along.orthogonal() * 1.2, along])
				break
	for n in Z.signs:
		var al := Vector2(cos(n[2]), sin(n[2]))
		if n[3] == "Calle Manuel Estacio":
			r.append(["sign", v2(n) + al * 0.45 - al.orthogonal() * 3.0, al.orthogonal()])
			break
	return r

func shots(dir: String) -> void:
	auto = true
	set_physics_process(false)
	hud.visible = false
	for a in OS.get_cmdline_user_args():           # --cams=FILE: [name, x, y, eye height, target x, y, height] list
		if not a.begins_with("--cams="): continue
		for c in JSON.parse_string(FileAccess.get_file_as_string(a.trim_prefix("--cams="))):
			var from := Vector2(c[1], c[2])
			var to := Vector2(c[4], c[5])
			look(from, (to - from).normalized(), atan2(c[6] - c[3], from.distance_to(to)))
			player.position.y = c[3] - 1.64
			for i in 14: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/cam_%s.png" % [dir, c[0]])
		only = "none"
	for v in views():
		if only != "" and not v[0] in only.split(","): continue
		look(v[1], v[2], 0.04)
		for i in 12: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		if only == "" or v[0] in only.split(","): get_viewport().get_texture().get_image().save_png("%s/walk_%s.png" % [dir, v[0]])
	print("SHOTS done")
	get_tree().quit()

func fps() -> void:
	auto = true
	set_physics_process(false)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	print("GPU ", RenderingServer.get_video_adapter_name(), " size ", get_viewport().get_visible_rect().size)
	for v in views():
		if only != "" and not v[0] in only.split(","): continue
		look(v[1], v[2])
		for i in 30: await get_tree().process_frame
		var ts := []
		var calls := 0.0
		var tris := 0.0
		for i in 240:
			player.rotation.y += TAU / 240.0
			var t := Time.get_ticks_usec()
			await get_tree().process_frame
			ts.append(Time.get_ticks_usec() - t)
			calls = maxf(calls, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
			tris = maxf(tris, Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
		ts.sort()
		print("FPS %s: median %d, slowest 1%% %d, max draw calls %d, max triangles %dk" % [v[0], 1e6 / ts[120], 1e6 / ts[237], calls, tris / 1000])
	get_tree().quit()
