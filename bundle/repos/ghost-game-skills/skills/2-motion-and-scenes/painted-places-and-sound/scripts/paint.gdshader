shader_type canvas_item;
// Colour of one painted picture at one hour: shade and key from the table, distance haze, lamps, and for figures a rim.
render_mode unshaded;

uniform sampler2D light_map : filter_nearest;
uniform vec3 key;          // key colour x key power
uniform vec3 shade;        // shade colour x shade power
uniform vec3 haze;
uniform float mist = 0.0;      // this layer's own haze
uniform float distant = 0.0;   // 1 - depth, 0 for near things
uniform float dim = 1.0;       // near foreground is shown at 0.62
uniform float prop_night = 0.0;
uniform vec4 lamps[4];     // x, y, reach (screen px), power
uniform bool figure = false;
uniform vec3 rim;
uniform float rim_px = 1.6;
uniform float back = 1.0;      // +1: back light on the right
uniform float ghost = 1.0;     // the check uses this to prove it can fail

varying vec2 at;

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; }

void fragment() {
	vec4 p = texture(TEXTURE, UV);
	if (p.a < 0.01) discard;
	vec4 lm = texture(light_map, UV);
	float l = lm.r;
	vec3 k = key;
	float warm = 0.0;
	for (int i = 0; i < 4; i++) {
		if (lamps[i].w <= 0.0) continue;
		vec2 d = at - lamps[i].xy;
		warm = max(warm, (1.0 - min(length(d) / lamps[i].z, 1.0)) * min(lamps[i].w, 1.0));
	}
	if (figure) k = mix(key, vec3(1.0, 0.74, 0.50) * max(1.0, dot(key, vec3(0.333))), 0.66 * warm);
	vec3 c = mix(p.rgb * shade, p.rgb * k, smoothstep(0.12, 0.88, l));
	c += k * 0.16 * smoothstep(0.80, 1.0, l) * p.rgb;
	c *= 1.0 - 0.32 * prop_night * (1.0 - l);
	vec3 sum = vec3(0.0);
	for (int i = 0; i < 4; i++) {
		if (lamps[i].w <= 0.0) continue;
		vec2 d = at - lamps[i].xy;
		float near = 1.0 - min(1.0, dot(d, d) / (lamps[i].z * lamps[i].z));
		sum += p.rgb * vec3(1.0, 0.69, 0.43) * lamps[i].w * near * near * (0.30 + 0.62 * l);
	}
	c += sum / (1.0 + 0.62 * max(sum.r, max(sum.g, sum.b)));   // many lamps never turn white
	float gray = dot(c, vec3(0.299, 0.587, 0.114));
	c = mix(c, vec3(gray), 0.42 * distant);
	c = mix(c, haze * 0.8 * vec3(0.93, 1.0, 1.10), 0.34 * distant * (0.75 + 0.35 * smoothstep(0.3, 1.0, UV.y)));
	c = mix(c, haze, clamp(mist + mist * 0.7 * smoothstep(0.45, 1.0, UV.y), 0.0, 0.92));
	if (figure && lm.g < 0.5) {
		vec2 step_uv = vec2(back * (rim_px + 1.6), -0.6) * TEXTURE_PIXEL_SIZE;
		if (texture(TEXTURE, UV + step_uv).a < 0.5 || texture(light_map, UV + step_uv).g > 0.5) c = mix(c, rim, 0.6);
		vec2 other = vec2(-back * (rim_px + 1.6), -0.6) * TEXTURE_PIXEL_SIZE;
		if (texture(TEXTURE, UV + other).a < 0.5) c = mix(c, k, 0.32);
	}
	COLOR = vec4(c * dim, p.a * ghost);
}
