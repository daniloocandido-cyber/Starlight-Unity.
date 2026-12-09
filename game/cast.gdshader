// Starlight cast material: painted vertex colours, outfit tint, soft studio lighting.
shader_type spatial;
render_mode cull_back;
uniform vec3 top_color : source_color = vec3(1.0);
uniform float top_mix = 0.0;
uniform float brightness = 1.06;
void fragment() {
    vec3 c = COLOR.rgb * brightness;
    float garment = 1.0 - COLOR.a;
    float l = dot(COLOR.rgb, vec3(0.299, 0.587, 0.114));
    vec3 tinted = top_color * clamp(l * 3.4, 0.0, 1.6);
    ALBEDO = mix(c, tinted, garment * top_mix);
    // Matte like the concept render: cloth, skin and stylised hair, no plastic sheen.
    ROUGHNESS = 0.9;
    SPECULAR = 0.08;
}
// Wrapped diffuse with a warm terminator reads like the soft render of the concept art
// instead of hard real-time shadows on the face and arms.
void light() {
    float ndl = dot(NORMAL, LIGHT);
    float wrap = clamp((ndl + 0.5) / 1.5, 0.0, 1.0);
    vec3 warm = mix(vec3(1.0), vec3(1.0, 0.78, 0.70), (1.0 - wrap) * 0.55);
    DIFFUSE_LIGHT += wrap * warm * ATTENUATION * LIGHT_COLOR / PI;
    vec3 H = normalize(LIGHT + VIEW);
    float spec = pow(clamp(dot(NORMAL, H), 0.0, 1.0), 24.0) * 0.035;
    SPECULAR_LIGHT += spec * ATTENUATION * LIGHT_COLOR;
    float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0) * clamp(ndl + 0.3, 0.0, 1.0);
    SPECULAR_LIGHT += rim * 0.10 * ATTENUATION * LIGHT_COLOR;
}
