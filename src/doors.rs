use crate::{camera::Orbit, stand::Stand};
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

#[derive(Resource, Default)]
pub struct Doors {
    pub trunk: crate::trunk::Trunk,
    pub open: [bool; 4],
    pub(crate) progress: [f32; 4],
    pull: [f32; 4],
    inside: [bool; 4],
}
#[derive(Component)]
pub struct Leaf(usize);
#[derive(Component)]
pub struct Courtesy(usize);
#[derive(Component)]
pub struct Release {
    index: usize,
    inside: bool,
}

pub fn index(n: &Name) -> Option<usize> {
    n.strip_prefix("Door/")?.parse().ok().filter(|&i| i < 4)
}
pub fn identify(mut commands: Commands, names: Query<(Entity, &Name), Added<Name>>) {
    for (e, n) in &names {
        if let Some((kind, id)) = n
            .split_once('/')
            .filter(|(k, _)| matches!(*k, "InsideHandle" | "OutsideHandle"))
        {
            if let Some(index) = id.parse::<usize>().ok().filter(|&i| i < 4) {
                commands.entity(e).insert(Release {
                    index,
                    inside: kind == "InsideHandle",
                });
            }
        } else if let Some(i) = index(n) {
            commands.entity(e).insert(Leaf(i));
        } else if let Some(i) = n
            .strip_prefix("Courtesy/")
            .and_then(|v| v.parse::<usize>().ok())
            .filter(|&i| i < 4)
        {
            commands.entity(e).insert(Courtesy(i));
        }
    }
}
impl Doors {
    pub fn toggle(&mut self, i: usize, inside: bool) {
        self.open[i] = !self.open[i];
        if self.open[i] && self.progress[i] == 0. {
            self.inside[i] = inside;
            self.pull[i] = 0.;
        }
    }

    fn advance(&mut self, i: usize, dt: f32) {
        // The lever releases the latch before the door starts moving.
        let mut travel = dt;
        if self.open[i] && self.progress[i] == 0. {
            let wait = ((1. - self.pull[i]) * 0.125).min(dt);
            self.pull[i] = (self.pull[i] + wait * 8.).min(1.);
            travel -= wait;
        }
        let goal = if self.open[i] { 1. } else { 0. };
        let step = travel * if self.open[i] { 1.12 } else { 1.28 };
        self.progress[i] += (goal - self.progress[i]).clamp(-step, step);
        self.pull[i] = (self.pull[i] - travel * 4.).max(0.);
    }

    fn handle(&self, release: &Release) -> Transform {
        let i = release.index;
        if self.inside[i] != release.inside || self.pull[i] == 0. {
            return Transform::IDENTITY;
        }
        let side = if i % 2 == 0 { -1. } else { 1. };
        let t = self.pull[i];
        let u = t * t * (3. - 2. * t);
        let (x, y, angle) = match (release.inside, i < 2) {
            (true, true) => (0.802, -0.530, 0.28),
            (true, false) => (0.806, 0.500, 0.28),
            (false, true) => (0.950, -0.012, -0.082),
            (false, false) => (0.944, 1.036, -0.082),
        };
        let pivot = Vec3::new(side * x, y, 0.);
        let rot = Quat::from_rotation_z(side * angle * u);
        Transform::from_translation(pivot - rot * pivot).with_rotation(rot)
    }

