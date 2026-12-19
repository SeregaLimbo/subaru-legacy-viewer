use bevy::{
    pbr::NotShadowCaster,
    prelude::*,
    render::{render_asset::RenderAssetUsages, render_resource::*},
};

// World-space studio probe. Analytically broaden the panels at each roughness level.
fn probe(images: &mut Assets<Image>, diffuse: bool) -> Handle<Image> {
    let size = if diffuse { 8 } else { 256 };
    let levels = if diffuse { 1 } else { 9 };
    let mut pixels = Vec::new();
    for face in 0..6 {
        for level in 0..levels {
            let n = size >> level;
            let rough = level as f32 / (levels - 1).max(1) as f32;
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
                        l += strip(x - 0.56 * y, 0.039) * 0.82 * (y * 2.7).min(1.);
                        l += strip(x - 0.69 * y, 0.018) * 0.53 * (y * 2.7).min(1.);
                        l += strip(z - 1.42 * y, 0.061) * 0.63 * (y * 2.4).min(1.);
                        l += strip(y - 0.26, 0.056) * 0.17;
                        l += strip(y - 0.315, 0.012) * 0.3;
                        l += strip(x.min(z) - 0.47 * x.max(z), 0.021)
                            * 0.44
                            * (1. - y * 1.65).max(0.);
                    }
                    if diffuse {
                        l = 0.018 + 0.018 * d.y;
                    } else {
                        l = l.lerp(0.048, rough.powi(4));
                    }
                    // Cooler segmented window band reflected at grazing angles.
                    let sky = if diffuse {
                        0.
                    } else {
                        let across = x.min(z) / x.max(z).max(0.01);
                        let mullions = 0.58 + 0.42 * (across * 11.6).cos();
                        strip(d.y - 0.116, 0.061) * (0.04 + 0.16 * mullions)
                    };
                    pixels.extend([
                        (l * 236. + sky * 112.) as u8,
                        (l * 246. + sky * 185.) as u8,
                        (l * 255. + sky * 250.) as u8,
                        255,
                    ]);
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
    cameras: Query<Entity, With<Camera3d>>,
) {
    let map = EnvironmentMapLight {
        diffuse_map: probe(&mut images, true),
        specular_map: probe(&mut images, false),
        intensity: 5500.,
        ..default()
    };
    for camera in &cameras {
        commands.entity(camera).insert(map.clone());
    }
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
            crate::reflection::floor(),
            MeshMaterial3d(mat),
            NotShadowCaster,
            Transform::from_xyz(x, y, z).with_scale(Vec3::new(w, 1., h)),
        ));
    };
    shadow(0., 0., 3.58, 7.24, 0.77, 0.001);
    shadow(0., 0., 2.92, 6.6, 0.84, 0.0015);
    for x in [-0.736, 0.736] {
        for z in [-1.323, 1.341] {
            shadow(x, z, 0.73, 0.92, 0.80, 0.002);
            shadow(x, z, 0.36, 0.38, 0.94, 0.003);
        }
    }
}

#[derive(Component)]
pub struct Softbox(f32);

#[derive(Resource, Default)]
pub struct Ambience {
    night: bool,
    blend: f32,
}

pub fn fixtures(commands: &mut Commands) {
    commands.insert_resource(AmbientLight {
        color: Color::srgb(0.82, 0.89, 1.),
        brightness: 38.,
    });
    commands.spawn((
        DirectionalLight {
            illuminance: 1050.,
            shadows_enabled: true,
            ..default()
        },
        Transform::from_xyz(3., 7., -3.).looking_at(Vec3::ZERO, Vec3::Y),
    ));
    for (pos, power, color) in [
        (Vec3::new(3., 4., -3.), 24000., Color::srgb(0.75, 0.86, 1.)),
        (Vec3::new(-3., 3., 3.), 18000., Color::srgb(1., 0.9, 0.81)),
        (Vec3::new(-4., 4., -3.), 26500., Color::srgb(0.81, 0.91, 1.)),
        (Vec3::new(2., 5., 4.), 19500., Color::srgb(0.99, 0.98, 1.)),
    ] {
        commands.spawn((
            Softbox(power),
            PointLight {
                intensity: power,
                color,
                radius: 0.58,
                range: 13.,
                ..default()
            },
            Transform::from_translation(pos),
        ));
    }
    for i in 0..4 {
        let q = Quat::from_rotation_y(i as f32 * std::f32::consts::FRAC_PI_2);
        for x in [-8., 0., 8.] {
            let pos = q * Vec3::new(x, 4.49, 12.76);
            commands.spawn((
                SpotLight {
                    intensity: 580000.,
                    color: Color::srgb(0.79, 0.89, 1.),
                    inner_angle: 0.24,
                    outer_angle: 0.97,
                    radius: 0.55,
                    range: 8.,
                    ..default()
                },
                Transform::from_translation(pos).looking_at(q * Vec3::new(x, 0.65, 13.92), Vec3::Y),
            ));
        }
    }
}

pub fn dimmer(
    time: Res<Time>,
    keys: Res<ButtonInput<KeyCode>>,
    mut studio: ResMut<Ambience>,
    mut ambient: ResMut<AmbientLight>,
    mut sun: Query<&mut DirectionalLight>,
    mut fill: Query<(&Softbox, &mut PointLight)>,
    mut maps: Query<&mut EnvironmentMapLight>,
) {
    if keys.just_pressed(KeyCode::KeyN) {
        studio.night = !studio.night;
    }
    let goal = if studio.night { 1. } else { 0. };
    if studio.blend == goal {
        return;
    }
    let step = time.delta_secs() * 1.7;
    studio.blend += (goal - studio.blend).clamp(-step, step);
    let t = studio.blend;
    ambient.brightness = 38.0_f32.lerp(9., t);
    for mut key in &mut sun {
        key.illuminance = 1050.0_f32.lerp(55., t);
    }
    for (box_light, mut point) in &mut fill {
        point.intensity = box_light.0 * (1. - t * 0.88);
    }
    for mut map in &mut maps {
        map.intensity = 5500.0_f32.lerp(2100., t);
    }
}
