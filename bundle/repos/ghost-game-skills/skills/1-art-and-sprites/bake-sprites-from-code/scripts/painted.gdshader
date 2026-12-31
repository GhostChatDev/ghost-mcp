shader_type spatial;
render_mode unshaded;
// The painted look without scene lights: one warm light and a cool violet shade, the edge between them broken by brush
// strokes that run along the part (the mesh's own up axis), and a cool rim behind.
uniform vec3 paint : source_color = vec3(0.7, 0.3, 0.2);
varying vec3 local_pos;
varying vec3 view_n;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	local_pos = VERTEX;
	view_n = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 n = normalize(view_n);
	vec3 light = normalize(vec3(0.50, 0.68, 0.54));
	float round_the_part = atan(local_pos.z, local_pos.x) * 0.16;
	float b = noise(vec2(round_the_part / 0.022, local_pos.y / 0.11));
	float fine = noise(vec2(round_the_part / 0.012 + 40.0, local_pos.y / 0.045));
	float lam = dot(n, light);
	float lit = smoothstep(-0.10, 0.10, lam - 0.28 + (b - 0.5) * 0.8);
	vec3 base = paint * (1.0 + 0.30 * (b - 0.5) + 0.18 * (fine - 0.5));
	vec3 dark = base * vec3(0.50, 0.48, 0.80) * 0.8 + vec3(0.012, 0.008, 0.035);
	vec3 col = mix(dark, base * vec3(1.14, 1.02, 0.86), lit);
	col = mix(col, vec3(1.0, 0.95, 0.85), smoothstep(0.90, 0.99, lam + (b - 0.5) * 0.3) * 0.45);
	float rim = smoothstep(0.55, 0.85, (1.0 - n.z) + (b - 0.5) * 0.4) * step(0.1, -n.x);
	col = mix(col, vec3(0.55, 0.80, 1.0), rim * 0.55);
	ALBEDO = col;
}
