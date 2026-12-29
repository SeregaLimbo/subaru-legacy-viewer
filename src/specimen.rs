//! Exploded detail views reuse the real mesh and material handles.
//! Only transforms are copied. The original engine remains assembled.
use crate::{engine::Inspection, stand::Stand};
use bevy::prelude::*;
use std::f32::consts::FRAC_PI_2;

pub const TITLES: [&str; 10] = [
    "PISTON",
    "TAPPET AND VALVE",
    "SPARK PLUG",
    "CONNECTING ROD",
    "FUEL INJECTOR",
    "IGNITION COIL",
    "THROTTLE BODY",
    "OIL FILTER",
    "FRONT BRAKE",
    "WHEEL BEARING",
];
const SOURCES: [&str; 10] = [
    "EJ.Piston.1",
    "Intake 1.0",
    "Ignition plug",
    "EJ.Rod.1",
    "Port injector",
    "Pencil coil",
    "Throttle assembly",
    "Oil filter",
    "Front brake right",
    "Wheel bearing",
];

#[derive(Component)]
pub struct DisplayPart {
    home: Transform,
    offset: Vec3,
}

#[derive(Component)]
pub struct DisplayRoot;

fn separation(part: u8, name: &str, p: Vec3) -> Vec3 {
    match part {
        0 => match name {
            "compression_ring" => Vec3::Z * if p.z > 23. { 60. } else { 49. },
            "oil_rail" => Vec3::Z * if p.z > 16. { 40. } else { 26. },
            "oil_spacer" => Vec3::Z * 33.,
            "circlip" => Vec3::Y * if p.y < 0. { -123. } else { 35. },
            "wrist_pin" => Vec3::NEG_Y * 107.,
            _ => Vec3::ZERO,
        },
        1 => match name {
            "bucket" => Vec3::Z * 59.,
            "collet" => Vec3::Z * 38.,
            "retainer" => Vec3::Z * 28.,
            "spring_base" => Vec3::Z * 10.,
            "stem_seal" => Vec3::Z * 12.,
            "guide" => Vec3::Z * 4.,
            "valve_seat" => Vec3::NEG_Z * 14.,
            s if s.starts_with("EJ.Spring.") => Vec3::X * 43. + Vec3::Z * 10.,
            _ => Vec3::ZERO,
        },
        2 => match name {
            "spark_boot" => Vec3::Z * 52.,
            "contact" => Vec3::Z * 25.,
            "ceramic" | "porcelain_rib" | "spark_tip" => Vec3::Z * 15.,
            "spark_hex" => Vec3::X * 28.,
            _ => Vec3::ZERO,
        },
        3 => match name {
            "rod_bush" => Vec3::NEG_Y * 34.,
            "rod_shell" => Vec3::NEG_Y * 43.,
            "rod_bolt" => Vec3::NEG_X * 43.,
            "rod_cap" => Vec3::Z * p.z.signum() * 17.,
            _ => Vec3::ZERO,
        },
        4 => match name {
            "injector_tip" => Vec3::NEG_Z * 21.,
            "injector_ring" if p.z < 30. => Vec3::NEG_Z * 10.,
            "injector_ring" => Vec3::Z * 11.,
            "injector_clip" => Vec3::NEG_Y * 29.,
            "injector_screen" => Vec3::Z * 21.,
            "electrical_socket" | "electrical_lock" | "pin" => Vec3::Y * 23.,
            _ => Vec3::ZERO,
        },
        5 => match name {
            "coil_neck" => Vec3::NEG_Z * 33.,
            "coil_shield" => Vec3::X * 43.,
            "coil_lip" => Vec3::NEG_Z * 9.,
            "coil_potting" => Vec3::Z * 19.,
            "electrical_socket" | "electrical_lock" | "pin" => Vec3::Y * 25.,
            "cap_screw" => Vec3::Z * 12.,
            _ => Vec3::ZERO,
        },
        6 => match name {
            "throttle_base" => Vec3::NEG_Z * 37.,
            "throttle_lid" => Vec3::X * 65.,
            "throttle_motor" => Vec3::Y * 29.,
            "throttle_controller" | "electrical_socket" | "electrical_lock" | "pin" => {
                Vec3::X * 36.
            }
            "butterfly" | "throttle_axle" => Vec3::Z * 53.,
            "cap_screw" if p.z > 0. => Vec3::Z * 65.,
            "cap_screw" => Vec3::Z * 12.,
            _ => Vec3::ZERO,
        },
        9 => match name {
            "hub_seal" => Vec3::Z * p.z.signum() * 54.,
            "inner_race" => Vec3::Z * p.z.signum() * 43.,
            "cage_rail" => {
                Vec3::Z * (p.z.signum() * 22. + (p.z - p.z.signum() * 6.5).signum() * 4.)
            }
            "bearing_ball" | "cage_web" => Vec3::Z * p.z.signum() * 22.,
            _ => Vec3::ZERO,
        },
        8 => match name {
            "brake_disc" | "surface_line" => Vec3::Z * (105. + p.z.signum() * 22.),
            "brake_vane" => Vec3::Z * 105.,
            "rotor_hat" => Vec3::Z * 144.,
            "dust_shield" => Vec3::NEG_Z * 80.,
            "brake_pad" | "pad_plate" | "pad_channel" => Vec3::new(89., 0., p.z.signum() * 42.),
            "caliper_jaw" | "pad_spring" => Vec3::new(89., 0., 96.),
            "bridge" => Vec3::X * 126.,
            "brake_piston" | "caliper_boot" => Vec3::new(89., 0., -62.),
            _ if p.x > 80. => Vec3::new(89., 0., -100.),
            _ => Vec3::ZERO,
        },
        _ => match name {
            "filter_base" | "filter_gasket" => Vec3::NEG_Z * 30.,
            "anti_drain" => Vec3::NEG_Z * 16.,
            "filter_outer" | "filter_band" => Vec3::X * 89.,
            "filter_spring" | "filter_relief" => Vec3::Z * 23.,
            "filter_disc" if p.z > 40. => Vec3::Z * 10.,
            _ => Vec3::ZERO,
        },
    }
}

