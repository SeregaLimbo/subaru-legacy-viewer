//! Slow mechanical inspection, independent of the turntable and garage lights.
use bevy::prelude::*;
use std::f32::consts::{PI, TAU};

#[derive(Resource)]
pub struct Inspection {
    pub active: bool,
    pub layer: u8,
    pub sample: u8,
    pub angle: f32,
    pub playing: bool,
    pub open_shell: bool,
    pub ignition: Ignition,
    pub rpm: f32,
    pub elapsed: f32,
    pub drive: f32,
    fan_angle: f32,
    fan_speed: f32,
    heat: f32,
    cooling: bool,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Ignition {
    Stopped,
    Cranking,
    Idle,
    Stopping,
    NoBattery,
}

impl Default for Inspection {
    fn default() -> Self {
        Self {
            active: false,
            layer: 3,
            sample: 0,
            angle: 0.,
            playing: false,
            open_shell: false,
            ignition: Ignition::Stopped,
            rpm: 0.,
            elapsed: 0.,
            drive: 0.,
            fan_angle: 0.,
            fan_speed: 0.,
            heat: 0.,
            cooling: false,
        }
    }
}

#[derive(Component)]
pub struct Legend;

#[derive(Clone, Copy, Component, Debug)]
pub enum Mechanism {
    Core,
    Module(u8, Vec3, Quat),
    Shell,
    Dressing,
    Alternator,
    Turbo,
    Starter,
    Radiator,
    Fan,
    Throttle,
    Bendix,
    Pulley(f32),
    Body,
    Unibody,
    Chassis,
    Assembly,
    Case,
    Lid,
    Gear,
    Top,
    Crank,
    Piston(usize),
    Rod(usize),
    Cam,
    Idler,
    Valve(f32),
    Spring(f32),
}

fn parse(name: &str) -> Option<Mechanism> {
    use Mechanism::*;
    let mut fields = name.split('.');
    match fields.next()? {
        "BL5" if name == "BL5.Gear" => return Some(Chassis),
        "BL5" if name == "BL5.Body" => return Some(Body),
        "BL5" if name == "BL5.Unibody" => return Some(Unibody),
        "EJ" => (),
        _ => return None,
    }
    let kind = fields.next()?;
    let cylinder = || {
        fields
            .clone()
            .next()?
            .parse::<usize>()
            .ok()?
            .checked_sub(1)
            .filter(|i| *i < 4)
    };
    Some(match kind {
        "Assembly" => Assembly,
        "Core" => Core,
        "Dressing" => Dressing,
        "Shell" => Shell,
        "AltRotor" => Alternator,
        "TurboRotor" => Turbo,
        "StarterRotor" => Starter,
        "Radiator" => Radiator,
        "Fan" => Fan,
        "ThrottlePlate" => Throttle,
        "Bendix" => Bendix,
        "Pulley" => Pulley(
            89. / match fields.next()? {
                "Crank" => 89.,
                "Pump" => 52.,
                "AC" => 64.,
                "Alternator" => 42.,
                _ => return None,
            },
        ),
        "Case" => Case,
        "Lid" => Lid,
        "Timing" => Gear,
        "Top" => Top,
        "Crank" => Crank,
        "Piston" => Piston(cylinder()?),
        "Rod" => Rod(cylinder()?),
        "Cam" => Cam,
        "Idler" => Idler,
        "Spring" | "Valve" => {
            let tdc = [0., 2. * PI, PI, 3. * PI][cylinder()?];
            let peak = tdc
                + match fields.nth(1)? {
                    "Intake" => 470_f32.to_radians(),
                    "Exhaust" => 250_f32.to_radians(),
                    _ => return None,
                };
            if kind == "Spring" {
                Spring(peak)
            } else {
                Valve(peak)
            }
        }
        _ => return None,
    })
}

pub fn identify(
    mut commands: Commands,
    nodes: Query<(Entity, &Name, &Transform), (Added<Name>, Without<Mesh3d>)>,
) {
    for (entity, name, t) in &nodes {
        let module = match name.as_str() {
            "EJ.Module.Turbo" => Some(5),
            "EJ.Module.Alternator" => Some(6),
            "EJ.Module.Flywheel" => Some(7),
            "EJ.Module.Starter" => Some(8),
            _ => None,
        };
        if let Some(i) = module {
            commands
                .entity(entity)
                .insert(Mechanism::Module(i, t.translation, t.rotation));
        } else if let Some(part) = parse(name.as_str()) {
            commands.entity(entity).insert(part);
        }
    }
}

impl Inspection {
    fn advance(&mut self, delta: f32) {
        self.drive += delta;
        self.angle = (self.angle + delta).rem_euclid(2. * TAU);
    }

