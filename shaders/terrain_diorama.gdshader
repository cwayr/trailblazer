shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform sampler2D splatmap_tex : filter_linear, repeat_disable;
uniform float island_size = 40.0;

uniform vec3 grass_color : source_color = vec3(0.431, 0.510, 0.369);   // #6E825E Mossy Sage
uniform vec3 pine_shadow : source_color = vec3(0.275, 0.349, 0.271);   // #465945 Deep Pine
uniform vec3 slate_color : source_color = vec3(0.353, 0.396, 0.451);   // #5A6573 Cool Slate Stone
uniform vec3 dirt_color : source_color = vec3(0.549, 0.451, 0.357);    // #8C735B Weathered Ash-Wood / Earth
uniform vec3 pebble_color : source_color = vec3(0.851, 0.824, 0.753);  // #D9D2C0 Pale Limestone
uniform vec3 creekbed_color : source_color = vec3(0.361, 0.290, 0.231);// #5C4A3B Dark Timber / Wet Bed

uniform float roughness_val : hint_range(0.85, 0.98) = 0.93;
uniform float specular_val : hint_range(0.05, 0.12) = 0.07;
uniform float grain_strength : hint_range(0.0, 0.15) = 0.06;
uniform float wetness : hint_range(0.0, 1.0) = 0.0;

varying vec3 world_pos;
varying vec3 world_nrm;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise2d(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec2 splat_uv = (world_pos.xz / island_size) + vec2(0.5);
	vec4 splat = texture(splatmap_tex, clamp(splat_uv, vec2(0.0), vec2(1.0)));

	float slope = 1.0 - clamp(world_nrm.y, 0.0, 1.0);
	float rock_mask = smoothstep(0.16, 0.34, slope);
	float creek_mask = 1.0 - smoothstep(-0.18, 0.16, world_pos.y);

	float patch_n = noise2d(world_pos.xz * 0.22);
	vec3 meadow = mix(grass_color, pine_shadow, patch_n * 0.28);

	// Creek bank pebbles & wet bed
	vec3 base = mix(meadow, pebble_color * 0.85, smoothstep(0.28, 0.02, world_pos.y) * 0.45);
	base = mix(base, creekbed_color, creek_mask);

	// Steep cliff faces turn cool slate
	base = mix(base, slate_color, rock_mask);

	// Carved footpath trail (R channel of splatmap)
	float trail_n = noise2d(world_pos.xz * 2.2);
	vec3 trail_col = mix(dirt_color, pebble_color, trail_n * 0.38);
	float trail_mask = clamp(splat.r, 0.0, 1.0) * (1.0 - rock_mask * 0.85);
	base = mix(base, trail_col, trail_mask);

	// Subtle world-space grain
	float grain = noise2d(world_pos.xz * 4.5);
	base *= 1.0 + (grain - 0.5) * 2.0 * grain_strength;

	// Rain darkening while staying matte (never glossy plastic)
	base *= mix(1.0, 0.82, wetness);

	ALBEDO = base * COLOR.rgb;
	ROUGHNESS = mix(roughness_val, 0.85, wetness);
	SPECULAR = specular_val;
	METALLIC = 0.0;
}