pub fn select(
    mut commands: Commands,
    state: Res<Inspection>,
    mut shown: Local<Option<u8>>,
    stand: Single<Entity, With<Stand>>,
    displays: Query<Entity, With<DisplayRoot>>,
    names: Query<(Entity, &Name), Without<Mesh3d>>,
    children: Query<&Children>,
    parents: Query<&Parent>,
    local: Query<(&Transform, Option<&Name>)>,
    meshes: Query<(&Mesh3d, &MeshMaterial3d<StandardMaterial>)>,
) {
    let desired = (state.active && state.layer == 10).then_some(state.sample);
    if desired == *shown {
        return;
    }
    for e in &displays {
        commands.entity(e).despawn_recursive();
    }
    *shown = None;
    let Some(part) = desired else {
        return;
    };
    let Some((source, _)) = names
        .iter()
        .find(|(_, n)| n.as_str() == SOURCES[part as usize])
    else {
        return;
    };
    let frame = commands
        .spawn((DisplayRoot, Transform::default(), Visibility::Inherited))
        .set_parent(*stand)
        .id();
    for child in children.iter_descendants(source) {
        let Ok((mesh, material)) = meshes.get(child) else {
            continue;
        };
        let mut home = Transform::IDENTITY;
        let mut name = "";
        for e in std::iter::once(child)
            .chain(parents.iter_ancestors(child))
            .take_while(|&e| e != source)
        {
            if let Ok((t, n)) = local.get(e) {
                if e != child && name.is_empty() {
                    name = n.map_or("", |s| s.as_str());
                }
                home = t.mul_transform(home);
            }
        }
        let offset = separation(part, name, home.translation);
        commands
            .spawn((
                mesh.clone(),
                material.clone(),
                home,
                DisplayPart { home, offset },
            ))
            .set_parent(frame);
    }
    *shown = desired;
}

pub fn layout(
    state: Res<Inspection>,
    time: Res<Time>,
    mut amount: Local<f32>,
    mut root: Query<&mut Transform, (With<DisplayRoot>, Without<DisplayPart>)>,
    mut pieces: Query<(&DisplayPart, &mut Transform)>,
) {
    if !state.active || state.layer != 10 {
        *amount = 0.;
        return;
    }
    let goal = if state.open_shell { 1. } else { 0. };
    *amount = (*amount + (goal - *amount).clamp(-time.delta_secs() * 2., time.delta_secs() * 2.))
        .clamp(0., 1.);
    let k = *amount * *amount * (3. - 2. * *amount);
    let (shift, rotation, size) = match state.sample {
        0 => (
            Vec3::new(0., -48. * k, 5. + 14. * k),
            Quat::from_rotation_z(-0.49 * k),
            0.012 - 0.0056 * k,
        ),
        1 => (
            Vec3::new(11. * k, 0., 46. + 25. * k),
            Quat::IDENTITY,
            0.012 - 0.005 * k,
        ),
        2 => (
            Vec3::new(6. * k, 0., 45. + 24. * k),
            Quat::IDENTITY,
            0.012 - 0.004 * k,
        ),
        3 => (
            Vec3::new(57. - 12. * k, -12. * k, 0.),
            Quat::from_rotation_y(-FRAC_PI_2),
            0.0065 - 0.001 * k,
        ),
        4 => (Vec3::new(0., 4., 31.), Quat::IDENTITY, 0.017 - 0.006 * k),
        5 => (
            Vec3::new(6., 0., 42. - 10. * k),
            Quat::IDENTITY,
            0.012 - 0.004 * k,
        ),
        6 => (
            Vec3::new(14. + 25. * k, 9., 0.),
            Quat::from_rotation_x(0.65),
            0.008 - 0.002 * k,
        ),
        9 => (Vec3::ZERO, Quat::from_rotation_x(0.35), 0.013 - 0.0058 * k),
        8 => (
            Vec3::new(10. + 60. * k, 0., 0.),
            Quat::from_rotation_x(1.34),
            0.00365 - 0.0009 * k,
        ),
        _ => (
            Vec3::new(42. * k, 0., 32.),
            Quat::from_rotation_x(2.7),
            0.013 - 0.005 * k,
        ),
    };
    let rot = Quat::from_rotation_x(-FRAC_PI_2) * rotation;
    for mut t in &mut root {
        *t = Transform {
            translation: Vec3::Y * 0.86 - rot * shift * size,
            rotation: rot,
            scale: Vec3::splat(size),
        };
    }
    for (p, mut t) in &mut pieces {
        t.translation = p.home.translation + p.offset * k;
    }
}