    fn ignition_step(&mut self, dt: f32, toggle: bool, battery: bool, throttle: bool) {
        use Ignition::*;
        if toggle {
            self.ignition = match self.ignition {
                Idle | Cranking => Stopping,
                _ if battery => Cranking,
                _ => NoBattery,
            };
            self.elapsed = 0.;
        }
        self.elapsed += dt;
        if !battery && matches!(self.ignition, Idle | Cranking) {
            self.ignition = Stopping;
            self.elapsed = 0.;
        }
        if self.ignition == Cranking && self.elapsed > 0.85 {
            self.ignition = Idle;
            self.elapsed = 0.;
        }
        let target = match self.ignition {
            Cranking => {
                if self.elapsed < 0.13 {
                    0.
                } else {
                    195. + 18. * (self.elapsed * 26.).sin()
                }
            }
            Idle if throttle => 2800.,
            Idle => 780. + 550. * (-self.elapsed * 1.6).exp() + 13. * (self.elapsed * 3.).sin(),
            _ => 0.,
        };
        let old = self.rpm;
        self.rpm += (target - self.rpm) * (1. - (-dt * 8.).exp());
        if self.ignition == Stopping && self.rpm < 2.
            || self.ignition == NoBattery && (self.elapsed > 2. || battery)
        {
            self.ignition = Stopped;
            self.rpm = 0.;
        }
        self.advance((old + self.rpm) * 0.5 * dt * TAU / 60.);
        // Accelerated warm-up for a visual demonstration, not a temperature gauge.
        let running = self.ignition == Idle;
        if running {
            self.heat = (self.heat
                + dt * (0.045 + self.rpm / 50000. - if self.cooling { 0.17 } else { 0. }))
            .clamp(0., 1.);
        } else {
            self.heat = (self.heat - dt * 0.06).max(0.);
        }
        self.cooling = running && (self.heat >= 0.95 || self.cooling && self.heat > 0.42);
        let goal = if self.cooling { 79. } else { 0. };
        self.fan_speed += (goal - self.fan_speed) * (1. - (-dt * 5.).exp());
        self.fan_angle = (self.fan_angle + self.fan_speed * dt).rem_euclid(TAU);
    }
}

pub fn input(
    keys: Res<ButtonInput<KeyCode>>,
    time: Res<Time>,
    battery: Res<crate::battery::Service>,
    mut state: ResMut<Inspection>,
) {
    if keys.just_pressed(KeyCode::KeyM) {
        state.active = !state.active;
        state.playing = false;
        state.ignition = Ignition::Stopped;
        state.rpm = 0.;
        state.fan_speed = 0.;
        state.cooling = false;
    }
    if !state.active {
        let toggle = keys.just_pressed(KeyCode::KeyE);
        if toggle
            || state.ignition != Ignition::Stopped
            || state.fan_speed > 0.05
            || state.heat > 0.
        {
            state.ignition_step(
                time.delta_secs(),
                toggle,
                !battery.removed && !battery.moving(),
                keys.pressed(KeyCode::ArrowUp),
            );
        }
        return;
    }
    for (i, key) in [
        KeyCode::Digit1,
        KeyCode::Digit2,
        KeyCode::Digit3,
        KeyCode::Digit4,
        KeyCode::Digit5,
        KeyCode::Digit6,
        KeyCode::Digit7,
        KeyCode::Digit8,
        KeyCode::Digit9,
        KeyCode::Digit0,
    ]
    .iter()
    .enumerate()
    {
        if keys.just_pressed(*key) {
            state.layer = i as u8 + 1;
            state.open_shell = false;
        }
    }
    if keys.just_pressed(KeyCode::KeyX) {
        state.open_shell = !state.open_shell;
    }
    if state.layer == 10 {
        if keys.just_pressed(KeyCode::Tab) {
            state.sample = (state.sample + 1) % crate::specimen::TITLES.len() as u8;
        }
        if state.playing {
            state.playing = false;
        }
        return;
    }
    if keys.just_pressed(KeyCode::KeyE) {
        state.playing = !state.playing;
    }
    let step = i32::from(keys.just_pressed(KeyCode::ArrowRight))
        - i32::from(keys.just_pressed(KeyCode::ArrowLeft));
    if step != 0 {
        state.playing = false;
        state.advance((step as f32) * 5_f32.to_radians());
    } else if state.playing {
        state.advance(time.delta_secs() * PI * 0.5);
    }
}

// Millimetres in the Sculta assembly. Piston pin and crank pin are rigidly
// linked. Derive position and rod inclination from the same crank angle.
fn slider(i: usize, angle: f32) -> (f32, f32, f32, f32) {
    let sign = if i % 2 == 0 { -1.0 } else { 1.0 };
    let (sin, cos) = (angle + if i == 0 || i == 3 { PI } else { 0. }).sin_cos();
    let x = 37.5 * cos;
    let z = -37.5 * sin;
    let reach = sign * (130.5_f32.powi(2) - z * z).sqrt();
    (x, z, x + reach, z.atan2(reach))
}

fn lift(phase: f32) -> f32 {
    // Support function of the exact 56 sample lobe from tools/ej_parts.py.
    (0..56)
        .map(|i| {
            let t = i as f32 * TAU / 56.;
            (16. + 8.5 * t.cos().max(0.).powi(3)) * (t + phase).cos() - 16.
        })
        .fold(0., f32::max)
}

pub fn animate(
    underview:Res<crate::lift::Lift>,
    cabin:Res<crate::cockpit::Cabin>,
    state: Res<Inspection>,
    mut parts: Query<(&Mechanism, &mut Transform, &mut Visibility)>,
    mut labels: Query<&mut Text, With<Legend>>,
    mut count: Local<usize>,
) {
    if !underview.is_changed() && !cabin.is_changed() && !state.is_changed() && *count == parts.iter().len() {
        return;
    }
    *count = parts.iter().len();
    use Mechanism::*;
    let angle = state.angle;
    let layer = if state.active { state.layer } else { 1 };
    for (part, mut t, mut vis) in &mut parts {
        let visible = match *part {
            Body => !state.active && !underview.bare && !underview.shell,
            Unibody => !state.active && !underview.bare,
            Chassis => !state.active && !underview.shell,
            Assembly => {
                if state.active {
                    let size =
                        [1.62, 2.1, 2.35, 3.8, 7.0, 7.6, 5.0, 6.8, 1., 1.][(layer - 1) as usize];
                    t.translation = Vec3::new(0., 0.04, if layer == 1 { 0.72 } else { 0.93 });
                    t.scale = Vec3::splat(size / 900.);
                } else {
                    t.translation = Vec3::new(0., -1.69, 0.497);
                    let shake = (state.rpm / 155.).min(1.)
                        * if state.ignition == Ignition::Cranking {
                            0.0028
                        } else {
                            0.00072
                        };
                    t.translation.z += shake * (angle * 2.).sin();
                    t.translation.x += shake * 0.35 * angle.cos();
                    t.scale = Vec3::splat(1. / 900.);
                }
                layer < 9 && !underview.shell
            }
            Radiator => {
                if layer == 9 {
                    t.translation = Vec3::new(0., 0.04, 0.93);
                    t.rotation = Quat::from_rotation_z(PI);
                    t.scale = Vec3::splat(2.35 / 900.);
                } else {
                    t.translation = Vec3::new(0., -2.208, 0.49);
                    t.rotation = Quat::IDENTITY;
                    t.scale = Vec3::splat(1. / 900.);
                }
                (layer == 9 || !state.active) && !underview.shell
            }
            Fan => {
                t.rotation = Quat::from_rotation_z(if layer == 9 {
                    state.drive * 2.
                } else {
                    state.fan_angle
                });
                true
            }
            Core => layer <= 4,
            Throttle => {
                let open = ((state.rpm - 760.) / 2050.).clamp(0., 1.);
                t.rotation = Quat::from_rotation_x(0.07 + open * 1.22);
                true
            }
            Dressing => layer == 1,
            Module(id, pos, rot) => {
                t.translation = if layer == id { Vec3::ZERO } else { pos };
                t.rotation = if layer == id {
                    Quat::from_rotation_x(PI / 2.)
                } else {
                    rot
                };
                if id == 7 {
                    t.rotation *= Quat::from_rotation_z(angle);
                }
                layer == id || layer == 1 || (id == 7 && layer < 4)
            }
            Shell => !(state.active && state.open_shell),
            Alternator => {
                t.rotation = Quat::from_rotation_z(-state.drive * 89. / 42.);
                true
            }
            Turbo => {
                t.rotation = Quat::from_rotation_z(state.drive * 2.);
                true
            }
            Pulley(ratio) => {
                t.rotation =
                    Quat::from_rotation_x(PI / 2.) * Quat::from_rotation_z(-state.drive * ratio);
                true
            }
            Starter => {
                if layer == 8 || state.ignition == Ignition::Cranking {
                    t.rotation =
                        Quat::from_rotation_z(state.drive * if layer == 8 { 1. } else { 12. });
                }
                true
            }
            Bendix => {
                t.translation.z = 90.
                    + 17.
                        * if state.ignition == Ignition::Cranking {
                            (state.elapsed / 0.12).min(1.)
                        } else if layer == 8 && state.playing {
                            1.
                        } else {
                            0.
                        };
                true
            }
            Case => layer <= 2,
            Lid => layer == 1,
            Gear => layer <= 2,
            Top => layer < 4,
            Crank => {
                t.rotation = Quat::from_rotation_y(angle);
                true
            }
            Cam => {
                t.rotation = Quat::from_rotation_y(angle / 2.);
                true
            }
            Idler => {
                t.rotation = Quat::from_rotation_z(state.drive * 22.5 / 27.);
                true
            }
            Piston(i) => {
                t.translation.x = slider(i, angle).2;
                true
            }
            Rod(i) => {
                let (x, z, _, a) = slider(i, angle);
                t.translation.x = x;
                t.translation.z = z;
                t.rotation = Quat::from_rotation_y(a);
                true
            }
            Valve(peak) => {
                t.translation.z = -lift((angle - peak) / 2.);
                true
            }
            Spring(peak) => {
                t.scale.z = 1. - lift((angle - peak) / 2.) / 34.;
                true
            }
        };
        *vis = if visible {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
    }
    for mut text in &mut labels {
        text.0 = if underview.active && !state.active {crate::lift::HELP.to_string()} else if state.active && state.layer == 10 {
            format!(
                "BL5    /    {}    /    {} of {}\nTab Next part    X {}    1-9 Assemblies    M Car",
                crate::specimen::TITLES[state.sample as usize],
                state.sample + 1,
                crate::specimen::TITLES.len(),
                if state.open_shell {
                    "Assemble"
                } else {
                    "Explode"
                }
            )
        } else if state.active {
            format!(
                "EJ20    /    {}    /    {:03} deg    /    {}\n1 Assembly    2 Timing    3 Internals    4 Crank train    0 Parts\n5 Turbo    6 Alternator    7 Clutch    8 Starter    9 Cooling\nE Play / pause    Arrows Step    {}R Reset view    M Car",
                [
                    "ASSEMBLY",
                    "TIMING",
                    "INTERNALS",
                    "CRANK TRAIN",
                    "TURBO",
                    "ALTERNATOR",
                    "CLUTCH",
                    "STARTER",
                    "COOLING"
                ][(layer - 1) as usize],
                angle.to_degrees() as u32,
                if state.playing { "15 rpm" } else { "Paused" },
                if (2..=4).contains(&layer) {
                    ""
                } else {
                    "X Cover    "
                }
            )
        } else if cabin.active && state.ignition != Ignition::NoBattery {cabin.label(state.rpm)
        } else if state.ignition == Ignition::NoBattery {
            "Battery disconnected    /    Reinstall battery to start".to_string()
        } else if state.ignition != Ignition::Stopped {
            format!(
                "EJ20    /    {:04} rpm    /    E Stop    Up Rev\n{}",
                state.rpm.round() as u32,
                crate::camera::HELP
            )
        } else {
            crate::camera::HELP.to_string()
        };
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ignition_interlock() {
        let mut state = Inspection::default();
        state.ignition_step(0.01, true, false, false);
        assert_eq!(state.ignition, Ignition::NoBattery);
        assert_eq!(state.rpm, 0.);
        for i in 0..400 {
            state.ignition_step(0.01, i == 0, true, false);
        }
        assert_eq!(state.ignition, Ignition::Idle);
        assert!((740.0..830.).contains(&state.rpm));
        for _ in 0..100 {
            state.ignition_step(0.01, false, true, true);
        }
        assert!(state.rpm > 2700.);
        for _ in 0..150 {
            state.ignition_step(0.01, false, false, false);
        }
        assert_eq!(state.ignition, Ignition::Stopped);
        assert_eq!(state.rpm, 0.);
    }
    #[test]
    fn fan_cycles_after_warmup() {
        let mut state = Inspection::default();
        for i in 0..1800 {
            state.ignition_step(0.01, i == 0, true, false);
        }
        assert!(state.cooling && state.fan_speed > 60.);
        for _ in 0..500 {
            state.ignition_step(0.01, false, true, false);
        }
        assert!(!state.cooling && state.fan_speed < 10.);
    }
    #[test]
    fn full_cycle() {
        for i in 0..4 {
            let mut limits = (f32::MAX, f32::MIN);
            for degree in 0..=720 {
                let (x, z, p, a) = slider(i, (degree as f32).to_radians());
                assert!((x + 130.5 * a.cos() - p).abs() < 0.0001);
                assert!((z - 130.5 * a.sin()).abs() < 0.0001);
                limits = (limits.0.min(p), limits.1.max(p));
            }
            assert!((limits.1 - limits.0 - 75.).abs() < 0.0001);
        }
        assert_eq!(lift(0.), 8.5);
        assert!(lift(PI) < 0.001);
        assert!(matches!(
            parse("EJ.Spring.3.Exhaust.0"),
            Some(Mechanism::Spring(_))
        ));
        assert!(parse("EJ.Rod.0").is_none());
    }
}

pub fn check(
    mut commands: Commands,
    mut step: Local<u32>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    parts: Query<(&Mechanism, &Transform, &Visibility)>,
    state: Res<Inspection>,
    mut exit: EventWriter<AppExit>,
) {
    use Mechanism::*;
    use bevy::render::view::screenshot::{Screenshot, save_to_disk};
    *step += 1;
    keys.release_all();
    let mut snap = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/ej-{label}.png")));
    };
    match *step {
        10 => {
            assert_eq!(
                parts
                    .iter()
                    .filter(|(p, _, _)| matches!(p, Piston(_)))
                    .count(),
                4
            );
            assert_eq!(
                parts
                    .iter()
                    .filter(|(p, _, _)| matches!(p, Valve(_)))
                    .count(),
                16
            );
            keys.press(KeyCode::KeyM);
        }
        24 => {
            assert!(state.active);
            snap("internals");
            keys.press(KeyCode::KeyE);
        }
        35 => {
            assert!(state.playing && state.angle > 0.);
            keys.press(KeyCode::ArrowRight);
        }
        37 => {
            assert!(!state.playing);
            keys.press(KeyCode::Digit4);
        }
        46 => {
            assert!(
                parts
                    .iter()
                    .any(|(p, _, v)| matches!(p, Top) && *v == Visibility::Hidden)
            );
            snap("crank");
        }
        50 => keys.press(KeyCode::Digit2),
        60 => snap("cams"),
        65 => keys.press(KeyCode::Digit1),
        76 => snap("complete"),
        81 => keys.press(KeyCode::Digit5),
        88 => snap("turbo"),
        91 | 111 | 131 => keys.press(KeyCode::KeyX),
        97 => snap("impeller"),
        101 => keys.press(KeyCode::Digit6),
        108 => snap("alternator"),
        117 => snap("stator"),
        121 => keys.press(KeyCode::Digit7),
        128 => snap("clutch"),
        137 => snap("disc"),
        142 => keys.press(KeyCode::Digit8),
        149 => snap("starter"),
        152 => keys.press(KeyCode::KeyX),
        159 => snap("armature"),
        163 => keys.press(KeyCode::Digit9),
        171 => snap("cooling"),
        175 => keys.press(KeyCode::KeyX),
        181 => snap("fans"),
        186 => keys.press(KeyCode::Digit0),
        192 => snap("piston"),
        195 => keys.press(KeyCode::KeyX),
        211 => snap("rings"),
        215 | 226 | 237 | 249 | 260 | 271 | 282 => keys.press(KeyCode::Tab),
        222 => snap("valve"),
        233 => snap("plug"),
        244 => snap("rod"),
        256 => snap("injector"),
        267 => snap("coil"),
        278 => snap("throttle"),
        289 => snap("filter"),
        294 => keys.press(KeyCode::Tab),
        303 => snap("brake"),
        308 => keys.press(KeyCode::KeyX),
        324 => snap("brake-assembled"),
        330 => keys.press(KeyCode::Tab),
        334 => keys.press(KeyCode::KeyX),
        356 => snap("bearing"),
        363 => keys.press(KeyCode::KeyM),
        366 => keys.press(KeyCode::KeyE),
        396 => {
            assert!(!state.active);
            assert!(state.rpm > 0.);
            assert!(
                parts.iter().any(
                    |(p, t, _)| matches!(p, Assembly) && (t.translation.y + 1.69).abs() < 0.001
                )
            );
            info!("ENGINE CHECK PASSED");
            exit.send(AppExit::Success);
        }
        _ => (),
    }
}
