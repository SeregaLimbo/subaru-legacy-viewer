#import bevy_pbr::{
    forward_io::{VertexOutput, FragmentOutput},
    mesh_view_bindings::view,
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing},
}

@group(2) @binding(100) var reflected: texture_2d<f32>;
@group(2) @binding(101) var reflected_sampler: sampler;

// An anisotropic soft reflection in the satin finish. The view and the
// reflection camera use the same vertical field of view, even on resize.
@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) front: bool) -> FragmentOutput {
    let p = pbr_input_from_standard_material(in, front);
    let extent = vec2<f32>(textureDimensions(reflected));
    let aspect = (view.viewport.z / view.viewport.w) * (extent.y / extent.x);
    let screen = (in.position.xy - view.viewport.xy) / view.viewport.zw;
    let uv = (screen - 0.5) * vec2(aspect, -1.0) + 0.5;
    let facing = clamp(dot(p.V, vec3(0., 1., 0.)), 0.0, 1.0);
    let rough = p.material.perceptual_roughness;
    let center = uv + p.N.xz * vec2(0.055, 0.095);
    let spread = vec2(6.5, 14.) * (0.32 + rough * rough * 4.8) / extent;
    var blur = vec3(0.0);
    var direction = vec2(0., 1.);
    for (var i = 0; i < 16; i++) {
        let delta = spread * direction * sqrt((f32(i) + 0.5) / 16.);
        let tap = textureSampleLevel(reflected, reflected_sampler, center + delta, 0.).rgb;
        blur += min(tap, vec3(1.05));
        direction = vec2(-0.73737 * direction.x - 0.67549 * direction.y,
                          0.67549 * direction.x - 0.73737 * direction.y);
    }
    let edge = 1.0 - smoothstep(0.46, 0.5, abs(uv.x - 0.5));
    let fresnel = 0.11 + 0.41 * pow(1.0 - facing, 3.);
    let strength = edge * fresnel * smoothstep(0.85, 0.99, p.N.y);
    let surface = apply_pbr_lighting(p);
    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(p, vec4(mix(surface.rgb, blur / 16., strength), 1.));
    return out;
}
