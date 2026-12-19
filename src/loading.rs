//! Keep the scene rendering behind the overlay while Bevy compiles its materials.
use bevy::{
    asset::UntypedAssetLoadFailedEvent,
    prelude::*,
    render::{ExtractSchedule, MainWorld, RenderApp, render_resource::PipelineCache},
};

pub struct LoadingScreen;

#[derive(SystemSet, Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct Ready;

#[derive(Resource, Default)]
struct Warmup {
    idle: bool,
    frames: u8,
}

#[derive(Component)]
struct Overlay;

#[derive(Component)]
struct Indicator;

impl Plugin for LoadingScreen {
    fn build(&self, app: &mut App) {
        app.init_resource::<Warmup>()
            .add_systems(Startup, overlay)
            .add_systems(PreUpdate, poll.run_if(resource_exists::<Warmup>))
            .configure_sets(Update, Ready.run_if(not(resource_exists::<Warmup>)));
        app.sub_app_mut(RenderApp)
            .add_systems(ExtractSchedule, report);
    }
}

fn report(mut world: ResMut<MainWorld>, cache: Res<PipelineCache>) {
    if let Some(mut warmup) = world.get_resource_mut::<Warmup>() {
        warmup.idle = cache.waiting_pipelines().next().is_none();
    }
}

fn overlay(mut commands: Commands) {
    commands
        .spawn((
            Overlay,
            GlobalZIndex(100),
            Node {
                position_type: PositionType::Absolute,
                width: Val::Percent(100.),
                height: Val::Percent(100.),
                flex_direction: FlexDirection::Column,
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                row_gap: Val::Px(14.),
                ..default()
            },
            BackgroundColor(Color::srgb(0.034, 0.051, 0.079)),
        ))
        .with_children(|p| {
            p.spawn((
                Text::new("LEGACY  /  B4"),
                TextFont {
                    font_size: 26.,
                    ..default()
                },
                TextColor(Color::srgb(0.88, 0.93, 1.)),
            ));
            p.spawn((
                Node {
                    width: Val::Px(204.),
                    height: Val::Px(2.),
                    ..default()
                },
                BackgroundColor(Color::srgb(0.12, 0.18, 0.26)),
            ))
            .with_child((
                Indicator,
                Node {
                    width: Val::Percent(20.),
                    height: Val::Percent(100.),
                    ..default()
                },
                BackgroundColor(Color::srgb(0.44, 0.76, 1.)),
            ));
        });
}

fn poll(
    mut commands: Commands,
    mut warmup: ResMut<Warmup>,
    car: Single<(&SceneRoot, Option<&Children>)>,
    server: Res<AssetServer>,
    overlay: Single<Entity, With<Overlay>>,
    mut indicator: Single<&mut Node, With<Indicator>>,
    time: Res<Time<Real>>,
    mut failures: EventReader<UntypedAssetLoadFailedEvent>,
    mut exit: EventWriter<AppExit>,
) {
    indicator.left = Val::Percent(40. * (1. - (time.elapsed_secs() * 3.).cos()));
    let (scene, children) = *car;
    // A malformed GLB can fail on the base handle before its Scene0 exists.
    if let Some(failure) = failures.read().find(|f| {
        scene
            .0
            .path()
            .is_some_and(|path| path.path() == f.path.path())
    }) {
        error!("Cannot load {}: {}", failure.path, failure.error);
        exit.send(AppExit::error());
        return;
    }
    let Some((asset, _, dependencies)) = server.get_load_states(scene.id()) else {
        return;
    };
    if asset.is_failed() || dependencies.is_failed() {
        error!("Cannot load assets/car.glb or its dependencies");
        exit.send(AppExit::error());
        return;
    }
    // Pipelines for the GLB and the paint pass can arrive on separate frames.
    if children.is_some() && dependencies.is_loaded() && warmup.idle {
        warmup.frames += 1;
        if warmup.frames == 6 {
            commands.entity(*overlay).despawn_recursive();
            commands.remove_resource::<Warmup>();
        }
    } else {
        warmup.frames = 0;
    }
}
