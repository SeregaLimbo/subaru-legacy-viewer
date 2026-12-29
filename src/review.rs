use crate::stand::Stand;
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

// Matched studio angles for inspecting the highlights over both wheel openings.
pub fn panel_shots(
    mut commands: Commands,
    mut frame: Local<usize>,
    mut hud: Query<&mut Node, Without<Parent>>,
    mut camera: Single<&mut Transform, With<crate::camera::Orbit>>,
    mut exit: EventWriter<AppExit>,
) {
    let views = [
        ("wheel", [1.86, 0.48, 1.65], [0.76, 0.32, 1.335]),
        ("wheel-hub", [1.33, 0.42, 1.47], [0.82, 0.318, 1.338]),
        ("wheel-rear", [-1.76, 0.54, -0.75], [-0.76, 0.36, -1.335]),
        ("wheel-shoulder", [1.17, 0.79, 1.84], [0.80, 0.51, 1.49]),
        ("rear-seat", [0.02, 1.10, -0.37], [0., 0.48, -1.02]),
        ("front-arch", [1.84, 0.79, 1.94], [0.83, 0.54, 1.36]),
        ("rear-arch", [1.83, 0.75, -1.99], [0.83, 0.56, -1.34]),
        ("front-corner", [1.43, 0.69, 2.85], [0.64, 0.45, 1.98]),
        ("rear-corner", [1.46, 0.84, -2.94], [0.63, 0.50, -2.12]),
        ("front-wing", [-1.76, 0.84, 0.67], [-0.81, 0.58, 1.39]),
        ("rear-wing", [-1.84, 0.96, -0.75], [-0.79, 0.62, -1.48]),
        ("front-cover", [-0.55, 0.65, 3.94], [0., 0.45, 2.10]),
        ("rear-cover", [0.55, 0.70, -3.99], [0., 0.46, -2.11]),
    ];
    *frame += 1;
    for mut node in &mut hud {
        node.display = Display::None;
    }
    match *frame {
        n if n >= 36 => {
            if let Some((name, eye, target)) = views.get((n - 36) / 9) {
                **camera = Transform::from_translation(Vec3::from(*eye))
                    .looking_at(Vec3::from(*target), Vec3::Y);
                if (n - 36) % 9 == 6 {
                    commands.spawn(Screenshot::primary_window())
                        .observe(save_to_disk(format!("target/panel-{name}.png")));
                }
            } else if n > 36 + views.len() * 9 + 12 {
                exit.send(AppExit::Success);
            }
        }
        _ => {}
    }
}

