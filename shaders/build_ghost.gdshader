shader_type spatial;
render_mode blend_mix, diffuse_burley, specular_schlick_ggx, depth_draw_opaque;

uniform bool is_valid = true;
uniform vec3 valid_color : source_color = vec3(0.937, 0.902, 0.835);   // #EFE6D5 Warm Parchment
uniform vec3 invalid_color : source_color = vec3(0.784, 0.427, 0.345); // #C86D58 Soft Clay Red
uniform float ghost_alpha : hint_range(0.1, 0.9) = 0.55;

void fragment() {
	ALBEDO = is_valid ? valid_color : invalid_color;
	ALPHA = ghost_alpha;
	ROUGHNESS = 0.95;
	SPECULAR = 0.05;
	METALLIC = 0.0;
}
