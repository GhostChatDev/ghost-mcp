shader_type canvas_item;
render_mode unshaded;
uniform sampler2D screen : hint_screen_texture, filter_linear;
uniform vec3 deep; uniform float line_v; uniform float time;
varying vec2 at;
void vertex() { at = VERTEX; }
void fragment() {
	float down = UV.y;
	float wave = (0.35 + down) * 0.006;
	vec2 m = vec2(SCREEN_UV.x + sin(SCREEN_UV.y * 190.0 + time * 2.0) * wave, 2.0 * line_v - SCREEN_UV.y);
	vec3 c = mix(deep, texture(screen, m).rgb, mix(0.62, 0.45, down)) * (1.0 - 0.35 * down);
	c += step(0.93, sin(at.y * 0.9 + sin(at.x * 0.06 + time) * 2.0)) * step(0.4, sin(at.x * 0.045 + at.y)) * 0.07;
	c += smoothstep(0.05, 0.0, down) * 0.3;
	COLOR = vec4(c, 1.0);
}
