//! Procedural garage cues. Read actual component travel after animation.
use crate::{
    battery::Service,
    doors::Doors,
    engine::{Ignition, Inspection},
    hood::Hood,
    lamps::Lights,
};
use bevy::{audio::Volume, prelude::*};

#[derive(Resource)]
pub struct Bank {
    relay: Handle<AudioSource>,
    release: Handle<AudioSource>,
    door: Handle<AudioSource>,
    lid: Handle<AudioSource>,
    battery: Handle<AudioSource>,
    starter: Handle<AudioSource>,
    stop: Handle<AudioSource>,
}

#[derive(Component)]
pub struct Motor;

pub fn check(
    mut frame: Local<u32>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    motor: Query<&AudioSink, With<Motor>>,
    sounds: Res<Assets<AudioSource>>,
    bank: Res<Bank>,
    mut exit: EventWriter<AppExit>,
) {
    use KeyCode::*;
    *frame += 1;
    match *frame {
        15 => {
            for clip in [
                &bank.starter,
                &bank.stop,
                &bank.door,
                &bank.lid,
                &bank.battery,
                &bank.relay,
                &bank.release,
            ] {
                assert!(sounds.get(clip).is_some());
            }
            assert_eq!(motor.single().volume(), 0.);
            keys.press(KeyE);
        }
        16 | 70 => keys.release(KeyE),
        45 => {
            assert!(motor.single().volume() > 0.);
            keys.press(ArrowUp);
        }
        55 => {
            assert!(motor.single().speed() > 2.);
            keys.press(KeyS);
        }
        56 | 61 => keys.release(KeyS),
        60 => {
            assert_eq!(motor.single().volume(), 0.);
            keys.press(KeyS);
            keys.release(ArrowUp);
        }
        69 => {
            assert!(motor.single().volume() > 0.);
            keys.press(KeyE);
        }
        102 => {
            assert_eq!(motor.single().volume(), 0.);
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
#[derive(Component)]
pub struct Cue(bool);

#[derive(Default)]
pub struct Previous {
    muted: bool,
    travel: [f32; 6],
    battery: f32,
    lights: (bool, bool),
    ignition: Option<Ignition>,
}

pub fn setup(mut commands: Commands, assets: Res<AssetServer>) {
    commands.insert_resource(Bank {
        relay: assets.load("sounds/relay.wav"),
        release: assets.load("sounds/release.wav"),
        door: assets.load("sounds/door.wav"),
        lid: assets.load("sounds/lid.wav"),
        battery: assets.load("sounds/battery.wav"),
        starter: assets.load("sounds/starter.wav"),
        stop: assets.load("sounds/stop.wav"),
    });
    commands.spawn((
        Motor,
        AudioPlayer::new(assets.load("sounds/idle.wav")),
        PlaybackSettings::LOOP.with_volume(Volume::ZERO),
    ));
}

pub fn update(
    mut commands: Commands,
    mut prev: Local<Previous>,
    keys: Res<ButtonInput<KeyCode>>,
    bank: Res<Bank>,
    doors: Res<Doors>,
    hood: Res<Hood>,
    service: Res<Service>,
    lights: Res<Lights>,
    engine: Res<Inspection>,
    motor: Query<&AudioSink, With<Motor>>,
    cues: Query<(Entity, &Cue)>,
) {
    if keys.just_pressed(KeyCode::KeyS) {
        prev.muted = !prev.muted;
    }
    let ignition = engine.ignition;
    let muted = prev.muted;
    for (entity, cue) in &cues {
        if muted || (cue.0 && ignition != Ignition::Cranking) {
            commands.entity(entity).despawn();
        }
    }
    for sink in &motor {
        let rpm = engine.rpm;
        let running = matches!(ignition, Ignition::Idle | Ignition::Stopping);
        sink.set_speed((rpm / 780.).clamp(0.55, 3.8));
        sink.set_volume(if muted || !running {
            0.
        } else {
            (rpm / 680.).min(1.) * (0.14 + 0.12 * (rpm / 2800.).min(1.))
        });
    }
    let mut play = |clip: &Handle<AudioSource>, volume, speed| {
        if !muted {
            commands.spawn((
                Cue(clip == &bank.starter),
                AudioPlayer::new(clip.clone()),
                PlaybackSettings::DESPAWN
                    .with_volume(Volume::new(volume))
                    .with_speed(speed),
            ));
        }
    };
    let [a, b, c, d] = doors.progress;
    let travel = [a, b, c, d, hood.progress, doors.trunk.angle()];
    let mut opening = false;
    let mut closing = false;
    for (i, (&old, &now)) in prev.travel.iter().zip(&travel).enumerate() {
        let pitch = [1., 1.02, 1.08, 1.06, 0.87, 1.11][i];
        // Coalesce simultaneous releases on the all-doors shortcut.
        if old == 0. && now > 0. && !opening {
            play(&bank.release, 0.33, pitch);
            opening = true;
        }
        if old > 0. && now == 0. && !closing {
            play(if i < 4 { &bank.door } else { &bank.lid }, 0.58, pitch);
            closing = true;
        }
    }
    prev.travel = travel;
    if prev.battery == 0. && service.progress > 0. {
        play(&bank.release, 0.24, 1.32);
    } else if prev.battery != service.progress && (service.progress == 1. || service.progress == 0.)
    {
        play(
            &bank.battery,
            0.39,
            if service.progress == 0. { 1.1 } else { 0.9 },
        );
    }
    prev.battery = service.progress;
    let switches = (lights.enabled, lights.flashing);
    if prev.lights != switches {
        play(&bank.relay, 0.24, if lights.flashing { 1.15 } else { 0.94 });
    }
    prev.lights = switches;
    if prev.ignition != Some(ignition) {
        match ignition {
            Ignition::Cranking => play(&bank.starter, 0.31, 1.),
            Ignition::NoBattery => play(&bank.relay, 0.2, 0.74),
            Ignition::Stopping => play(&bank.stop, 0.29, 1.),
            _ => {}
        }
    }
    prev.ignition = Some(ignition);
}
