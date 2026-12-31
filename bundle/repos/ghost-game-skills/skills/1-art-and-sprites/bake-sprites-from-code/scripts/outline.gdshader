shader_type spatial;
render_mode unshaded, cull_front;
// The dark line: the same mesh, a little larger, only its far side.
uniform float width = 0.013;

void vertex() {
	VERTEX += NORMAL * width;
}

void fragment() {
	ALBEDO = vec3(0.006, 0.003, 0.010);
}
