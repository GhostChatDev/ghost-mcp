shader_type canvas_item;
render_mode unshaded;                          // unshaded: neither the lamps nor the room's tint change the sky
// Two colours, streaks of cloud, stars, and one sun or moon with a wide soft glow.
uniform sampler2D noise : repeat_enable, filter_linear;
uniform vec4 top : source_color = vec4(0.1, 0.12, 0.25, 1.0);
uniform vec4 low : source_color = vec4(0.8, 0.5, 0.4, 1.0);
uniform vec4 orb : source_color = vec4(1.0, 0.9, 0.7, 1.0);
uniform vec2 orb_at = vec2(0.7, 0.3);          // share of the picture
uniform float orb_size = 0.045;                // share of the picture's height
uniform float stars = 0.0;

void fragment() {
	vec2 p = (UV - orb_at) * vec2(UV.x == 0.0 ? 1.0 : 1.7778, 1.0);
	float far = length(p);
	vec3 c = mix(top.rgb, low.rgb, smoothstep(0.0, 0.78, UV.y));
	float cloud = texture(noise, vec2(UV.x * 0.7 + TIME * 0.004, UV.y * 3.2)).r * 0.65 + texture(noise, vec2(UV.x * 1.9 - TIME * 0.003, UV.y * 7.0)).r * 0.35;
	cloud = smoothstep(0.5, 0.78, cloud) * smoothstep(0.02, 0.3, UV.y);
	c = mix(c, mix(low.rgb, orb.rgb, exp(-far * 3.0)) * 1.06, cloud * 0.42);
	vec2 cell = floor(UV * vec2(150.0, 84.0));
	float pick = fract(sin(dot(cell, vec2(127.1, 311.7))) * 43758.5453);
	vec2 spot = fract(UV * vec2(150.0, 84.0)) - 0.5;
	float star = step(0.985, pick) * smoothstep(0.28, 0.0, length(spot)) * (0.6 + 0.4 * sin(TIME * (1.0 + pick * 2.0) + pick * 90.0));
	c += star * stars * (1.0 - cloud) * smoothstep(0.6, 0.1, UV.y);
	c += orb.rgb * exp(-far * 5.5) * 0.42;
	float soft = fwidth(far) * 1.5;
	c = mix(c, min(orb.rgb * 1.15, vec3(1.0)), smoothstep(orb_size + soft, orb_size - soft, far) * (1.0 - cloud * 0.35));
	COLOR = vec4(c, 1.0);
}
