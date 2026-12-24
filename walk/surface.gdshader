shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// One surface shader for everything solid: base texture, vertex colour as tint, and world-space dirt so no two walls match.
uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float normal_on = 0.0;
uniform float rough = 0.9;
uniform float metal = 0.0;
uniform float dirt = 1.0;
uniform float ground = 0.0;     // 0 walls and objects, 1 asphalt, 2 sidewalk, 3 lawn
uniform float uv_mul = 1.0;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 c = texture(albedo_tex, UV * uv_mul).rgb * pow(COLOR.rgb, vec3(2.2));
	float up = abs(wn.y);
	float vert = 1.0 - smoothstep(0.3, 0.7, up);
	float r = rough;
	if (ground < 0.5) {
		vec2 along = normalize(vec2(-wn.z, wn.x) + vec2(1e-4));
		float u = dot(wp.xz, along);
		float big = texture(noise_tex, vec2(u, wp.y) / 13.0 + wp.xz * 0.004).r;
		float mid = texture(noise_tex, vec2(u, wp.y) / 3.1).r;
		float fine = texture(noise_tex, vec2(u, wp.y) / 0.8).r;
		c *= mix(1.0, 0.70 + 0.52 * big + 0.16 * (mid - 0.5), dirt);
		// rain and rust streaks running down
		float st = texture(noise_tex, vec2(u * 0.21, wp.y * 0.03 + 0.3)).r;
		st = smoothstep(0.56, 0.74, st) * (0.5 + 0.5 * mid);
		c = mix(c, c * vec3(0.56, 0.52, 0.47), st * vert * dirt * 0.34);
		// street dust and splash at the foot of walls
		float h = clamp(1.0 - wp.y / (0.30 + 1.25 * mid), 0.0, 1.0);
		c = mix(c, vec3(0.155, 0.130, 0.105) * (0.7 + 0.6 * fine), h * vert * dirt * 0.72);
		// dust settling on ledges and roofs
		c = mix(c, vec3(0.30, 0.27, 0.23) * (0.7 + 0.6 * mid), smoothstep(0.75, 0.95, up) * dirt * 0.45);
		r = mix(r, 0.96, dirt * (0.35 + 0.5 * h));
	} else {
		float big = texture(noise_tex, wp.xz / 31.0).r;
		float mid = texture(noise_tex, wp.xz / 7.3 + 0.37).r;
		float fine = texture(noise_tex, wp.xz / 1.3).r;
		c *= 0.62 + 0.42 * big + 0.34 * mid;
		if (ground < 1.5) {
			// repaired patches, cracks and oil
			float patch_ = smoothstep(0.615, 0.625, texture(noise_tex, wp.xz / 19.0 + 0.71).r);
			c = mix(c, c * 0.58, patch_ * 0.75);
			float cr = 1.0 - smoothstep(0.0, 0.010, abs(texture(noise_tex, wp.xz / 9.0 + 0.13).r - 0.5));
			c *= 1.0 - 0.55 * cr * smoothstep(0.35, 0.6, big);
			float oil = smoothstep(0.68, 0.80, texture(noise_tex, wp.xz / 4.1 + 0.53).r);
			c *= 1.0 - 0.45 * oil;
			r = mix(0.93, 0.62, oil * 0.7);
		} else if (ground > 2.5) {
			// lawn: worn, dusty and drier in places
			c = mix(c, vec3(0.20, 0.165, 0.10) * (0.7 + 0.6 * fine), smoothstep(0.50, 0.72, mid) * 0.55);
			c = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.72) * 0.80;
		} else {
			c = mix(c, c * vec3(0.60, 0.56, 0.50), smoothstep(0.55, 0.78, mid) * 0.7);
			c *= 0.86 + 0.28 * fine;
			// blackened gum and stains
			c *= 1.0 - 0.5 * smoothstep(0.74, 0.80, fine);
		}
	}
	ALBEDO = c;
	ROUGHNESS = clamp(r, 0.05, 1.0);
	METALLIC = metal * (1.0 - 0.5 * dirt);
	SPECULAR = 0.35;
	if (normal_on > 0.5) {
		NORMAL_MAP = texture(normal_tex, UV * uv_mul).rgb;
		NORMAL_MAP_DEPTH = 1.1;
	}
}
