// Starlight 3.12 cast material: painted vertex colours, outfit tint on the top garment.
shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
uniform vec3 top_color : source_color = vec3(1.0);
uniform float top_mix = 0.0;
uniform float brightness = 1.0;
void fragment() {
    vec3 c = COLOR.rgb * brightness;
    float garment = 1.0 - COLOR.a;
    float l = dot(COLOR.rgb, vec3(0.299, 0.587, 0.114));
    vec3 tinted = top_color * clamp(l * 3.4, 0.0, 1.6);
    ALBEDO = mix(c, tinted, garment * top_mix);
    ROUGHNESS = 0.58;
    SPECULAR = 0.35;
    RIM = 0.35;
    RIM_TINT = 0.6;
}
