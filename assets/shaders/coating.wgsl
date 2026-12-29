#import bevy_pbr::{
    forward_io::{VertexOutput, FragmentOutput},
    mesh_functions::get_world_from_local,
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing},
}

@group(2) @binding(100) var<uniform> glass: u32;

// Sample the metallic base in object space so the fine texture follows the
// turntable and the moving hood. Fade out flakes smaller than a screen pixel.
fn grain(p: vec3<f32>) -> f32 {
    var a = fract(p * vec3(0.1031, 0.1030, 0.0973));
    a += dot(a, a.yzx + vec3(33.33));
    return fract((a.x + a.y) * a.z) - 0.5;
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) front: bool) -> FragmentOutput {
    var p = pbr_input_from_standard_material(in, front);
    // Bevy 0.15's normal prepass skips clearcoat_N. Use the interpolated mesh
    // normal for the continuous outer varnish and leave SSAO on the base.
    let n = normalize(p.world_normal);
    p.N = n;
    p.clearcoat_N = n;
    let grazing = 1.0 - clamp(abs(dot(n, p.V)), 0.0, 1.0);
    if glass != 0u {
        let opacity = p.material.base_color.a * 0.82;
        p.material.base_color.a = opacity + (1.0 - opacity) * pow(grazing, 3.2);
        p.specular_occlusion = 1.0;
    } else {
#ifdef VERTEX_OUTPUT_INSTANCE_INDEX
        let model = get_world_from_local(in.instance_index);
        let object = (p.world_position.xyz - model[3].xyz) *
            mat3x3<f32>(model[0].xyz, model[1].xyz, model[2].xyz);
        let footprint = max(length(dpdx(object)), length(dpdy(object)));
        // Fade before a pixel spans a complete flake. The outer varnish
        // still reflects the studio with the unperturbed panel normal.
        let visible = 1.0 - smoothstep(0.00022, 0.00108, footprint);
        let cell = floor(object * 920.0);
        let sparkle = grain(cell) * visible;
        let flake = vec3(sparkle, grain(cell.yzx) * visible, grain(cell.zxy) * visible);
        p.N = normalize(n + 0.018 * flake);
        p.material.base_color = vec4(p.material.base_color.rgb * (1.0 + 0.08 * sparkle), 1.0);
#endif
        // Slightly cooler face colour where the metallic layer is seen obliquely.
        p.material.base_color = vec4(p.material.base_color.rgb *
            mix(vec3(0.88, 0.97, 1.04), vec3(1.32, 1.25, 1.18), grazing), 1.0);
    }
    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(p, apply_pbr_lighting(p));
    return out;
}
