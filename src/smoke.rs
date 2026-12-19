use crate::stand::Stand;
use bevy::{
    input::mouse::{MouseMotion, MouseScrollUnit, MouseWheel},
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

// Feed the regular Update systems after Bevy's input collection.
pub fn drive(
    hood: Res<crate::hood::Hood>,
    mut commands: Commands,
    mut step: Local<u32>,
    mut home: Local<Vec3>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    mut mouse: ResMut<ButtonInput<MouseButton>>,
    mut motion: EventWriter<MouseMotion>,
    mut wheel: EventWriter<MouseWheel>,
    window: Single<Entity, With<Window>>,
    camera: Single<&Transform, With<crate::camera::Orbit>>,
    stand: Single<(&Stand, &Transform)>,
    mut exit: EventWriter<AppExit>,
    vehicle: Query<&Children, With<SceneRoot>>,
    mut loading: Local<u32>,
) {
    if *step == 0 && vehicle.is_empty() {
        *loading += 1;
        assert!(*loading < 180, "Vehicle scene did not load");
        return;
    }
    *step += 1;
    assert!(!hood.open && hood.progress == 0., "camera drag opened hood");
    keys.release_all();
    mouse.release_all();
    let mut capture = |name: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/{name}.png")));
    };
    match *step {
        45 => {
            *home = camera.translation;
            assert!(!stand.0.spinning);
            capture("home");
        }
        47 | 60 => keys.press(KeyCode::Space),
        49..=56 => {
            if *step == 49 {
                assert!(stand.0.spinning && stand.1.rotation != Quat::IDENTITY);
            } else {
                assert!(!stand.0.spinning);
            }
            mouse.press(MouseButton::Left);
            motion.send(MouseMotion {
                delta: Vec2::X * (std::f32::consts::TAU / 8. / 0.006),
            });
        }
        57 => assert!(camera.translation.distance(*home) < 0.001),
        62 => {
            assert!(stand.0.spinning);
            mouse.press(MouseButton::Right);
            motion.send(MouseMotion {
                delta: Vec2::new(220., -45.),
            });
        }
        63 => {
            assert!(!stand.0.spinning && camera.translation.distance(*home) > 0.1);
            wheel.send(MouseWheel {
                unit: MouseScrollUnit::Line,
                x: 0.,
                y: 10.,
                window: *window,
            });
        }
        85 => {
            assert!(camera.translation.length() < home.length());
            capture("zoom");
        }
        87 => keys.press(KeyCode::KeyR),
        89 => {
            assert!(
                !stand.0.spinning
                    && stand.1.rotation == Quat::IDENTITY
                    && camera.translation.distance(*home) < 0.001
            );
            capture("reset");
        }
        98 => {
            info!("SMOKE PASSED");
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
