shader_type spatial;
// 3.19: textured Hunyuan3D Lia. The vertex alpha marks her top (0 = top), so the wardrobe
// can recolour only the garment while keeping the fabric shading from the texture.
// 3.22: both faces are drawn. In wide poses (arms up, chin up) a few skin triangles of the armpit and
// neck fold over; with back faces culled they turned see-through and the dark hair behind showed.
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform bool use_normal = false;
uniform vec4 top_color : source_color = vec4(0.94, 0.42, 0.57, 1.0);
uniform float top_mix : hint_range(0.0, 1.0) = 0.0;
uniform float roughness_value : hint_range(0.0, 1.0) = 0.85;
// Average colour of the original pink top, given as a colour so it is decoded exactly like the texture.
uniform vec4 ref_color : source_color = vec4(0.85, 0.42, 0.48, 1.0);
// 3.22: eyelids drawn over the painted eyes. UV2.x = 1 - r^2 of the eye ellipse, UV2.y = height inside it.
// The lid colour is the skin measured around the eyes in the texture (STARLIGHT_LIA_LID in the rig log);
// it is a source_color uniform so every renderer decodes it exactly like the albedo texture.
uniform float blink : hint_range(0.0, 1.0) = 0.0;
uniform vec4 lid_color : source_color = vec4(0.888, 0.62, 0.508, 1.0);
uniform vec4 lash_color : source_color = vec4(0.16, 0.07, 0.05, 1.0);

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

void fragment() {
	vec3 base = texture(albedo_tex, UV).rgb;
	// Fabric texels of the pink top: blue above green and red well above blue (skin, hair and jeans fail).
	float rr = max(base.r, 0.02);
	float fabric = smoothstep(0.005, 0.025, (base.b - base.g) / rr) * smoothstep(0.2, 0.4, (base.r - base.b) / rr);
	float m = clamp((1.0 - COLOR.a) * top_mix * fabric, 0.0, 1.0);
	float shade = clamp(dot(base, LUMA) / max(dot(ref_color.rgb, LUMA), 0.02), 0.2, 1.8);
	vec3 col = mix(base, top_color.rgb * shade, m);
	if (blink > 0.001 && UV2.x > -0.5) {
		// UV2.x = 1 - r^2 inside the eye ellipse, UV2.y = height in it (0 bottom, 1 top).
		float ev = UV2.y;
		float v = ev * 2.0 - 1.0;
		float u2 = clamp(1.0 - UV2.x - v * v, 0.0, 1.0);  // squared sideways distance from the eye centre
		float inside = clamp(UV2.x * 3.0, 0.0, 1.0);
		// Wide soft coverage at the sides and bottom (white corners), tight at the top (brow).
		float eye = mix(smoothstep(0.0, 0.45, inside), smoothstep(0.25, 0.75, inside), smoothstep(0.55, 0.8, ev));
		// The upper lid comes down; once closed, the lash line rests on a soft downward arc.
		float edge = 1.0 - blink * 1.04;
		float rest = 0.30 + 0.12 * u2;
		float lash_at = max(edge, rest);
		float cover = smoothstep(edge - 0.03, edge + 0.03, ev) * eye;
		vec3 skin = lid_color.rgb;
		vec3 lid = skin * mix(0.9, 1.0, smoothstep(lash_at, lash_at + 0.3, ev));
		col = mix(col, lid, cover);
		float closed = smoothstep(0.7, 1.0, blink);
		float lash = (1.0 - smoothstep(0.0, 0.06, abs(ev - lash_at))) * smoothstep(0.3, 0.8, inside) * smoothstep(0.0, 0.25, blink);
		lash *= 1.0 - smoothstep(0.55, 1.0, u2) * 0.6 * closed;
		col = mix(col, lash_color.rgb, lash * 0.9);
	}
	if (!FRONT_FACING) {
		// A fold seen from behind (armpit or neck skin in a wide pose) is shown as skin, never as the
		// garment, the hair or the texture's hidden side.
		col = lid_color.rgb * 0.9;
	}
	ALBEDO = col;
	ROUGHNESS = roughness_value;
	METALLIC = 0.0;
	SPECULAR = 0.5;
	if (use_normal) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
	}
}
