mod battery;
mod battery_check;
mod camera;
mod garage;
mod hood;
mod hood_check;
mod interaction;
mod review;
mod smoke;
mod stand;
mod studio;
mod vehicle;

use bevy::prelude::*;

fn main() {
    let mut app = App::new();
    app.add_plugins(DefaultPlugins.set(WindowPlugin {
        primary_window: Some(Window {
            title: "Legacy  /  BL5     •     Garage".into(),
            resolution: (1280., 800.).into(),
            ..default()
        }),
        ..default()
    }))
    .init_resource::<hood::Hood>()
    .init_resource::<battery::Service>()
    .add_systems(Startup, battery::setup)
    .add_systems(PostStartup, studio::lighting)
    .add_systems(Startup, (garage::setup, camera::setup))
    .add_systems(
        Update,
        (
            hood::identify,
            battery::identify,
            interaction::click,
            camera::input,
            stand::rotate,
            hood::animate,
            battery::animate,
            camera::update,
        )
            .chain(),
    );
    if std::env::args().any(|a| a == "--smoke") {
        app.add_systems(Update, smoke::drive.before(interaction::click));
    }
    if std::env::args().any(|a| a == "--review") {
        app.add_systems(Update, review::inspect.after(camera::update));
    }
    if std::env::args().any(|a| a == "--hood-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(
            Update,
            (
                hood_check::run
                    .before(interaction::click)
                    .after(hood::identify),
                hood_check::view.after(camera::update),
            ),
        );
    }
    if std::env::args().any(|a| a == "--battery-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(
            Update,
            battery_check::run
                .after(battery::identify)
                .before(interaction::click),
        );
    }
    app.run();
}
