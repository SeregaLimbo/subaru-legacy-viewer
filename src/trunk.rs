use crate::{camera::Orbit, doors::Doors, stand::Stand};
use bevy::{
    prelude::*,
    render::view::screenshot::{Screenshot, save_to_disk},
};

#[derive(Default)]
pub struct Trunk {
    open: bool,
    raised: bool,
    removed: bool,
    lid: f32,
    floor: f32,
}
fn ease(t: f32) -> f32 {
    t * t * (3. - 2. * t)
}
impl Trunk {
    pub fn toggle(&mut self, name: &str) -> bool {
        match name {
            "Boot/Lid" => {
                self.open = !self.open;
                if !self.open {
                    self.raised = false;
                    self.removed = false;
                }
            }
            "Boot/Floor" => {
                self.open = true;
                self.raised = !self.raised;
                if !self.raised {
                    self.removed = false;
                }
            }
            "Boot/Tray" => {
                self.removed = !self.removed;
                self.raised = true;
                self.open = true;
            }
            "Boot/Wheel" if self.removed => self.removed = false,
            _ => return false,
        }
        true
    }
    fn advance(&mut self, dt: f32) {
        let move_to = |v: &mut f32, goal: bool, speed: f32| {
            let step = dt * speed;
            *v += ((if goal { 1. } else { 0. }) - *v).clamp(-step, step);
        };
        move_to(&mut self.floor, self.raised && self.lid == 1., 1.35);
        move_to(&mut self.lid, self.open || self.floor > 0., 0.93);
    }
    pub fn angle(&self) -> f32 {
        1.49 * ease(self.lid)
    }
    fn pose(&self, part: &Part) -> Transform {
        let (p, a) = match part {
            Part::Lid => (Vec3::new(0., 2.037, 1.135), self.angle()),
            Part::Catch => {
                let pivot = Vec3::new(0.016, 2.426, 0.719);
                let rot = Quat::from_rotation_z(-1.16 * ease((self.lid / 0.115).min(1.)));
                return Transform::from_translation(pivot - rot * pivot).with_rotation(rot);
            }
            Part::Floor => (Vec3::new(0., 1.565, 0.61), 0.77 * ease(self.floor)),
            _ => return Transform::IDENTITY,
        };
        let q = Quat::from_rotation_x(a);
        Transform::from_translation(p - q * p).with_rotation(q)
    }
}
#[derive(Component)]
pub enum Part {
    Lid,
    Floor,
    Tray,
    Catch,
    Light,
}
pub fn identify(
    mut commands: Commands,
    names: Query<(Entity, &Name), (Added<Name>, Without<Mesh3d>)>,
) {
    for (e, n) in &names {
        let part = match n.as_str() {
            "Boot/Lid" => Part::Lid,
            "Boot/Floor" => Part::Floor,
            "Boot/Tray" => Part::Tray,
            "Boot/Catch" => Part::Catch,
            "Boot/Lamp" => {
                commands.entity(e).with_children(|c| {
                    c.spawn((
                        PointLight {
                            color: Color::srgb(1., 0.86, 0.67),
                            intensity: 490.,
                            range: 1.04,
                            radius: 0.13,
                            ..default()
                        },
                        Transform::from_xyz(0., 2.102, 1.012),
                    ));
                });
                Part::Light
            }
            _ => continue,
        };
        commands.entity(e).insert(part);
    }
}
pub fn animate(
    mut doors: ResMut<Doors>,
    time: Res<Time>,
    keys: Res<ButtonInput<KeyCode>>,
    inspection: Res<crate::engine::Inspection>,
    mut stand: Single<&mut Stand>,
    mut parts: Query<(&Part, &mut Transform, &mut Visibility)>,
) {
    let t = &mut doors.trunk;
    if !inspection.active {
        for (key, name) in [
            (KeyCode::KeyU, "Boot/Lid"),
            (KeyCode::KeyY, "Boot/Floor"),
            (KeyCode::KeyI, "Boot/Tray"),
        ] {
            if keys.just_pressed(key) {
                t.toggle(name);
                stand.spinning = false;
            }
        }
    }
    t.advance(time.delta_secs());
    for (part, mut transform, mut vis) in &mut parts {
        let show = match part {
            Part::Tray => !(t.removed && t.floor == 1.),
            Part::Light => t.lid > 0.08 && !inspection.active,
            _ => true,
        };
        let v = if show {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
        if *vis != v {
            *vis = v;
        }
        let pose = t.pose(part);
        if *transform != pose {
            *transform = pose;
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
    parts: Query<&Part>,
    mut exit: EventWriter<AppExit>,
) {
    step.0 += 1;
    if parts.iter().count() != 5 {
        assert!(step.0 < 240);
        return;
    }
    step.0 = step.0.max(241);
    let n = step.0 - 240;
    let t = &doors.trunk;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/boot-{label}.png")));
    };
    use KeyCode::*;
    match n {
        5 => keys.press(KeyH),
        6 => keys.release(KeyH),
        16 | 17 => {
            let pos = camera
                .0
                .world_to_viewport(camera.1, Vec3::new(0., 0.925, -2.23))
                .unwrap();
            window.set_cursor_position(Some(pos));
            if n == 17 {
                mouse.press(MouseButton::Left);
            }
        }
        18 => mouse.release(MouseButton::Left),
        49 => {
            assert_eq!(t.lid, 1.);
            shot("open")
        }
        58 => shot("cargo"),
        67 => shot("liner"),
        76 => shot("hinge"),
        81 => shot("catch"),
        85 => shot("lock"),
        88 | 89 => {
            let pos = camera
                .0
                .world_to_viewport(camera.1, Vec3::new(0., 0.58, -1.92))
                .unwrap();
            window.set_cursor_position(Some(pos));
            if n == 89 {
                mouse.press(MouseButton::Left);
            }
        }
        90 => mouse.release(MouseButton::Left),
        35 => shot("partial"),
        111 => {
            assert_eq!(t.floor, 1.);
            shot("floor")
        }
        120 => shot("tools"),
        129 => shot("jack"),
        131 | 132 | 141 | 142 => {
            let pos = camera
                .0
                .world_to_viewport(camera.1, Vec3::new(0., 0.535, -1.764))
                .unwrap();
            window.set_cursor_position(Some(pos));
            if n == 132 || n == 142 {
                mouse.press(MouseButton::Left);
            }
        }
        133 | 143 => mouse.release(MouseButton::Left),
        144 => assert!(!t.removed),
        140 => {
            assert!(t.removed);
            shot("spare")
        }
        145 => keys.press(KeyI),
        147 => keys.press(KeyU),
        148 => keys.release(KeyU),
        146 => {
            keys.release(KeyI);
            assert!(t.removed);
        }
        198 => {
            assert_eq!((t.lid, t.floor, t.removed), (0., 0., false));
            shot("closed")
        }
        207 => {
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}
pub fn view(step: Res<Check>, mut camera: Single<&mut Transform, With<Orbit>>) {
    let (eye, target) = match step.0.saturating_sub(240) {
        23..=35 => ([-2.25, 1.64, -4.04], [0., 0.84, -1.12]),
        36..=49 => ([2.59, 1.83, -4.54], [0., 0.82, -0.57]),
        50..=58 => ([0., 1.51, -3.38], [0., 0.75, -1.82]),
        59..=67 => ([0., 0.95, -3.14], [0., 1.30, -1.98]),
        68..=76 => ([-0.18, 0.93, -2.50], [-0.49, 1.04, -1.84]),
        77..=81 => ([0.073, 1.305, -2.46], [0., 1.405, -2.19]),
        82..=85 => ([0.23, 1.10, -2.69], [0., 0.68, -2.18]),
        86..=111 => ([0.38, 1.48, -3.14], [0., 0.65, -1.85]),
        112..=120 => ([0., 1.29, -2.55], [0., 0.49, -1.84]),
        121..=129 => ([0.18, 0.87, -2.19], [0., 0.49, -1.83]),
        130..=144 => ([-0.13, 1.19, -2.48], [0., 0.46, -1.83]),
        _ => ([0., 1.85, -5.1], [0., 0.74, -0.58]),
    };
    **camera =
        Transform::from_translation(eye.into()).looking_at(Vec3::from_array(target), Vec3::Y);
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn interlock() {
        let mut t = Trunk::default();
        t.toggle("Boot/Tray");
        for _ in 0..120 {
            t.advance(1. / 60.);
            assert!(t.floor == 0. || t.lid == 1.);
        }
        assert_eq!(t.floor, 1.);
        t.toggle("Boot/Lid");
        for _ in 0..120 {
            t.advance(1. / 60.);
            assert!(t.floor == 0. || t.lid == 1.);
        }
        assert_eq!((t.lid, t.floor, t.removed), (0., 0., false));
    }
}
