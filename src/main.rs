mod battery;
mod battery_check;
mod camera;
mod finish;
mod garage;
mod hood;
mod hood_check;
mod interaction;
mod lamps;
mod loading;
mod reflection;
mod review;
mod smoke;
mod stand;
mod studio;
mod surface;
mod vehicle;

use bevy::prelude::*;
use loading::Ready;

fn main() -> AppExit {
    let mut app = App::new();
    app.add_plugins(DefaultPlugins.set(WindowPlugin {
        primary_window: Some(Window {
            title: "Legacy  /  BL5     •     Garage".into(),
            resolution: (1280., 800.).into(),
            ..default()
        }),
        ..default()
    }))
    .add_plugins(loading::LoadingScreen)
    .add_plugins(reflection::ReflectionPlugin)
    .add_plugins(MaterialPlugin::<finish::Finish>::default())
    .add_systems(Update, finish::apply)
    .init_resource::<hood::Hood>()
    .init_resource::<battery::Service>()
    .init_resource::<lamps::Lights>()
    .init_resource::<studio::Ambience>()
    .add_systems(
        Update,
        (
            lamps::finishes,
            lamps::update.in_set(Ready),
            studio::dimmer.in_set(Ready),
            camera::photo.in_set(Ready),
        )
            .chain(),
    )
    .add_systems(Startup, battery::setup)
    .add_systems(PostStartup, studio::lighting)
    .add_systems(Startup, (garage::setup, camera::setup))
    .add_systems(
        Update,
        (
            hood::identify,
            battery::identify,
            interaction::click.in_set(Ready),
            camera::input.in_set(Ready),
            stand::rotate,
            hood::animate,
            battery::animate,
            camera::update,
        )
            .chain(),
    );
    if std::env::args().any(|a| a == "--smoke") {
        app.add_systems(
            Update,
            smoke::drive.in_set(Ready).before(interaction::click),
        );
    }
    if std::env::args().any(|a| a == "--review") {
        app.add_systems(Update, review::inspect.in_set(Ready).after(camera::update));
    }
    if std::env::args().any(|a| a == "--studio-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(
            Update,
            review::studio_shots
                .in_set(Ready)
                .after(camera::update)
                .before(lamps::update),
        );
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
            )
                .in_set(Ready),
        );
    }
    if std::env::args().any(|a| a == "--battery-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(
            Update,
            battery_check::run
                .in_set(Ready)
                .after(battery::identify)
                .before(interaction::click),
        );
    }
    app.run()
}
