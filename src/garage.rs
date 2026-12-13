use crate::{stand::Stand, vehicle};
use bevy::prelude::*;

pub fn setup(
    mut commands: Commands,
    server: Res<AssetServer>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut images: ResMut<Assets<Image>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    let mut surface = |rgb: [f32; 3], roughness, metallic| {
        materials.add(StandardMaterial {
            base_color: Color::srgb_from_array(rgb),
            perceptual_roughness: roughness,
            metallic,
            ..default()
        })
    };
    let wall = surface([0.153, 0.177, 0.206], 0.8, 0.);
    let floor = surface([0.32, 0.335, 0.35], 0.79, 0.);
    let base = surface([0.065, 0.082, 0.11], 0.41, 0.4);
    let deck = surface([0.39, 0.405, 0.43], 0.75, 0.08);
    let silver = surface([0.58, 0.63, 0.67], 0.3, 0.7);
    let strip = materials.add(StandardMaterial {
        emissive: LinearRgba::rgb(5., 6., 7.),
        ..default()
    });
    let accent = materials.add(StandardMaterial {
        emissive: LinearRgba::rgb(0.27, 0.79, 1.3),
        ..default()
    });
    let cube = meshes.add(Cuboid::default());
    let cylinder = meshes.add(Cylinder::new(1., 1.).mesh().resolution(160));
    commands
        .spawn((
            Name::new("Turntable"),
            Stand::default(),
            Transform::default(),
            Visibility::default(),
        ))
        .with_children(|p| {
            for (r, y, h, mat) in [
                (3.14, -0.128, 0.11, &base),
                (3.134, -0.069, 0.009, &accent),
                (3.14, -0.035, 0.06, &silver),
                (3.105, -0.005, 0.01, &deck),
            ] {
                p.spawn((
                    Mesh3d(cylinder.clone()),
                    MeshMaterial3d(mat.clone()),
                    Transform::from_xyz(0., y, 0.).with_scale(Vec3::new(r, h, r)),
                ));
            }
            for i in 0..72 {
                let rotation = Quat::from_rotation_y(i as f32 * std::f32::consts::TAU / 72.);
                let len = if i % 6 == 0 { 0.12 } else { 0.042 };
                p.spawn((
                    Mesh3d(cube.clone()),
                    MeshMaterial3d(base.clone()),
                    Transform::from_rotation(rotation)
                        .with_translation(rotation * Vec3::new(0., 0.0004, 3.043 - len / 2.))
                        .with_scale(Vec3::new(0.012, 0.001, len)),
                ));
            }
            crate::studio::contact(p, &mut images, &mut meshes, &mut materials);
            vehicle::load(p, &server);
        });
    let mut block = |pos: Vec3, size: Vec3, rot: Quat, mat: &Handle<StandardMaterial>| {
        commands.spawn((
            bevy::pbr::NotShadowCaster,
            Mesh3d(cube.clone()),
            MeshMaterial3d(mat.clone()),
            Transform::from_rotation(rot)
                .with_scale(size)
                .with_translation(rot * pos),
        ));
    };
    block(
        Vec3::new(0., -0.24, 0.),
        Vec3::new(32., 0.12, 32.),
        Quat::IDENTITY,
        &floor,
    );
    block(
        Vec3::new(0., 12.45, 0.),
        Vec3::new(32., 0.2, 32.),
        Quat::IDENTITY,
        &wall,
    );
    for i in 0..4 {
        let q = Quat::from_rotation_y(i as f32 * std::f32::consts::FRAC_PI_2);
        block(Vec3::new(0., 6., 15.), Vec3::new(30., 13., 0.2), q, &wall);
        for j in -5..=5 {
            block(
                Vec3::new(j as f32 * 3., 6., 14.85),
                Vec3::new(0.095, 13., 0.15),
                q,
                &base,
            );
            if j % 2 != 0 {
                block(
                    Vec3::new(j as f32 * 3., 2.3, 14.74),
                    Vec3::new(0.066, 3.65, 0.055),
                    q,
                    &strip,
                );
            }
            block(
                Vec3::new(j as f32 * 3., -0.18, 7.5),
                Vec3::new(0.012, 0.002, 15.),
                q,
                &wall,
            );
        }
        block(
            Vec3::new(0., 0.17, 14.7),
            Vec3::new(30., 0.7, 0.14),
            q,
            &base,
        );
        block(
            Vec3::new(0., 0.55, 14.7),
            Vec3::new(30., 0.032, 0.14),
            q,
            &accent,
        );
        for j in -2..=2 {
            block(
                Vec3::new(j as f32 * 5., 12.23, 9.),
                Vec3::new(4.65, 0.1, 0.36),
                q,
                &strip,
            );
        }
    }
    for x in -2..=2 {
        block(
            Vec3::new(x as f32 * 2., 12.22, 0.),
            Vec3::new(0.32, 0.1, 11.),
            Quat::IDENTITY,
            &strip,
        );
    }
    commands.insert_resource(AmbientLight {
        color: Color::srgb(0.87, 0.92, 1.),
        brightness: 55.,
        ..default()
    });
    commands.spawn((
        DirectionalLight {
            illuminance: 1550.,
            shadows_enabled: true,
            ..default()
        },
        Transform::from_xyz(3., 7., 4.).looking_at(Vec3::ZERO, Vec3::Y),
    ));
    for (x, y, z) in [(3., 4., -3.), (-3., 3., 3.), (-4., 4., -3.), (2., 5., 4.)] {
        commands.spawn((
            PointLight {
                intensity: 14500.,
                radius: 0.85,
                range: 19.,
                ..default()
            },
            Transform::from_xyz(x, y, z),
        ));
    }
}
