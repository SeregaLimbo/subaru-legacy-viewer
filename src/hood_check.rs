use crate::hood::{Hinge, Hood};
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

pub fn run(
    mut commands: Commands,
    mut step: Local<u32>,
    mut mouse: ResMut<ButtonInput<MouseButton>>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    mut window: Single<&mut Window>,
    panel: Query<&GlobalTransform, With<Hinge>>,
    camera: Single<(&Camera, &GlobalTransform), With<crate::camera::Orbit>>,
    hood: Res<Hood>,
    mut exit: EventWriter<AppExit>,
) {
    if panel.is_empty() {
        return;
    }
    let panel = panel.single();
    *step += 1;
    let n = *step;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/{label}.png")));
    };
    match n {
        25 | 36 | 120 => {
            let pt = panel.transform_point(Vec3::new(0., -1.77, 0.89));
            let pos = camera.0.world_to_viewport(camera.1, pt).unwrap();
            window.set_cursor_position(Some(pos));
            mouse.press(MouseButton::Left);
        }
        26 => {
            let pos = window.cursor_position().unwrap();
            window.set_cursor_position(Some(pos + Vec2::X * 30.));
        }
        27 | 37 | 121 => mouse.release(MouseButton::Left),
        29 => assert!(!hood.open, "drag toggled hood"),
        39 => assert!(hood.open, "hood was not picked"),
        51 => {
            assert!(hood.progress > 0. && hood.progress < 1.);
            shot("partial");
        }
        75 => keys.press(KeyCode::KeyF),
        76 => keys.release(KeyCode::KeyF),
        93 => keys.press(KeyCode::KeyR),
        94 => keys.release(KeyCode::KeyR),
        70 => {
            assert_eq!(hood.progress, 1.);
            shot("raised");
        }
        87 => shot("bay"),
        100 => shot("motor"),
        112 => shot("inside"),
        123 => assert!(!hood.open, "inside was not picked"),
        155 => {
            assert_eq!(hood.progress, 0.);
            shot("closed");
        }
        165 => {
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
pub fn view(
    mut n: Local<u32>,
    _panel: Query<&Hinge>,
    mut camera: Single<&mut Transform, With<crate::camera::Orbit>>,
) {
    if _panel.is_empty() {
        return;
    }
    *n += 1;
    let (eye, target) = match *n {
        94..=105 => ([0.83, 1.88, 2.52], [0.08, 0.67, 1.55]),
        106..=130 => ([0., 1.43, 4.35], [0., 1.23, 1.37]),
        _ => return,
    };
    **camera = Transform::from_translation(eye.into()).looking_at(target.into(), Vec3::Y);
}
