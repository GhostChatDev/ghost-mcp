shader_type canvas_item;
render_mode unshaded;

uniform vec3 sky; uniform vec3 middle; uniform vec3 low; uniform vec3 glow;
uniform vec3 cloud; uniform vec3 cloud_shade; uniform vec3 overcast;
uniform float stars; uniform float closed; uniform float moon;
uniform vec2 disc;                 // one disc only: the sun or the moon, in px
uniform vec2 size = vec2(960.0, 540.0);
uniform sampler2D clouds : repeat_enable, filter_linear;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

void fragment() {
	vec2 at = UV * size;
	vec4 n = texture(clouds, UV * vec2(1.0, 1.6));
	float t = UV.y / 0.72 + (n.g - 0.5) * 0.16;
	vec3 c = mix(mix(sky, middle, smoothstep(0.10, 0.72, t)), low, smoothstep(0.55, 1.0, t));
	float d = length((at - disc) * vec2(1.0, 1.25)) / size.y;
	float g = min(0.80 * exp(-d * d / 0.010) + 0.42 * exp(-d * d / 0.176) + 0.16 * exp(-d * d / 0.81), 0.88) * (1.0 - 0.45 * moon);
	c = 1.0 - (1.0 - c) * (1.0 - glow * g * (1.0 - closed));
	vec2 cell = floor(at / 13.0);
	if (hash(cell) < 0.2 && UV.y < 0.45) {
		vec2 s = (cell + 0.2 + 0.6 * vec2(hash(cell + 3.0), hash(cell + 7.0))) * 13.0;
		c += stars * smoothstep(0.95, 0.35, length(at - s)) * (1.0 - UV.y * 1.6);
	}
	float r = mix(18.0, 22.0, moon) + (n.g - 0.5) * 2.0;
	float body = smoothstep(r + 0.8, r - 0.8, length(at - disc)) * (1.0 - closed);
	c = mix(c, mix(glow, vec3(1.0), 0.55), body);
	float cover = smoothstep(0.56, 0.72, n.r) * smoothstep(0.75, 0.3, UV.y);
	vec3 cc = mix(mix(cloud_shade, cloud, smoothstep(0.14, 0.80, n.g)), low, smoothstep(0.35, 0.72, UV.y) * 0.5);
	float behind = dot(c, vec3(0.299, 0.587, 0.114));
	cc += max(0.0, behind + 0.07 - dot(cc, vec3(0.299, 0.587, 0.114)));   // no dark seams hanging in the air
	c = mix(c, cc, cover * 0.96 * (1.0 - body * 0.6));
	c = mix(c, overcast, closed * 0.8);
	COLOR = vec4(c, 1.0);
}
