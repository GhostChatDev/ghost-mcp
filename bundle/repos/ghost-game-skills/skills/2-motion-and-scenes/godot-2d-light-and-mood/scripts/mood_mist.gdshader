shader_type canvas_item;
// Mist: one noise picture read twice at different speed. It is lit by the lamps, so it glows around them.
uniform sampler2D noise : repeat_enable, filter_linear;
uniform float amount = 0.5;
uniform float speed = 14.0;                    // px a second
uniform vec2 grain = vec2(900.0, 260.0);       // px one tile of the noise covers: wide and flat
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float a = texture(noise, (world + vec2(TIME * speed, 0.0)) / grain).r;
	float b = texture(noise, (world * vec2(1.0, 1.3) - vec2(TIME * speed * 0.6, TIME * 2.0)) / grain * 1.9).r;
	float band = smoothstep(0.0, 0.62, UV.y) * smoothstep(1.0, 0.72, UV.y);      // no hard edge above or below
	COLOR = vec4(COLOR.rgb, smoothstep(0.62, 1.35, a + b * 0.75) * band * amount);
}
