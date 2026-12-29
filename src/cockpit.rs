use crate::engine::Inspection;
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

#[derive(Resource, Default)]
pub struct Cabin {
    pub active: bool,
    view: usize,
    offset: Vec2,
    zoom: f32,
    station: usize,
    climate: usize,
    muted: bool,
    heater: bool,
    map: bool,
    latched: bool,
    locked: bool,
    seat: f32,
    seat_goal: f32,
    flash: bool,
    windows: [bool; 4],
}
const VIEWS: [([f32; 3], [f32; 3], f32); 8] = [
    ([-410., 73., 1190.], [-342., -646., 889.], 1.13),
    ([-443., -276., 1060.], [-443., -754., 967.], 0.57),
    ([-92., -103., 1020.], [0., -603., 817.], 1.10),
    ([198., -485., 1074.], [-468., 106., 815.], 1.21),
    ([-468., -467., 510.], [-492., -792., 316.], 1.18),
    ([-333., -28., 973.], [0., -330., 587.], 1.08),
    ([-429., -62., 1022.], [-839., -382., 752.], 1.04),
    ([0., 725., 1232.], [0., -573., 791.], 1.03),
];
impl Cabin {
    pub fn input(&mut self, keys: &ButtonInput<KeyCode>, motion: Vec2, wheel: f32, drag: bool) {
        if keys.just_pressed(KeyCode::KeyC) {
            self.active = !self.active;
            self.zoom = 1.;
            self.offset = Vec2::ZERO;
        }
        if keys.just_pressed(KeyCode::KeyF)
            || keys.just_pressed(KeyCode::KeyR)
            || keys.just_pressed(KeyCode::KeyM)
        {
            self.active = false;
        }
        if !self.active {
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
        ]
        .iter()
        .enumerate()
        {
            if keys.just_pressed(*key) {
                self.view = i;
                self.zoom = 1.;
                self.offset = Vec2::ZERO;
            }
        }
        if keys.just_pressed(KeyCode::Tab) {
            self.view = (self.view + 1) % VIEWS.len();
            self.zoom = 1.;
            self.offset = Vec2::ZERO;
        }
        if drag {
            self.offset += motion * self.zoom * 0.003;
        }
        self.zoom = (self.zoom * (-wheel * 0.12).exp()).clamp(0.35, 1.32);
        for (key, cmd) in [
            (KeyCode::KeyT, "Tune"),
            (KeyCode::KeyV, "Power"),
            (KeyCode::KeyG, "Climate"),
            (KeyCode::KeyJ, "Heat"),
            (KeyCode::KeyP, "Map"),
            (KeyCode::KeyK, "Belt"),
            (KeyCode::KeyW, "Window0"),
            (KeyCode::KeyA, "Hazard"),
            (KeyCode::BracketLeft, "Forward"),
            (KeyCode::BracketRight, "Back"),
        ] {
            if keys.just_pressed(key) {
                self.press(cmd);
            }
        }
    }
    pub fn press(&mut self, cmd: &str) {
        match cmd {
            "Preset1" | "Preset2" | "Preset3" | "Preset4" | "Preset5" | "Preset6" => {
                self.station = cmd.as_bytes()[6] as usize - '1' as usize;
                self.muted = false;
            }
            "Tune" => {
                self.station = (self.station + 1) % 6;
                self.muted = false;
            }
            "Power" => self.muted = !self.muted,
            "Climate" => self.climate = (self.climate + 1) % 4,
            "Heat" => self.heater = !self.heater,
            "Map" => self.map = !self.map,
            "Belt" => self.latched = !self.latched,
            "Lock" => self.locked = !self.locked,
            "Hazard" => self.flash = !self.flash,
            "Forward" => self.seat_goal = (self.seat_goal - 0.027).max(-0.081),
            "Back" => self.seat_goal = (self.seat_goal + 0.027).min(0.081),
            "Window0" | "Window1" | "Window2" | "Window3" => {
                let i = (cmd.as_bytes()[6] - b'0') as usize;
                if !self.locked || i == 0 {
                    self.windows[i] = !self.windows[i];
                }
            }
            _ => {}
        }
    }
    pub fn view(&self, base: Quat, projection: &mut Projection) -> Transform {
        let (mut eye, target, fov) = VIEWS[self.view];
        if self.view == 0 {
            eye[1] += self.seat * 1000.;
        }
        let pos = |[x, y, z]: [f32; 3]| {
            base * Vec3::new(x * 0.0009, z * 0.0009 + 0.02286, 0.036 - y * 0.0009)
        };
        if let Projection::Perspective(lens) = projection {
            lens.fov = fov * self.zoom;
            lens.near = 0.009;
        }
        let mut t = Transform::from_translation(pos(eye)).looking_at(pos(target), Vec3::Y);
        t.rotation = Quat::from_rotation_y(-self.offset.x)
            * t.rotation
            * Quat::from_rotation_x(-self.offset.y);
        t
    }
    pub fn blink(&self, time: &Time) -> bool {
        self.flash && time.elapsed_secs() % 0.72 < 0.36
    }
    pub fn label(&self, rpm: f32) -> String {
        format!(
            "BL5   /   {}   /   {:.0} rpm     C Outside    Tab Next    Drag Look    Wheel Zoom\n1 Driver   2 Dials   3 Audio   4 Seats   5 Pedals   6 Shifter   7 Door   8 Cabin\nE Ignition   T Tune   V Audio   G Climate   J Seat heat   P Display   K Belt   W Window   H Hide\n[ ] Seat position    A Hazards    F1-F4 Doors    O All doors",
            [
                "DRIVER",
                "INSTRUMENTS",
                "CENTER STACK",
                "SEATS",
                "PEDALS",
                "5MT",
                "DOOR",
                "INTERIOR"
            ][self.view],
            rpm
        )
    }
}
#[derive(Component)]
pub struct Lamp;
pub fn lights(p: &mut ChildBuilder) {
    for (x, y, z) in [(-0.15, 1.21, 0.05), (0.15, 0.87, 0.43), (-0.45, 0.52, 0.55)] {
        p.spawn((
            Lamp,
            PointLight {
                intensity: 0.,
                range: 1.55,
                radius: 0.22,
                color: Color::srgb(1., 0.96, 0.9),
                ..default()
            },
            Transform::from_xyz(x, y, z),
        ));
    }
}
#[derive(Component)]
pub struct Display;
#[derive(Component)]
pub struct Seat;
pub fn identify(
    mut commands: Commands,
    items: Query<(Entity, &Name), (Added<Name>, Without<Mesh3d>)>,
) {
    for (e, n) in &items {
        if n.starts_with("Seat/")
            || matches!(
                n.as_str(),
                "Control/Belt" | "Control/Forward" | "Control/Back"
            )
        {
            commands.entity(e).insert(Seat);
        }
        if n.starts_with("Display/") {
            commands.entity(e).insert(Display);
        }
    }
}
pub fn update(
    mut state: ResMut<Cabin>,
    time: Res<Time>,
    mut seats: Query<&mut Transform, (With<Seat>, Without<Display>, Without<Lamp>)>,
    engine: Res<Inspection>,
    mut lamps: Query<(&Transform, &mut PointLight), With<Lamp>>,
    mut items: Query<(&Name, &mut Transform, &mut Visibility), (With<Display>, Without<Lamp>)>,
) {
    if state.seat != state.seat_goal {
        let step = time.delta_secs() * 0.094;
        let delta = state.seat_goal - state.seat;
        state.seat += delta.clamp(-step, step);
        for mut t in &mut seats {
            t.translation.y = state.seat;
        }
    }
    for (t, mut lamp) in &mut lamps {
        lamp.intensity = if !state.active {
            0.
        } else if t.translation.y < 0.6 {
            178.
        } else {
            1190.
        };
    }
    for (n, mut t, mut vis) in &mut items {
        let name = &n.as_str()[8..];
        let on = match name {
            "Hazard" => state.blink(&time),
            "Belt" => {
                t.translation.y = state.seat;
                state.latched
            }
            "Parked" | "Warning" => !state.latched,
            "Lock" => state.locked,
            "Ignition" => engine.rpm > 10.,
            "RPM" => {
                t.rotation = Quat::from_rotation_y((engine.rpm * -0.03).to_radians());
                true
            }
            "Heat" => state.heater,
            "Map" => !state.map,
            "Info" => state.map,
            "Off" => state.muted,
            s if s.starts_with("FM") => !state.muted && s[2..].parse() == Ok(state.station),
            s if s.starts_with("AC") => s[2..].parse() == Ok(state.climate),
            _ => true,
        };
        t.scale = Vec3::ONE;
        *vis = if on {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
    }
}
pub fn check(
    mut commands: Commands,
    mut step: Local<u32>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    mut exit: EventWriter<AppExit>,
    state: Res<Cabin>,
    engine: Res<Inspection>,
    seats: Query<&Transform, With<Seat>>,
    panes: Query<&Pane>,
    mut mouse: ResMut<ButtonInput<MouseButton>>,
    mut window: Single<&mut Window>,
    camera: Single<(&Camera, &GlobalTransform), With<crate::camera::Orbit>>,
) {
    *step += 1;
    let n = *step;
    match n {
        18 => {
            keys.press(KeyCode::KeyC);
            keys.press(KeyCode::KeyH);
        }
        19 => {
            keys.release(KeyCode::KeyC);
            keys.release(KeyCode::KeyH);
        }
        26..=105 if (n - 26) % 10 == 0 => {
            assert!(state.active);
            let name = [
                "driver", "gauges", "radio", "seats", "pedals", "manual", "door", "wide",
            ][state.view];
            commands
                .spawn(Screenshot::primary_window())
                .observe(save_to_disk(format!("target/cabin-{name}.png")));
        }
        27 | 37 | 47 | 57 | 67 | 77 | 87 => keys.press(KeyCode::Tab),
        28 | 38 | 48 | 58 | 68 | 78 | 88 => keys.release(KeyCode::Tab),
        99 => keys.press(KeyCode::Digit3),
        100 => {
            keys.press(KeyCode::KeyT);
            keys.press(KeyCode::KeyG);
            keys.press(KeyCode::KeyJ);
            keys.press(KeyCode::KeyP);
        }
        103 => keys.press(KeyCode::KeyW),
        104 => {
            assert_eq!(
                (
                    state.view,
                    state.station,
                    state.climate,
                    state.heater,
                    state.map
                ),
                (2, 1, 1, true, true)
            );
        }
        106 => {
            let p = Vec3::new(-0.9 * 0.0725, 0.02286 + 0.9 * 0.705, 0.036 + 0.9 * 0.537);
            let xy = camera.0.world_to_viewport(camera.1, p).unwrap();
            window.set_cursor_position(Some(xy));
            mouse.press(MouseButton::Left);
        }
        107 => mouse.release(MouseButton::Left),
        112 => {
            assert_eq!(state.station, 5, "radio preset click");
            assert_eq!(panes.iter().count(), 4);
            keys.press(KeyCode::Digit4);
            keys.press(KeyCode::KeyK);
            keys.press(KeyCode::BracketRight);
            keys.press(KeyCode::KeyA);
        }
        122 => {
            assert!(state.latched && state.flash && state.seat > 0.);
            assert!(panes.iter().any(|p| p.open > 0.));
            commands
                .spawn(Screenshot::primary_window())
                .observe(save_to_disk("target/cabin-belt.png"));
        }
        126 => {
            keys.press(KeyCode::Digit2);
            keys.press(KeyCode::KeyE);
            keys.press(KeyCode::ArrowUp);
        }
        162 => {
            assert!(engine.rpm > 2200.);
            assert!(
                seats.iter().count() >= 6
                    && seats
                        .iter()
                        .all(|t| (t.translation.y - state.seat).abs() < 0.001)
            );
            commands
                .spawn(Screenshot::primary_window())
                .observe(save_to_disk("target/cabin-running.png"));
        }
        168 => keys.press(KeyCode::KeyC),
        178 => {
            assert!(!state.active);
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}

// Preserve the original panes at rest. While moving, clip each source triangle
// to the beltline after sliding it along the curvature of the frameless glass.
#[derive(Component)]
pub struct Pane {
    index: usize,
    rest: Handle<Mesh>,
    moving: Handle<Mesh>,
    open: f32,
}
pub fn find_panes(
    mut commands: Commands,
    panes: Query<(Entity, &Mesh3d, &Parent), (Added<Mesh3d>, Without<Pane>)>,
    names: Query<&Name>,
    mut meshes: ResMut<Assets<Mesh>>,
) {
    for (e, m, p) in &panes {
        let Ok(name) = names.get(p.get()) else {
            continue;
        };
        let Some(s) = name.strip_prefix("Window/") else {
            continue;
        };
        let Ok(index) = s.parse::<usize>() else {
            continue;
        };
        if index >= 4 {
            continue;
        }
        let Some(original) = meshes.get(&m.0) else {
            continue;
        };
        let copy = original.clone();
        commands.entity(e).insert(Pane {
            index,
            rest: m.0.clone(),
            moving: meshes.add(copy),
            open: 0.,
        });
    }
}
fn slide(pos: Vec3, drop: f32) -> Vec3 {
    let dx = drop * (0.34 + 0.46 * (pos.z - 1.) - 0.23 * drop);
    Vec3::new(
        pos.x + pos.x.signum() * dx,
        pos.y - 0.12 * drop,
        pos.z - drop,
    )
}
fn sill(p: Vec3) -> f32 {
    p.z - 1.016 - 0.044 * p.y
}
fn clip(input: [(Vec3, Vec3); 3], out: &mut Vec<[f32; 3]>, normals: &mut Vec<[f32; 3]>) {
    let mut pts = Vec::with_capacity(4);
    let mut prev = input[2];
    for cur in input {
        let a = sill(prev.0);
        let b = sill(cur.0);
        if (a >= 0.) != (b >= 0.) {
            let t = a / (a - b);
            pts.push((
                prev.0.lerp(cur.0, t),
                prev.1.lerp(cur.1, t).normalize_or_zero(),
            ));
        }
        if b >= 0. {
            pts.push(cur);
        }
        prev = cur;
    }
    for i in 2..pts.len() {
        for j in [0, i - 1, i] {
            out.push(pts[j].0.to_array());
            normals.push(pts[j].1.to_array());
        }
    }
}
pub fn windows(
    time: Res<Time>,
    c: Res<Cabin>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut panes: Query<(&mut Pane, &mut Mesh3d, &mut Visibility)>,
) {
    use bevy::render::mesh::{PrimitiveTopology, VertexAttributeValues::Float32x3};
    for (mut pane, mut current, mut vis) in &mut panes {
        let target = if c.windows[pane.index] { 1. } else { 0. };
        if pane.open == target {
            continue;
        }
        let step = time.delta_secs() * 0.8;
        pane.open += (target - pane.open).clamp(-step, step);
        *vis = Visibility::Inherited;
        if pane.open == 0. {
            current.0 = pane.rest.clone();
            continue;
        }
        let original = meshes.get(&pane.rest).unwrap();
        let Some(Float32x3(pos)) = original.attribute(Mesh::ATTRIBUTE_POSITION) else {
            continue;
        };
        let Some(Float32x3(ns)) = original.attribute(Mesh::ATTRIBUTE_NORMAL) else {
            continue;
        };
        let mut positions = vec![];
        let mut normals = vec![];
        let drop = pane.open * if pane.index < 2 { 0.47 } else { 0.35 };
        let indices: Vec<_> = original.indices().unwrap().iter().collect();
        for t in indices.chunks_exact(3) {
            let vertices = std::array::from_fn(|j| {
                let i = t[j];
                (slide(Vec3::from(pos[i]), drop), Vec3::from(ns[i]))
            });
            clip(vertices, &mut positions, &mut normals);
        }
        if positions.is_empty() {
            *vis = Visibility::Hidden;
            continue;
        }
        let next = Mesh::new(PrimitiveTopology::TriangleList, default())
            .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions)
            .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, normals);
        *meshes.get_mut(&pane.moving).unwrap() = next;
        current.0 = pane.moving.clone();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn glass_follows_sill() {
        let mut p = vec![];
        let mut n = vec![];
        clip(
            [
                (Vec3::new(-0.8, 0., 1.4), Vec3::X),
                (Vec3::new(-0.8, 0.2, 1.3), Vec3::X),
                (Vec3::new(-0.9, 0., 0.9), Vec3::X),
            ],
            &mut p,
            &mut n,
        );
        assert_eq!(p.len(), 6);
        assert!(p.iter().all(|v| sill(Vec3::from(*v)) >= -1e-5));
    }
    #[test]
    fn presets_and_lock() {
        let mut c = Cabin::default();
        c.press("Preset6");
        assert_eq!(c.station, 5);
        c.press("Tune");
        assert_eq!(c.station, 0);
        c.press("Lock");
        c.press("Window1");
        c.press("Window0");
        assert_eq!(c.windows, [true, false, false, false]);
    }
}
