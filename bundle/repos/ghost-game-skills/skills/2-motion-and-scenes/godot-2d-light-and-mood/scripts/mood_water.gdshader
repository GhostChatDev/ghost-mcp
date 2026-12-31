shader_type canvas_item;
render_mode unshaded;
// Still water: what is above its upper edge stands in it upside down, darker and wavering. Costs one copy of the screen.
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform sampler2D noise : repeat_enable, filter_linear;
uniform vec4 deep : source_color = vec4(0.05, 0.1, 0.16, 1.0);
uniform vec4 glint : source_color = vec4(1.0, 0.85, 0.65, 1.0);
uniform float squeeze = 2.6;                   // 1 = a mirror seen from the side, 2.6 = more room in the same water, the lamp too
uniform float waver = 6.0;                     // px at the near edge
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float down = UV.y / max(abs(dFdy(UV.y)), 0.00001);                         // px of the screen below the upper edge
	vec2 flat_noise = vec2(world.x / 420.0, world.y / 46.0);                    // waves are wide and flat, wider towards us
	float n = texture(noise, flat_noise + vec2(TIME * 0.02, -TIME * 0.05)).r - 0.5 + (texture(noise, flat_noise * 2.3 - vec2(TIME * 0.03, TIME * 0.04)).r - 0.5) * 0.6;
	float push = n * waver * (0.25 + 1.6 * UV.y);
	vec2 at = vec2(SCREEN_UV.x + push * SCREEN_PIXEL_SIZE.x, SCREEN_UV.y - (down * (1.0 + squeeze) + push) * SCREEN_PIXEL_SIZE.y);
	vec2 most = vec2(0.999, SCREEN_UV.y - (down + 1.5) * SCREEN_PIXEL_SIZE.y);   // never read below the edge: there lies what the water hides
	vec3 seen = texture(screen, clamp(at, vec2(0.001), most)).rgb;
	for (int i = 1; i < 4; i++) {                                               // bright things are drawn long, as on real water
		vec3 above = texture(screen, clamp(at - vec2(push * 0.6, float(i) * 13.0) * SCREEN_PIXEL_SIZE, vec2(0.001), most)).rgb;
		vec3 below = texture(screen, clamp(at + vec2(push * 0.6, float(i) * 13.0) * SCREEN_PIXEL_SIZE, vec2(0.001), most)).rgb;
		seen += (max(above - 0.82, 0.0) + max(below - 0.82, 0.0)) * (1.7 - 0.4 * float(i));
	}
	vec3 c = mix(seen * vec3(0.72, 0.8, 0.86), deep.rgb, 0.12 + 0.36 * UV.y);
	float line = smoothstep(0.02, 0.0, abs(n - 0.16)) * smoothstep(0.0, 0.2, UV.y);
	c += glint.rgb * line * (0.03 + 0.4 * dot(seen, vec3(0.33)));               // broken light lies where the mirror is bright
	c += glint.rgb * smoothstep(2.5, 0.0, down) * 0.16;                         // the thin bright edge at the wall
	COLOR = vec4(c, 1.0);
}
