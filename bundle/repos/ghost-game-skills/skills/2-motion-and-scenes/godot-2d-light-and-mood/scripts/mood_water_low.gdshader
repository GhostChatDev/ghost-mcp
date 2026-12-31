shader_type canvas_item;
render_mode unshaded;
// Water for weak phones: no copy of the screen. The colour of the sky lies on it, with a few moving glints.
uniform sampler2D noise : repeat_enable, filter_linear;
uniform vec4 deep : source_color = vec4(0.05, 0.1, 0.16, 1.0);
uniform vec4 glint : source_color = vec4(1.0, 0.85, 0.65, 1.0);
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float n = texture(noise, vec2(world.x / 420.0 + TIME * 0.02, world.y / 46.0 - TIME * 0.05)).r;
	COLOR = vec4(mix(mix(glint.rgb, deep.rgb, 0.62), deep.rgb, UV.y) + glint.rgb * smoothstep(0.02, 0.0, abs(n - 0.66)) * 0.2, 1.0);
}
