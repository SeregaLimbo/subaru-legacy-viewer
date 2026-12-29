use crate::{
    battery::{Part, Service},
    hood::Hood,
};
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
    camera: Single<(&Camera, &GlobalTransform), With<crate::camera::Orbit>>,
    mut hood: ResMut<Hood>,
    parts: Query<(&Part, &GlobalTransform)>,
    state: Res<Service>,
    mut exit: EventWriter<AppExit>,
) {
    if parts.is_empty() {
        return;
    }
    *step += 1;
    let n = *step;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/{label}.png")));
    };
    let point = |part: Part, z: f32| {
        let (_, tr) = parts.iter().find(|(kind, _)| **kind == part).unwrap();
        camera
            .0
            .world_to_viewport(camera.1, tr.transform_point(Vec3::new(0.56, -1.93, z)))
            .unwrap()
    };
    match n {
        1 => hood.open = true,
        31 | 140 => keys.press(KeyCode::KeyF),
        32 | 141 => keys.release(KeyCode::KeyF),
        37..=42 | 144..=148 | 196..=201 => {
            window.set_cursor_position(Some(point(Part::Battery, 0.76)));
            if n == 40 {
                assert!(state.hover == Some(Part::Battery));
                shot("battery-hover");
            }
            if n == 199 {
                assert!(state.hover == Some(Part::Battery));
                shot("battery-out");
            }
            if matches!(n, 41 | 147 | 200) {
                mouse.press(MouseButton::Left);
            }
            if matches!(n, 42 | 148 | 201) {
                mouse.release(MouseButton::Left);
            }
        }
        50 => {
            assert!(state.removed && state.moving());
            shot("battery-vertical");
        }
        59 => {
            assert!(state.removed && state.moving());
            shot("battery-lift");
        }
        80 => {
            assert!(state.removed && !state.moving());
            window.set_cursor_position(Some(Vec2::splat(20.)));
        }
        83 => shot("battery-empty"),
        86..=91 => {
            window.set_cursor_position(Some(point(Part::Tray, 0.62)));
            if n == 89 {
                assert!(state.hover == Some(Part::Tray));
                shot("battery-tray");
            }
            if n == 90 {
                mouse.press(MouseButton::Left);
            }
            if n == 91 {
                mouse.release(MouseButton::Left);
            }
        }
        130 => {
            assert!(!state.removed && !state.moving());
            shot("battery-installed");
        }
        190 => keys.press(KeyCode::KeyR),
        191 => keys.release(KeyCode::KeyR),
        240 => {
            assert!(!state.removed && !state.moving());
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
