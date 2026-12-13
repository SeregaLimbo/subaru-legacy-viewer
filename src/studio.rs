use bevy::{
    pbr::NotShadowCaster,
    prelude::*,
    render::{render_asset::RenderAssetUsages, render_resource::*},
};

// World-space studio probe. Analytically broaden the panels at each roughness level.
fn probe(images: &mut Assets<Image>, diffuse: bool) -> Handle<Image> {
    let size = if diffuse { 8 } else { 128 };
    let levels = if diffuse { 1 } else { 8 };
    let mut pixels = Vec::new();
    for face in 0..6 {
        for level in 0..levels {
            let n = size >> level;
            let rough = level as f32 / 7.;
            for j in 0..n {
                for i in 0..n {
                    let u = (2. * i as f32 + 1.) / n as f32 - 1.;
                    let v = (2. * j as f32 + 1.) / n as f32 - 1.;
                    let d = match face {
                        0 => Vec3::new(1., -v, -u),
                        1 => Vec3::new(-1., -v, u),
                        2 => Vec3::new(u, 1., v),
                        3 => Vec3::new(u, -1., -v),
                        4 => Vec3::new(u, -v, 1.),
                        _ => Vec3::new(-u, -v, -1.),
                    }
                    .normalize();
                    let Vec3 { x, y, z } = d.abs();
                    let strip = |offset: f32, width: f32| {
                        let w = width + rough * rough * 0.65;
                        (-(offset / w).powi(2)).exp() * width / w
                    };
                    let mut l = if d.y < 0. {
                        0.016 + 0.026 * y
                    } else {
                        0.015 + 0.058 * y
                    };
                    if d.y > 0. {
                        // Suspended longitudinal softboxes and transverse end lights.
                        l += strip(x - 0.56 * y, 0.055) * 0.82 * (y * 2.7).min(1.);
                        l += strip(z - 1.42 * y, 0.072) * 0.63 * (y * 2.4).min(1.);
                        l += strip(y - 0.26, 0.087) * 0.19;
                        l += strip(x.min(z) - 0.47 * x.max(z), 0.021)
                            * 0.44
                            * (1. - y * 1.65).max(0.);
                    }
                    if diffuse {
                        l = 0.018 + 0.018 * d.y;
                    } else {
                        l = l.lerp(0.048, rough.powi(4));
                    }
                    pixels.extend([(l * 236.) as u8, (l * 246.) as u8, (l * 255.) as u8, 255]);
                }
            }
        }
    }
    let mut image = Image::default();
    image.texture_descriptor.size = Extent3d {
        width: size,
        height: size,
        depth_or_array_layers: 6,
    };
    image.texture_descriptor.format = TextureFormat::Rgba8Unorm;
    image.texture_descriptor.mip_level_count = levels;
    image.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::Cube),
        ..default()
    });
    image.data = pixels;
    images.add(image)
}

pub fn lighting(
    mut commands: Commands,
    mut images: ResMut<Assets<Image>>,
    camera: Single<Entity, With<Camera3d>>,
) {
    commands.entity(*camera).insert(EnvironmentMapLight {
        diffuse_map: probe(&mut images, true),
        specular_map: probe(&mut images, false),
        intensity: 5500.,
        ..default()
    });
}

pub fn contact(
    p: &mut ChildBuilder,
    images: &mut Assets<Image>,
    meshes: &mut Assets<Mesh>,
    materials: &mut Assets<StandardMaterial>,
) {
    let mut pixels = Vec::new();
    for j in 0..128 {
        for i in 0..128 {
            let x = (i as f32 - 63.5) / 64.;
            let z = (j as f32 - 63.5) / 64.;
            let opacity = (-5. * (x.powi(4) + z.powi(4))).exp();
            pixels.extend([0, 0, 0, (opacity * 255.) as u8]);
        }
    }
    let texture = images.add(Image::new(
        Extent3d {
            width: 128,
            height: 128,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8Unorm,
        RenderAssetUsages::default(),
    ));
    let plane = meshes.add(Plane3d::default().mesh().size(1., 1.));
    let mut shadow = |x, z, w, h, opacity, y| {
        let mat = materials.add(StandardMaterial {
            base_color: Color::srgba(0., 0., 0., opacity),
            base_color_texture: Some(texture.clone()),
            alpha_mode: AlphaMode::Blend,
            unlit: true,
            ..default()
        });
        p.spawn((
            Mesh3d(plane.clone()),
            MeshMaterial3d(mat),
            NotShadowCaster,
            Transform::from_xyz(x, y, z).with_scale(Vec3::new(w, 1., h)),
        ));
    };
    shadow(0., 0., 2.85, 6.45, 0.68, 0.001);
    for x in [-0.736, 0.736] {
        for z in [-1.323, 1.341] {
            shadow(x, z, 0.62, 0.88, 0.72, 0.002);
            shadow(x, z, 0.36, 0.38, 0.94, 0.003);
        }
    }
}
