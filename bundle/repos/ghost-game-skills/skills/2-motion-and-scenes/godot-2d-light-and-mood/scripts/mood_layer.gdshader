shader_type canvas_item;
render_mode unshaded;
// A far layer: the picture gives form (red), light in windows (green) and edge (alpha); the hour gives the colour.
// The deeper down, the more it drowns in haze: that is what makes it far away.
uniform vec4 tint : source_color = vec4(0.3, 0.35, 0.5, 1.0);
uniform vec4 haze : source_color = vec4(0.8, 0.6, 0.5, 1.0);
uniform float haze_low = 0.7;                  // how much haze at the foot
uniform float haze_high = 0.1;                 // and at the top
uniform float windows = 0.0;

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec3 c = mix(tint.rgb * (0.75 + 0.5 * t.r), haze.rgb, mix(haze_high, haze_low, smoothstep(0.1, 1.0, UV.y)));
	COLOR = vec4(mix(c, vec3(1.0, 0.76, 0.42), t.g * windows), t.a);
}
