shader_type spatial;
// 3.19: textured Hunyuan3D Lia. The vertex alpha marks her top (0 = top), so the wardrobe
// can recolour only the garment while keeping the fabric shading from the texture.
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_normal = false;
uniform vec4 top_color : source_color = vec4(0.94, 0.42, 0.57, 1.0);
uniform float top_mix : hint_range(0.0, 1.0) = 0.0;
uniform float roughness_value : hint_range(0.0, 1.0) = 0.85;
// Average colour of the original pink top, given as a colour so it is decoded exactly like the texture.
uniform vec4 ref_color : source_color = vec4(0.85, 0.42, 0.48, 1.0);

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

void fragment() {
	vec3 base = texture(albedo_tex, UV).rgb;
	float m = clamp((1.0 - COLOR.a) * top_mix, 0.0, 1.0);
	float shade = clamp(dot(base, LUMA) / max(dot(ref_color.rgb, LUMA), 0.02), 0.2, 1.8);
	ALBEDO = mix(base, top_color.rgb * shade, m);
	ROUGHNESS = roughness_value;
	METALLIC = 0.0;
	SPECULAR = 0.5;
	if (use_normal) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
	}
}
