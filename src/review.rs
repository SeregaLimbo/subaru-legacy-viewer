use crate::stand::Stand;
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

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
