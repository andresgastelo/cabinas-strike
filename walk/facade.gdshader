shader_type spatial;
render_mode cull_disabled;
// Cheap buildings: far houses (instanced boxes) and big buildings known only by outline and height.
// Windows, shutters, floor lines and dirt are painted by position, so no two look the same and no texture is needed.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float all_sides = 0.0;     // 1: windows on every side, 0: only front and back, brick on the sides
varying vec3 wp;
varying vec3 wn;
varying float front;
varying float wall_h;

float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	front = max(all_sides, step(0.5, abs(NORMAL.z)));
}

void fragment() {
	vec3 c = pow(COLOR.rgb, vec3(2.2));
	float r = 0.92;
	float spec = 0.3;
	float up = step(0.6, abs(wn.y));
	vec2 along = normalize(vec2(-wn.z, wn.x) + vec2(1e-4));
	float u = dot(wp.xz, along);
	float y = wp.y;
	float big = texture(noise_tex, vec2(u, y) / 13.0 + wp.xz * 0.004).r;
	float mid = texture(noise_tex, vec2(u, y) / 3.1).r;
	float near_ = 1.0 - smoothstep(60.0, 160.0, -VERTEX.z);
	if (up > 0.5) {
		c = vec3(0.24, 0.22, 0.20) * (0.6 + 0.8 * texture(noise_tex, wp.xz / 9.0).r);
	} else {
		// raw brick with a concrete frame on the party walls
		float row = floor(y / 0.09);
		vec2 bk = abs(fract(vec2(u / 0.24 + 0.5 * mod(row, 2.0), y / 0.09)) - 0.5);
		float joint = max(smoothstep(0.44, 0.49, bk.x), smoothstep(0.38, 0.48, bk.y)) * near_;
		vec3 brick = mix(vec3(0.27, 0.105, 0.06) * (0.75 + 0.5 * mid), vec3(0.25, 0.23, 0.20), joint * 0.7);
		float fr = max(step(fract(y / 2.75), 0.09), step(fract(u / 3.9), 0.06));
		brick = mix(brick, vec3(0.27, 0.255, 0.235), fr);
		c = mix(brick, c, front);
		// openings
		vec2 cell = floor(vec2(u / 2.6, y / 2.75));
		vec2 q = fract(vec2(u / 2.6, y / 2.75));
		float id = hash(cell + floor(along * 7.0));
		float has = step(0.16, id) * front;
		vec2 lo = cell.y < 0.5 ? vec2(0.10, 0.0) : vec2(0.17, 0.34);
		vec2 hi = cell.y < 0.5 ? vec2(0.90, 0.80) : vec2(0.60 + 0.24 * id, 0.80);
		float in_ = step(lo.x, q.x) * step(q.x, hi.x) * step(lo.y, q.y) * step(q.y, hi.y) * has;
		vec2 e = min(q - lo, hi - q) * vec2(2.6, 2.75);
		float edge = 1.0 - smoothstep(0.04, 0.07, min(e.x, e.y));
		vec3 glass = mix(vec3(0.018, 0.022, 0.028), vec3(0.16, 0.14, 0.11), step(0.6, fract(id * 7.3)) * 0.6);
		float bars = step(0.82, fract(u / 0.14)) * near_;
		vec3 win = mix(glass, vec3(0.03), bars * 0.8);
		vec3 door = mix(vec3(0.14, 0.055, 0.03), vec3(0.10, 0.11, 0.12), step(0.5, fract(id * 3.7)));
		door *= 0.75 + 0.35 * step(0.25, fract(u / 0.21)) * near_ + 0.25 * mid;
		vec3 op = cell.y < 0.5 ? door : win;
		op = mix(op, vec3(0.30, 0.29, 0.27), edge * 0.8);
		// slab line and the shadow under each opening's lintel
		float slab = step(fract(y / 2.75), 0.055) * front;
		c = mix(c, vec3(0.30, 0.285, 0.26), slab * 0.8);
		c *= mix(1.0, 0.70 + 0.52 * big + 0.16 * (mid - 0.5), 1.0);
		float st = smoothstep(0.56, 0.74, texture(noise_tex, vec2(u * 0.21, y * 0.03 + 0.3)).r);
		c = mix(c, c * vec3(0.56, 0.52, 0.47), st * 0.32);
		float h = clamp(1.0 - y / (0.30 + 1.25 * mid), 0.0, 1.0);
		c = mix(c, vec3(0.155, 0.130, 0.105), h * 0.7);
		c = mix(c, op * (0.75 + 0.35 * smoothstep(0.0, 0.25, hi.y - q.y)), in_);
		float pane = in_ * (1.0 - edge) * step(0.5, cell.y) * (1.0 - bars);
		r = mix(r, 0.22, pane);
		spec = mix(spec, 0.5, pane);
	}
	ALBEDO = c;
	ROUGHNESS = r;
	SPECULAR = spec;
}
