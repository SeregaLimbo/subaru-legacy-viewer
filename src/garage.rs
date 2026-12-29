use crate::{lamps, reflection, stand::Stand, surface::Finish, vehicle};
use bevy::{pbr::NotShadowCaster, prelude::*};
use std::f32::consts::{FRAC_PI_2, TAU};

fn finish(rgb: [f32; 3], roughness: f32, metallic: f32) -> StandardMaterial {
    StandardMaterial {
        base_color: Color::srgb_from_array(rgb),
        perceptual_roughness: roughness,
        metallic,
        ..default()
    }
}

pub fn setup(
    mut commands: Commands,
    server: Res<AssetServer>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut images: ResMut<Assets<Image>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
    mut decks: ResMut<Assets<reflection::Deck>>,
    mirror: Res<reflection::Reflection>,
) {
    commands.spawn((
        crate::lift::Backdrop, NotShadowCaster, Visibility::Hidden,
        Mesh3d(meshes.add(Cuboid::new(21.,7.,21.))),
        MeshMaterial3d(materials.add(StandardMaterial{
            base_color:Color::srgb(0.165,0.189,0.225),unlit:true,cull_mode:Some(bevy::render::render_resource::Face::Front),..default()
        })),
        Transform::from_xyz(0.,5.35,0.),
    ));
    let finish_tile = Finish::new(&mut images);
    let floor = materials.add(finish_tile.material(
        Color::srgb(0.235, 0.258, 0.29),
        Vec2::splat(8.),
        0.69,
        0.045,
    ));
    let deck = decks.add(reflection::Deck {
        base: finish_tile.material(
            Color::srgb(0.345, 0.365, 0.395),
            Vec2::splat(2.),
            0.51,
            0.24,
        ),
        extension: mirror.clone(),
    });
    let pillar = materials.add(finish_tile.material(
        Color::srgb(0.36, 0.38, 0.4),
        Vec2::new(0.43, 2.4),
        0.94,
        0.,
    ));
    let base = materials.add(finish([0.053, 0.066, 0.081], 0.42, 0.46));
    let silver = materials.add(finish([0.58, 0.63, 0.67], 0.275, 0.76));
    let black = materials.add(finish([0.024, 0.032, 0.042], 0.82, 0.03));
    let wall = materials.add(finish([0.135, 0.156, 0.19], 0.66, 0.05));
    let shutter = materials.add(finish([0.225, 0.245, 0.268], 0.46, 0.38));
    let brass = materials.add(finish([0.84, 0.47, 0.105], 0.48, 0.24));
    let enamel = materials.add(finish([0.51, 0.108, 0.072], 0.36, 0.36));
    let strip = materials.add(StandardMaterial {
        emissive: LinearRgba::rgb(3.6, 4.2, 5.1),
        ..default()
    });
    let accent = materials.add(StandardMaterial {
        emissive: LinearRgba::rgb(0.44, 0.67, 0.92),
        ..default()
    });
    let glass = materials.add(StandardMaterial {
        base_color: Color::srgb(0.03, 0.04, 0.05),
        emissive: LinearRgba::rgb(0.105, 0.19, 0.31),
        emissive_texture: Some(crate::surface::glazing(&mut images)),
        perceptual_roughness: 0.21,
        metallic: 0.48,
        ..default()
    });
    let mut cube = Mesh::from(Cuboid::default());
    cube.generate_tangents().unwrap();
    let cube = meshes.add(cube);
    let mut cylinder = Cylinder::new(1., 1.).mesh().resolution(256).build();
    cylinder.generate_tangents().unwrap();
    let cylinder = meshes.add(cylinder);

    commands
        .spawn((
            Name::new("Turntable"),
            Stand::default(),
            Transform::default(),
            Visibility::default(),
        ))
        .with_children(|p| {
            // A turned edge, a recessed LED band and concentric inlays in the deck.
            p.spawn((
                Mesh3d(cylinder.clone()),
                MeshMaterial3d(deck),
                reflection::floor(),
                Transform::from_xyz(0., -0.005, 0.).with_scale(Vec3::new(3.105, 0.01, 3.105)),
            ));
            for (r, y, h, mat) in [
                (3.14, -0.128, 0.11, &base),
                (3.134, -0.069, 0.009, &accent),
                (3.14, -0.035, 0.06, &silver),
            ] {
                p.spawn((
                    Mesh3d(cylinder.clone()),
                    MeshMaterial3d(mat.clone()),
                    reflection::floor(),
                    Transform::from_xyz(0., y, 0.).with_scale(Vec3::new(r, h, r)),
                ));
            }
            for (inner, outer, mat) in [
                (2.885, 2.896, &base),
                (2.899, 2.904, &silver),
                (3.062, 3.073, &base),
                (3.074, 3.105, &silver),
            ] {
                p.spawn((
                    Mesh3d(meshes.add(Annulus::new(inner, outer).mesh().resolution(256))),
                    reflection::floor(),
                    MeshMaterial3d(mat.clone()),
                    NotShadowCaster,
                    Transform::from_xyz(0., 0.001, 0.)
                        .with_rotation(Quat::from_rotation_x(-FRAC_PI_2)),
                ));
            }
            let screw = meshes.add(Cylinder::new(0.014, 0.003).mesh().resolution(6));
            for i in 0..96 {
                let rotation = Quat::from_rotation_y(i as f32 * TAU / 96.);
                if i % 4 == 0 {
                    let pos = rotation * Vec3::new(0., 0.001, 2.947);
                    p.spawn((
                        Mesh3d(cylinder.clone()),
                        MeshMaterial3d(base.clone()),
                        reflection::floor(),
                        NotShadowCaster,
                        Transform::from_translation(pos).with_scale(Vec3::new(0.023, 0.002, 0.023)),
                    ));
                    p.spawn((
                        Mesh3d(screw.clone()),
                        reflection::floor(),
                        MeshMaterial3d(silver.clone()),
                        NotShadowCaster,
                        Transform::from_translation(pos + Vec3::Y * 0.002).with_rotation(rotation),
                    ));
                }
                let major = i % 8 == 0;
                let len = if major { 0.063 } else { 0.027 };
                let mat = if major { &brass } else { &base };
                p.spawn((
                    Mesh3d(cube.clone()),
                    reflection::floor(),
                    MeshMaterial3d(mat.clone()),
                    NotShadowCaster,
                    Transform::from_rotation(rotation)
                        .with_translation(rotation * Vec3::new(0., 0.001, 3.045 - len / 2.))
                        .with_scale(Vec3::new(if major { 0.037 } else { 0.009 }, 0.002, len)),
                ));
            }
            crate::studio::contact(p, &mut images, &mut meshes, &mut materials);
            p.spawn((crate::lift::Car,Transform::default(),Visibility::default())).with_children(|car|{
                lamps::spawn(car);
                crate::cockpit::lights(car);
                crate::hood::inspection_lights(car);
            });
            vehicle::load(p, &server);
        });

    // Room geometry stays beyond the orbit even when the focus point is offset.
    commands.spawn((
        Mesh3d(meshes.add(Plane3d::default().mesh().size(32., 32.))),
        MeshMaterial3d(materials.add(crate::surface::floor_shade(&mut images))),
        reflection::floor(),
        NotShadowCaster,
        Transform::from_xyz(0., -0.172, 0.),
    ));
    let mut block = |pos: Vec3, size: Vec3, rot: Quat, mat: &Handle<StandardMaterial>| {
        commands.spawn((
            NotShadowCaster,
            if pos.y < -0.15 {
                reflection::floor()
            } else {
                default()
            },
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
    for side in 0..4 {
        let q = Quat::from_rotation_y(side as f32 * FRAC_PI_2);
        let mut panel = |x, y, z, w, h, d, m: &Handle<StandardMaterial>| {
            block(Vec3::new(x, y, z), Vec3::new(w, h, d), q, m)
        };
        panel(0., 6., 15., 30., 13., 0.2, &wall);
        panel(0., 0.07, 14.74, 30., 0.5, 0.18, &black);
        panel(0., 0.36, 14.72, 30., 0.04, 0.13, &brass);
        panel(0., 4.94, 14.57, 30., 0.33, 0.55, &base);
        panel(0., 4.75, 14.42, 30., 0.035, 0.26, &silver);
        panel(0., 3.97, 14.59, 30., 0.065, 0.09, &base);
        for x in [-12., -6., 0., 6., 12.] {
            panel(x, -0.18, 7.5, 0.024, 0.003, 15., &base);
            panel(x, 11.93, 8., 0.24, 0.45, 14., &base);
        }
        for x in [-12., -4., 4., 12.] {
            panel(x, -0.18, 12.06, 0.068, 0.006, 4.25, &brass);
            panel(x, -0.18, 9.94, 1.05, 0.006, 0.068, &brass);
            panel(x, 6., 14.64, 0.66, 12.4, 0.63, &pillar);
            panel(x, 0.40, 14.56, 0.72, 1.14, 0.61, &base);
            panel(x, 0.85, 14.24, 0.72, 0.075, 0.035, &brass);
            panel(x, 2.64, 14.24, 0.19, 2.67, 0.16, &black);
            panel(x, 2.64, 14.15, 0.072, 2.44, 0.035, &strip);
            panel(x, 4.01, 14.29, 0.49, 0.41, 0.13, &base);
        }
        // Ribbed roll-up doors alternate with workshop glazing.
        for bay in -1..=1 {
            let x = bay as f32 * 8.;
            panel(x, 2.01, 14.78, 7.22, 4.38, 0.21, &black);
            if (side + bay) % 2 == 0 {
                for sign in [-1., 1.] {
                    let t = x + sign * 3.48;
                    panel(t, 0.33, 13.79, 0.15, 1.02, 0.15, &brass);
                    panel(t, -0.14, 13.79, 0.28, 0.08, 0.28, &base);
                    for y in [0.35, 0.64, 0.84] {
                        panel(t, y, 13.79, 0.16, 0.099, 0.16, &base);
                    }
                }
                panel(x, 1.89, 14.57, 6.82, 4.14, 0.20, &shutter);
                for k in 0..17 {
                    panel(x, k as f32 * 0.242, 14.458, 6.82, 0.019, 0.04, &base);
                }
                panel(x, 1.89, 14.418, 6.81, 0.445, 0.08, &black);
                for k in -2..=2 {
                    panel(x + 1.31 * k as f32, 1.89, 14.37, 1.21, 0.315, 0.02, &glass);
                }
                panel(x, 4.11, 14.45, 7.27, 0.32, 0.52, &base);
            } else {
                panel(x, 1.79, 14.56, 6.96, 3.88, 0.17, &wall);
                panel(x, 2.52, 14.39, 6.73, 2.27, 0.15, &base);
                panel(x, 2.51, 14.29, 6.53, 2.12, 0.055, &glass);
                for k in -3..3 {
                    panel(
                        x + 0.94 * (k as f32 + 0.5),
                        2.51,
                        14.23,
                        0.054,
                        2.17,
                        0.066,
                        &black,
                    );
                }
                panel(x, 2.05, 14.25, 6.7, 0.041, 0.05, &black);
                panel(x, 3.12, 14.25, 6.7, 0.041, 0.05, &black);
                // Low tool chests and metal worktop under each partition.
                for k in [-1., 1.] {
                    let t = x + k * 2.39;
                    panel(t, 0.35, 13.95, 1.61, 1., 0.65, &base);
                    panel(t, 0.87, 13.95, 1.68, 0.066, 0.73, &silver);
                    for j in 0..5 {
                        panel(
                            t,
                            0.012 + 0.18 * j as f32,
                            13.6,
                            1.52,
                            0.159,
                            0.063,
                            if k > 0. { &enamel } else { &shutter },
                        );
                        panel(
                            t,
                            0.066 + 0.18 * j as f32,
                            13.56,
                            1.32,
                            0.022,
                            0.04,
                            &silver,
                        );
                    }
                }
            }
            panel(x, 4.46, 14.22, 5.24, 0.19, 0.48, &base);
            panel(x, 4.401, 13.958, 5.04, 0.047, 0.052, &strip);
            panel(x, 4.352, 14.15, 5.04, 0.025, 0.33, &strip);
            panel(x, 6.06, 14.76, 7.14, 1.48, 0.15, &glass);
            for k in -2..2 {
                panel(
                    x + 1.45 * (k as f32 + 0.5),
                    6.06,
                    14.65,
                    0.11,
                    1.53,
                    0.1,
                    &base,
                );
            }
        }
        for j in -2..=2 {
            panel(j as f32 * 5., 11.62, 9., 4.65, 0.1, 0.36, &strip);
        }
    }
    for x in -2..=2 {
        block(
            Vec3::new(x as f32 * 2., 11.57, 0.),
            Vec3::new(0.32, 0.1, 11.),
            Quat::IDENTITY,
            &strip,
        );
    }
    crate::studio::fixtures(&mut commands);
}
