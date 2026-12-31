shader_type canvas_item;
// The air between the painted place and the people: the contrast is made behind the figure.
render_mode unshaded;

uniform vec3 colour; uniform float strength; uniform float night; uniform float floor_y;
varying vec2 at;

void vertex() { at = VERTEX; }

void fragment() {
	float day = smoothstep(150.0, 380.0, at.y);
	float up = floor_y - at.y + 13.0 * sin(0.008 * at.x) + 7.0 * sin(0.022 * at.x + 2.0);
	float band = (1.0 - smoothstep(85.0, 190.0, up)) * mix(0.72, 1.0, smoothstep(-10.0, 35.0, up));
	COLOR = vec4(colour, strength * mix(day, band, night));
}
