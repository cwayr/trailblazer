shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D palette_tex : source_color, filter_nearest, repeat_disable;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.90;
uniform float specular_val : hint_range(0.0, 0.2) = 0.08;
uniform float metallic_val : hint_range(0.0, 1.0) = 0.0;
uniform float grain_strength : hint_range(0.0, 0.2) = 0.06;
uniform float grain_scale = 5.5;
uniform float ao_strength : hint_range(0.0, 1.0) = 1.0;
uniform vec3 emission_color : source_color = vec3(1.0, 0.702, 0.361);
uniform float emission_energy : hint_range(0.0, 8.0) = 0.0;

// Subtle wind sway for foliage & grass
uniform float wind_strength : hint_range(0.0, 0.5) = 0.0;
uniform float wind_speed : hint_range(0.0, 6.0) = 1.6;
uniform vec2 wind_direction = vec2(1.0, 0.35);

varying vec3 world_pos;
varying vec3 world_nrm;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float value_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float n000 = hash31(i + vec3(0.0, 0.0, 0.0));
	float n100 = hash31(i + vec3(1.0, 0.0, 0.0));
	float n010 = hash31(i + vec3(0.0, 1.0, 0.0));
	float n110 = hash31(i + vec3(1.0, 1.0, 0.0));
	float n001 = hash31(i + vec3(0.0, 0.0, 1.0));
	float n101 = hash31(i + vec3(1.0, 0.0, 1.0));
	float n011 = hash31(i + vec3(0.0, 1.0, 1.0));
	float n111 = hash31(i + vec3(1.0, 1.0, 1.0));
	float nx00 = mix(n000, n100, f.x);
	float nx10 = mix(n010, n110, f.x);
	float nx01 = mix(n001, n101, f.x);
	float nx11 = mix(n011, n111, f.x);
	float nxy0 = mix(nx00, nx10, f.y);
	float nxy1 = mix(nx01, nx11, f.y);
	return mix(nxy0, nxy1, f.z);
}

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (wind_strength > 0.0001) {
		float h_factor = clamp(VERTEX.y, 0.0, 2.5);
		float phase = TIME * wind_speed + wp.x * 0.7 + wp.z * 0.5;
		float sway = sin(phase) * 0.65 + sin(phase * 2.13 + 1.4) * 0.35;
		vec2 dir = normalize(wind_direction + vec2(0.0001));
		VERTEX.x += dir.x * sway * wind_strength * h_factor;
		VERTEX.z += dir.y * sway * wind_strength * h_factor;
	}
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 base_col = texture(palette_tex, UV).rgb;
	vec3 ao = mix(vec3(1.0), COLOR.rgb, ao_strength);

	// Triplanar world-space micro-grain
	vec3 blend = abs(world_nrm);
	blend = pow(blend, vec3(4.0));
	blend /= max(dot(blend, vec3(1.0)), 0.0001);

	float gx = value_noise(vec3(world_pos.yz * grain_scale, 1.3));
	float gy = value_noise(vec3(world_pos.xz * grain_scale, 2.7));
	float gz = value_noise(vec3(world_pos.xy * grain_scale, 4.1));
	float grain = gx * blend.x + gy * blend.y + gz * blend.z;
	float grain_mod = 1.0 + (grain - 0.5) * 2.0 * grain_strength;

	ALBEDO = base_col * ao * grain_mod;
	ROUGHNESS = roughness_val;
	SPECULAR = specular_val;
	METALLIC = metallic_val;
	if (emission_energy > 0.001) {
		EMISSION = emission_color * emission_energy;
	}
}