    fn pose(&self, i: usize) -> Transform {
        let side = if i % 2 == 0 { -1. } else { 1. };
        let (x, y, degrees) = if i < 2 {
            (0.906, -0.86, 64_f32)
        } else {
            (0.91, 0.317, 61_f32)
        };
        let hinge = Vec3::new(side * x, y, 0.);
        let u = self.progress[i];
        let rotation = Quat::from_rotation_z(-side * degrees.to_radians() * u * u * (3. - 2. * u));
        Transform::from_translation(hinge - rotation * hinge).with_rotation(rotation)
    }
    // Camera collision boxes in stand coordinates, including raised glass.
    pub fn bounds(&self) -> impl Iterator<Item = (Vec3, Quat, Vec3)> + '_ {
        (0..4).filter(|&i| self.progress[i] > 0.).map(|i| {
            let side = if i % 2 == 0 { -1. } else { 1. };
            let t = self.pose(i);
            let p = t.transform_point(Vec3::new(
                side * 0.861,
                if i < 2 { -0.32 } else { 0.80 },
                0.895,
            ));
            (
                Vec3::new(p.x, p.z, -p.y) * 0.9 + Vec3::new(0., 0.02286, 0.036),
                Quat::from_rotation_y(-t.rotation.to_euler(EulerRot::ZYX).0),
                Vec3::new(0.17, 0.60, if i < 2 { 0.63 } else { 0.56 }),
            )
        })
    }
}
pub fn animate(
    mut doors: ResMut<Doors>,
    cabin: Res<crate::cockpit::Cabin>,
    mut handles: Query<(&Release, &mut Transform), Without<Leaf>>,
    time: Res<Time>,
    keys: Res<ButtonInput<KeyCode>>,
    inspection: Res<crate::engine::Inspection>,
    mut stand: Single<&mut Stand>,
    mut lamps: Query<(&Courtesy, &mut Visibility)>,
    mut leaves: Query<(&Leaf, &mut Transform)>,
) {
    if !inspection.active {
        if keys.just_pressed(KeyCode::KeyO) {
            let goal = !doors.open.iter().all(|v| *v);
            for i in 0..4 {
                if doors.open[i] != goal {
                    doors.toggle(i, cabin.active);
                }
            }
            stand.spinning = false;
        }
        for (i, key) in [KeyCode::F1, KeyCode::F2, KeyCode::F3, KeyCode::F4]
            .into_iter()
            .enumerate()
        {
            if keys.just_pressed(key) {
                doors.toggle(i, cabin.active);
                stand.spinning = false;
            }
        }
    }
    for i in 0..4 {
        doors.advance(i, time.delta_secs());
    }
    for (release, mut t) in &mut handles {
        let pose = doors.handle(release);
        if *t != pose {
            *t = pose;
        }
    }
    for (lamp, mut visibility) in &mut lamps {
        let v = if doors.progress[lamp.0] > 0.07 {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
        if *visibility != v {
            *visibility = v;
        }
    }
    for (leaf, mut t) in &mut leaves {
        let pose = doors.pose(leaf.0);
        if *t != pose {
            *t = pose;
        }
    }
}

#[derive(Resource, Default)]
pub struct Check(u32);
pub fn check(
    mut commands: Commands,
    mut step: ResMut<Check>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    mut mouse: ResMut<ButtonInput<MouseButton>>,
    mut window: Single<&mut Window>,
    camera: Single<(&Camera, &GlobalTransform), With<Orbit>>,
    doors: Res<Doors>,
    leaves: Query<&Leaf>,
    mut panels: Query<(&Name, &mut Visibility), Without<Mesh3d>>,
    mut exit: EventWriter<AppExit>,
) {
    if leaves.iter().count() != 4 {
        assert!(step.0 < 240);
        step.0 += 1;
        return;
    }
    if step.0 < 240 {
        step.0 = 240;
    }
    step.0 += 1;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/door-{label}.png")));
    };
    use KeyCode::*;
    match step.0 - 240 {
        5 => keys.press(KeyH),
        6 => keys.release(KeyH),
        18 | 19 => {
            let pos = camera
                .0
                .world_to_viewport(camera.1, Vec3::new(-0.84, 0.70, 0.25))
                .unwrap();
            window.set_cursor_position(Some(pos));
            if step.0 == 259 {
                mouse.press(MouseButton::Left);
            }
        }
        20 => mouse.release(MouseButton::Left),
        23 => {
            assert!(doors.pull[0] > 0.75);
            shot("outside");
        }
        47 => {
            assert_eq!(doors.progress, [1., 0., 0., 0.]);
            shot("front")
        }
        56 => shot("card"),
        65 => shot("lock"),
        74 => shot("driver"),
        76 => {
            keys.press(F1);
            keys.press(F3);
        }
        77 => {
            keys.release(F1);
            keys.release(F3);
        }
        104 => {
            assert_eq!(doors.progress, [0., 0., 1., 0.]);
            shot("rear")
        }
        106 | 159 => keys.press(KeyO),
        107 | 160 => keys.release(KeyO),
        134 => {
            assert_eq!(doors.progress, [1.; 4]);
            shot("all")
        }
        139 => shot("striker"),
        145 => shot("side"),
        156 => shot("left"),
        184 => {
            assert_eq!(doors.progress, [0.; 4]);
            shot("closed")
        }
        185 => {
            keys.press(F2);
            keys.press(F4);
        }
        186 => {
            keys.release(F2);
            keys.release(F4);
        }
        212 => {
            assert_eq!(doors.progress, [0., 1., 0., 1.]);
            keys.press(KeyO);
        }
        213 => keys.release(KeyO),
        240 => {
            // Service shot with the rear door skin removed to expose the pin.
            for (name, mut vis) in &mut panels {
                if name.as_str() == "Door skin and trim 2" {
                    *vis = Visibility::Hidden;
                }
            }
        }
        248 => shot("hinge"),
        250 => keys.press(F1),
        251 => keys.release(F1),
        273 => keys.press(KeyC),
        274 => keys.release(KeyC),
        278 => keys.press(F1),
        279 => keys.release(F1),
        281 => {
            assert!(doors.inside[0] && doors.pull[0] > 0.75);
            shot("inside");
        }
        292 => {
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
pub fn view(step: Res<Check>, mut camera: Single<&mut Transform, With<Orbit>>) {
    let (eye, target) = match step.0.saturating_sub(240) {
        21..=24 => ([-1.126, 0.885, -0.14], [-0.855, 0.81, -0.038]),
        274.. => ([-0.486, 0.934, 0.354], [-0.715, 0.856, 0.46]),
        25..=48 => ([-1.21, 1.03, -1.06], [-1.28, 0.73, 0.54]),
        49..=57 => ([-1.04, 0.81, -0.26], [-1.18, 0.65, 0.57]),
        58..=66 => ([-2.08, 0.78, 0.07], [-1.70, 0.64, 0.34]),
        67..=75 => ([-1.85, 1.32, -0.98], [-0.57, 0.79, 0.39]),
        78..=105 => ([-1.11, 1.01, -2.03], [-1.22, 0.76, -0.54]),
        106..=134 => ([-2.15, 3.75, 4.97], [0., 0.65, 0.]),
        135..=139 => ([-1.02, 0.64, 0.24], [-0.803, 0.59, -0.244]),
        140..=146 => ([-5., 1.62, -1.50], [-0.6, 0.74, 0.]),
        147..=158 => ([3.95, 2.42, -5.45], [0., 0.65, 0.]),
        240.. => ([-1.09, 0.84, -0.47], [-0.812, 0.709, -0.25]),
        _ => ([-5.7, 1.50, 0.55], [0., 0.72, 0.]),
    };
    **camera =
        Transform::from_translation(eye.into()).looking_at(Vec3::from_array(target), Vec3::Y);
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn release_precedes_travel_and_resets() {
        let mut d = Doors::default();
        d.toggle(0, true);
        d.advance(0, 0.125);
        assert_eq!(d.progress[0], 0.);
        assert_eq!(d.pull[0], 1.);
        for inside in [true, false] {
            let h = Release { index: 0, inside };
            assert_eq!(d.handle(&h) != Transform::IDENTITY, inside);
        }
        d.advance(0, 0.25);
        assert_eq!(d.pull[0], 0.);
        assert!(d.progress[0] > 0.);
        d.toggle(0, false);
        d.advance(0, 0.25);
        assert_eq!(d.progress[0], 0.);
    }
    #[test]
    fn hinges_stay_fixed_and_pairs_are_mirrored() {
        let mut doors = Doors::default();
        for i in 0..4 {
            assert_eq!(doors.pose(i), Transform::IDENTITY);
        }
        for u in [0.25, 0.5, 1.] {
            doors.progress = [u; 4];
            for (i, x, y) in [(0, 0.906, -0.86), (2, 0.91, 0.317)] {
                let p = Vec3::new(-x, y, 0.455);
                assert!(doors.pose(i).transform_point(p).distance(p) < 1e-5);
                let a = doors.pose(i).transform_point(p + Vec3::Y);
                let b = doors
                    .pose(i + 1)
                    .transform_point(p + Vec3::Y + Vec3::X * (2. * x));
                assert!(a.x < -x && (a.x + b.x).abs() < 1e-5 && (a.y - b.y).abs() < 1e-5);
            }
        }
    }
}
