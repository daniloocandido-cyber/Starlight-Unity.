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
// 3.30: UV2 = signed eye coordinates (u toward her left, v up, in the eye ellipse) + 8 for her left eye.
// The eyelids are drawn from them, and the eyes look around: each eye has an eye-space panel baked from
// the model (lia3d_eyes.png): top row = the eye without its iris (alpha = the opening between the lids),
// bottom row = the iris alone, which slides by `gaze` and disappears under the lids.
// The lid colour is the skin around the eyes, as a source_color so every renderer decodes it like the albedo.
uniform float blink : hint_range(0.0, 1.0) = 0.0;
uniform vec4 lid_color : source_color = vec4(0.888, 0.62, 0.508, 1.0);
uniform vec4 lash_color : source_color = vec4(0.16, 0.07, 0.05, 1.0);
uniform sampler2D eye_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform float eye_layer = 0.0;
uniform vec2 gaze = vec2(0.0);

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

void fragment() {
	float side = step(4.0, UV2.y);
	vec2 e = vec2(UV2.x, UV2.y - 8.0 * side);
	float r2 = dot(e, e);
	vec3 base = texture(albedo_tex, UV).rgb;
	// Moving eyes (no effect away from the eyes: the opening mask is 0 there and r2 is large).
	vec2 pe = clamp(vec2(e.x + 1.3, 1.3 - e.y) / 2.6, vec2(0.004), vec2(0.996));
	vec2 pi = clamp(vec2(e.x - gaze.x + 1.3, 1.3 - (e.y - gaze.y)) / 2.6, vec2(0.004), vec2(0.996));
	vec4 eb = texture(eye_tex, vec2((pe.x + side) * 0.5, pe.y * 0.5));
	vec4 ei = texture(eye_tex, vec2((pi.x + side) * 0.5, 0.5 + pi.y * 0.5));
	float eye_w = eye_layer * eb.a * (1.0 - smoothstep(0.95, 1.15, r2));
	base = mix(base, mix(eb.rgb, ei.rgb, ei.a), eye_w);
	// Fabric texels of the pink top: blue above green and red well above blue (skin, hair and jeans fail).
	float rr = max(base.r, 0.02);
	float fabric = smoothstep(0.005, 0.025, (base.b - base.g) / rr) * smoothstep(0.2, 0.4, (base.r - base.b) / rr);
	float m = clamp((1.0 - COLOR.a) * top_mix * fabric, 0.0, 1.0);
	float shade = clamp(dot(base, LUMA) / max(dot(ref_color.rgb, LUMA), 0.02), 0.2, 1.8);
	vec3 col = mix(base, top_color.rgb * shade, m);
	if (blink > 0.001 && r2 < 1.5) {
		float ev = clamp((e.y + 1.0) * 0.5, 0.0, 1.0);          // height in the eye (0 bottom, 1 top)
		float u2 = clamp(e.x * e.x, 0.0, 1.0);                   // squared sideways distance from the centre
		float inside = clamp((1.0 - r2) * 3.0, 0.0, 1.0);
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
