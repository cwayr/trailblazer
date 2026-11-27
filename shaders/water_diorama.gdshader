shader_type spatial;
render_mode blend_mix, diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform sampler2D depth_texture : hint_depth_texture, filter_linear_mipmap;

uniform vec3 shallow_color : source_color = vec3(0.58, 0.67, 0.70);
uniform vec3 deep_color : source_color = vec3(0.247, 0.302, 0.388);     // #3F4D63 Rain & Dusk Shadow Tint
uniform vec3 foam_color : source_color = vec3(0.851, 0.824, 0.753);    // #D9D2C0 Pale Limestone foam
uniform float depth_fade_distance = 1.1;
uniform float foam_threshold = 0.16;
uniform float roughness_val : hint_range(0.1, 0.5) = 0.20;
uniform float specular_val : hint_range(0.05, 0.3) = 0.12;
uniform float wave_speed = 1.2;

varying vec3 world_pos;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 19.19);
	return fract(p.x * p.y);
}

float noise2d(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float ripple = sin(world_pos.x * 2.2 + TIME * wave_speed) * 0.012
		+ cos(world_pos.z * 2.7 - TIME * wave_speed * 0.8) * 0.012;
	VERTEX.y += ripple;
}

void fragment() {
	float depth_raw = texture(depth_texture, SCREEN_UV).x;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, depth_raw);
	vec4 view_pos = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_pos.xyz /= view_pos.w;
	float linear_depth = -view_pos.z;
	float surface_depth = -VERTEX.z;
	float water_depth = max(0.0, linear_depth - surface_depth);

	float depth_t = clamp(water_depth / depth_fade_distance, 0.0, 1.0);
	vec3 col = mix(shallow_color, deep_color, smoothstep(0.0, 1.0, depth_t));

	// Crisp stylized bank & stepping-stone foam line
	float foam_n = noise2d(world_pos.xz * 2.8 + vec2(0.0, TIME * 0.35));
	float foam_edge = 1.0 - smoothstep(0.02, foam_threshold + foam_n * 0.08, water_depth);
	// Subtle flow streaks along creek (Z axis)
	float flow = smoothstep(0.68, 0.85, noise2d(vec2(world_pos.x * 2.4, world_pos.z * 0.9 - TIME * 0.65)));
	float foam = clamp(foam_edge * 0.85 + flow * 0.12, 0.0, 1.0);

	ALBEDO = mix(col, foam_color, foam);
	ALPHA = mix(0.74, 0.96, clamp(depth_t + foam * 0.4, 0.0, 1.0));
	ROUGHNESS = roughness_val;
	SPECULAR = specular_val;
	METALLIC = 0.0;
}
