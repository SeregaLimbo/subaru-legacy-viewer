mod battery;
mod battery_check;
mod camera;
mod cockpit;
mod doors;
mod trunk;
mod lift;
mod engine;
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
mod sound;
mod specimen;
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
            resolution: (1280_f32, 800_f32).into(),
            ..default()
        }),
        ..default()
    }))
    .add_plugins(loading::LoadingScreen)
    .add_plugins(reflection::ReflectionPlugin)
    .add_plugins(MaterialPlugin::<finish::Finish>::default())
    .add_systems(Update, finish::apply)
    .init_resource::<cockpit::Cabin>()
    .init_resource::<doors::Doors>()
    .init_resource::<hood::Hood>()
    .init_resource::<engine::Inspection>()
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
    .add_systems(Startup, sound::setup)
    .add_systems(PostUpdate, sound::update)
    .add_systems(PostStartup, studio::lighting)
    .add_systems(Startup, (garage::setup, camera::setup))
    .add_systems(
        Update,
        (
            doors::identify,
            hood::identify,
            engine::identify,
            engine::input.in_set(Ready),
            cockpit::identify,
            cockpit::find_panes,
            cockpit::windows,
            engine::animate,
            specimen::select.in_set(Ready),
            specimen::layout.in_set(Ready),
            battery::identify,
            interaction::click.in_set(Ready),
            doors::animate,
            camera::input.in_set(Ready),
            stand::rotate,
            hood::animate,
            hood::illuminate,
            battery::animate,
            cockpit::update,
            camera::update,
        )
            .chain(),
    );
    if std::env::args().any(|a| a == "--sound-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(Update, sound::check.in_set(Ready).before(engine::input));
    }
    if std::env::args().any(|a| a == "--smoke") {
        app.add_systems(
            Update,
            smoke::drive.in_set(Ready).before(interaction::click),
        );
    }
    if std::env::args().any(|a| a == "--engine-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(Update,engine::check.in_set(Ready).before(engine::input));
    }
    if std::env::args().any(|a| a == "--review") {
        app.add_systems(Update, review::inspect.in_set(Ready).after(camera::update));
    }
    if std::env::args().any(|a| a == "--panel-check") {
        app.add_systems(Update, review::panel_shots.in_set(Ready).after(camera::update));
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
                    .before(camera::photo)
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
    if std::env::args().any(|a| a == "--cabin-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(Update,cockpit::check.in_set(Ready).before(interaction::click).before(camera::photo));
    }
    if std::env::args().any(|a| a == "--door-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.init_resource::<doors::Check>().add_systems(Update, (
            doors::check.in_set(Ready).before(interaction::click).before(camera::photo),
            doors::view.after(camera::update),
        ));
    }
    app.add_systems(Update,(trunk::identify,trunk::animate).chain().after(doors::animate).before(camera::input));
    if std::env::args().any(|a| a == "--trunk-check") {
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.init_resource::<trunk::Check>().add_systems(Update, (
            trunk::check.in_set(Ready).before(interaction::click).before(camera::photo),
            trunk::view.after(camera::update),
        ));
    }
    app.init_resource::<lift::Lift>().add_systems(Update,lift::view.after(camera::update));
    if std::env::args().any(|a| a=="--lift-check"){
        app.insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            std::time::Duration::from_secs_f32(1. / 24.),
        ));
        app.add_systems(Update,lift::check.in_set(Ready).before(camera::photo).before(engine::input));
    }
    app.run()
}
