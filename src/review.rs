use crate::stand::Stand;
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

// Repeatable inspection with fixed turntable increments, independent of GPU speed.
pub fn inspect(
    mut commands: Commands,
    mut frame: Local<u32>,
    mut stand: Single<&mut Transform, With<Stand>>,
    mut camera: Single<&mut Transform, (With<Camera3d>, Without<Stand>)>,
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