// Keep the lens, exposure and car placement fixed for the day/night comparison.
pub fn studio_shots(
    mut commands: Commands,
    mut frame: Local<u32>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    mut camera: Single<&mut Transform, With<crate::camera::Orbit>>,
    mut hood: ResMut<crate::hood::Hood>,
    beams: Query<&SpotLight, With<crate::lamps::Beam>>,
    sun: Single<&DirectionalLight>,
    hud: Query<&Node, Without<Parent>>,
    mut exit: EventWriter<AppExit>,
) {
    *frame += 1;
    let n = *frame;
    if matches!(n, 40 | 50 | 61 | 83 | 153) {
        assert_eq!(beams.iter().count(), 4);
        for beam in &beams {
            assert_eq!(beam.intensity > 0., matches!(n, 61 | 83));
        }
        assert_eq!(sun.illuminance < 100., n == 83);
        assert!(
            !hud.is_empty()
                && hud
                    .iter()
                    .all(|node| (node.display == Display::None) == (n > 40))
        );
    }
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/{label}.png")));
    };
    match n {
        40 => shot("day-ui"),
        43 => keys.press(KeyCode::KeyH),
        44 => keys.release(KeyCode::KeyH),
        50 => shot("day"),
        51 => keys.press(KeyCode::KeyL),
        52 => keys.release(KeyCode::KeyL),
        61 => shot("lamps-on"),
        62 => keys.press(KeyCode::KeyN),
        63 => keys.release(KeyCode::KeyN),
        83 => shot("night"),
        84..=87 => {
            **camera =
                Transform::from_xyz(6.6, 3.9, 4.42).looking_at(Vec3::new(0., 0.4, 1.32), Vec3::Y);
            if n == 87 {
                shot("light-pools");
            }
        }
        88..=94 => {
            **camera = Transform::from_xyz(-4., 1.16, -5.22).looking_at(Vec3::Y * 0.68, Vec3::Y);
            if n == 93 {
                shot("night-rear");
            }
        }
        95..=102 => {
            **camera =
                Transform::from_xyz(0.9, 0.83, 2.95).looking_at(Vec3::new(0.52, 0.64, 2.), Vec3::Y);
            if n == 101 {
                shot("night-lamp");
            }
        }
        103 => {
            for key in [KeyCode::KeyN, KeyCode::KeyL] {
                keys.press(key);
            }
        }
        104 => keys.release_all(),
        126..=132 => {
            **camera = Transform::from_xyz(1.05, 1.08, -3.11)
                .looking_at(Vec3::new(0.53, 0.87, -2.16), Vec3::Y);
            if n == 131 {
                shot("taillight");
            }
        }
        133..=141 => {
            **camera = Transform::from_xyz(2.06, 0.46, 1.56)
                .looking_at(Vec3::new(0.75, 0.30, 1.31), Vec3::Y);
            if n == 139 {
                shot("new-wheel");
            }
        }
        142..=149 => {
            **camera = Transform::from_xyz(1.08, 0.87, 2.95)
                .looking_at(Vec3::new(0.57, 0.654, 1.98), Vec3::Y);
            if n == 148 {
                shot("new-lamp");
            }
        }
        153 => shot("day-restored"),
        154..=160 => {
            **camera = Transform::from_xyz(0.47, 2.05, -2.56)
                .looking_at(Vec3::new(0., 1.23, -1.5), Vec3::Y);
            if n == 158 {
                shot("rear-glass");
            }
        }
        161..=168 => {
            **camera = Transform::from_xyz(0.46, 1.81, 1.97)
                .looking_at(Vec3::new(0., 1.15, 0.60), Vec3::Y);
            if n == 165 {
                shot("windshield");
            }
        }
        169..=176 => {
            **camera = Transform::from_xyz(1.7, 1.24, -0.5)
                .looking_at(Vec3::new(0.4, 0.82, 0.46), Vec3::Y);
            if n == 174 {
                shot("cabin");
            }
        }
        177..=184 => {
            **camera = Transform::from_xyz(-3.23, 0.76, 5.86)
                .looking_at(Vec3::new(0., 0.56, 0.13), Vec3::Y);
            if n == 182 {
                shot("polish");
            }
        }
        185 => {
            hood.open = true;
            hood.progress = 1.;
        }
        186..=191 => {
            **camera = Transform::from_xyz(0.35, 2.45, 2.86)
                .looking_at(Vec3::new(0., 0.63, 1.53), Vec3::Y);
            if n == 190 {
                shot("engine-detail");
            }
        }
        192 => keys.press(KeyCode::KeyH),
        193 => keys.release(KeyCode::KeyH),
        201 => {
            assert!(hud.iter().all(|node| node.display != Display::None));
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}

// Repeatable inspection with fixed turntable increments, independent of GPU speed.
pub fn inspect(
    mut commands: Commands,
    mut frame: Local<u32>,
    mut stand: Single<&mut Transform, With<Stand>>,
    mut camera: Single<&mut Transform, (With<crate::camera::Orbit>, Without<Stand>)>,
    mut exit: EventWriter<AppExit>,
    vehicle: Query<&Children, With<SceneRoot>>,
) {
    if vehicle.is_empty() {
        return;
    }
    *frame += 1;
    let n = *frame;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/{label}.png")));
    };
    if n == 48 {
        shot("after");
    }
    if (50..=170).contains(&n) {
        let i = n - 50;
        stand.rotation = Quat::from_rotation_y(std::f32::consts::TAU * i as f32 / 120.);
        if i % 15 == 0 {
            shot(&format!("turn{i}"));
        }
    }
    if n > 170 {
        stand.rotation = Quat::IDENTITY;
        let views = [
            ("lamp", [1.08, 0.87, 2.95], [0.57, 0.654, 1.98]),
            ("wheel", [2.06, 0.46, 1.56], [0.75, 0.30, 1.31]),
            ("glass", [0.62, 1.93, 2.94], [0., 1.12, 0.62]),
            ("side", [3.24, 1.32, 0.28], [0., 0.94, 0.]),
            ("low", [3.8, 0.14, 4.35], [0., 0.49, 0.]),
            ("other", [-1.95, 0.48, 1.58], [-0.75, 0.30, 1.31]),
            ("leftlamp", [-1.08, 0.87, 2.95], [-0.57, 0.654, 1.98]),
        ];
        if let Some((label, eye, target)) = views.get(((n - 171) / 6) as usize) {
            **camera = Transform::from_translation(Vec3::from(*eye))
                .looking_at(Vec3::from(*target), Vec3::Y);
            if (n - 171) % 6 == 4 {
                shot(label);
            }
        }
        if n == 227 {
            exit.send(AppExit::Success);
        }
    }
}
