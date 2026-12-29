use crate::{camera::Orbit, stand::Stand};
use bevy::prelude::*;
const HEIGHT: f32 = 5.8;
pub const HELP: &str = "UNDERBODY    D Garage    Q Unibody    Z Body on/off    Tab Next    1-9, 0 Views    R Reset\nLMB Orbit    RMB Pan    Wheel Zoom    H Hide";
const VIEWS: [(&str, [f32; 3], [f32; 3]); 12] = [
    ("overview", [0., -4.66, 0.07], [0., 0.22, 0.]),
    ("front", [0.12, -1.76, 0.68], [0., 0.31, 1.36]),
    ("strut", [-1.10, -0.29, 0.37], [-0.48, 0.42, 1.31]),
    ("gearbox", [0.80, -0.57, 0.66], [0., 0.32, 0.93]),
    ("shaft", [0.48, -0.80, -0.06], [0., 0.27, -0.25]),
    ("rear", [0.02, -1.68, -1.98], [0., 0.32, -1.36]),
    ("links", [1.14, -0.41, -0.58], [0.48, 0.36, -1.33]),
    ("differential", [-0.29, -0.016, -2.12], [0., 0.31, -1.35]),
    ("exhaust", [-0.40, -2.08, -2.95], [0., 0.26, -1.27]),
    ("spring", [-1.37, 0.45, 0.84], [-0.56, 0.55, 1.31]),
    ("joint", [0.405, 0.042, -0.45], [0., 0.31, -0.292]),
    ("axle", [0.51, 0.46, -0.73], [0.35, 0.31, -1.35]),
];
#[derive(Component)]
pub struct Car;
#[derive(Component)]
pub struct Work;
#[derive(Component)]
pub struct Backdrop;
#[derive(Resource, Default)]
pub struct Lift {
    pub active: bool,
    pub bare: bool,
    pub shell: bool,
    preset: usize,
    turn: Vec2,
    pan: Vec3,
    zoom: f32,
}
impl Lift {
    fn select(&mut self, i: usize) {
        self.preset = i;
        self.turn = Vec2::ZERO;
        self.pan = Vec3::ZERO;
        self.zoom = 1.;
    }
    fn frame(&self) -> Transform {
        let (_, eye, target) = VIEWS[self.preset];
        let (eye,target) = if self.shell && self.preset == 0 {
            ([-3.65, 2.85, 3.78], [0., 0.69, 0.])
        } else {
            (eye,target)
        };
        let target = Vec3::from_array(target);
        let delta = Vec3::from_array(eye) - target;
        let forward = -delta.normalize();
        let side = forward
            .cross(if self.preset == 0 { Vec3::X } else { Vec3::Y })
            .normalize();
        let base = Transform::from_translation(delta)
            .looking_at(Vec3::ZERO, if self.shell && self.preset == 0 { Vec3::Y } else { side.cross(forward) })
            .rotation;
        let rotation = base * Quat::from_euler(EulerRot::YXZ, self.turn.x, self.turn.y, 0.);
        Transform::from_translation(
            target + self.pan + rotation * Vec3::Z * delta.length() * self.zoom,
        )
        .with_rotation(rotation)
    }
    pub fn input(
        &mut self,
        keys: &ButtonInput<KeyCode>,
        motion: Vec2,
        scroll: f32,
        left: bool,
        right: bool,
        other: bool,
    ) -> bool {
        if other {
            if self.active {
                self.active = false;
                self.bare = false;
                self.shell = false;
            }
            return false;
        }
        if keys.just_pressed(KeyCode::KeyD) {
            self.active = !self.active;
            self.bare = false;
            self.shell = false;
            self.select(0);
        }
        if !self.active {
            return false;
        }
        if keys.just_pressed(KeyCode::KeyQ) {
            self.shell = !self.shell;
            self.bare = false;
            self.select(0);
        }
        if keys.just_pressed(KeyCode::KeyZ) {
            self.shell = false;
            self.bare = !self.bare;
        }
        if keys.just_pressed(KeyCode::Digit0) {
            self.select(9);
        }
        if keys.just_pressed(KeyCode::Tab) {
            self.select((self.preset + 1) % VIEWS.len());
        }
        if keys.just_pressed(KeyCode::KeyR) {
            self.select(self.preset);
        }
        use KeyCode::*;
        for (i, key) in [
            Digit1, Digit2, Digit3, Digit4, Digit5, Digit6, Digit7, Digit8, Digit9,
        ]
        .into_iter()
        .enumerate()
        {
            if keys.just_pressed(key) {
                self.select(i);
            }
        }
        if left {
            self.turn -= motion * 0.005;
            self.turn.y = self.turn.y.clamp(-1.48, 1.48);
        }
        if right {
            self.pan += self.frame().rotation
                * Vec3::new(-motion.x, motion.y, 0.)
                * self.zoom
                * if self.preset == 0 { 0.003 } else { 0.001 };
        }
        self.zoom = (self.zoom * (-scroll * 0.14).exp()).clamp(0.06, 2.4);
        true
    }
}
pub fn lights(p: &mut ChildBuilder) {
    for (x, z) in [
        (-0.74, 1.45),
        (0.80, 0.61),
        (-0.66, -0.63),
        (0.56, -1.69),
        (-0.94, -1.87),
        (0.96, 1.66),
    ] {
        p.spawn((
            Work,
            PointLight {
                color: Color::srgb(0.96, 0.98, 1.),
                range: 3.2,
                radius: 0.32,
                intensity: 0.,
                ..default()
            },
            Transform::from_xyz(x, HEIGHT - 0.73, z),
        ));
    }
}
pub fn view(
    lift: Res<Lift>,
    stand: Single<&Transform, With<Stand>>,
    mut cars: Query<&mut Transform, (With<Car>, Without<Stand>, Without<Orbit>)>,
    mut backdrop: Single<&mut Visibility, With<Backdrop>>,
    mut lamps: Query<&mut PointLight, With<Work>>,
    mut camera: Single<&mut Transform, (With<Orbit>, Without<Stand>)>,
) {
    let v = if lift.active {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    };
    if **backdrop != v {
        **backdrop = v;
    }
    let h = if lift.active { HEIGHT } else { 0. };
    for mut car in &mut cars {
        if car.translation.y != h {
            car.translation.y = h;
        }
    }
    for mut l in &mut lamps {
        let power = if lift.active { 19800. } else { 0. };
        if l.intensity != power {
            l.intensity = power;
        }
    }
    if lift.active {
        let mut t = lift.frame();
        t.translation.y = (t.translation.y + HEIGHT).max(0.1);
        **camera = stand.mul_transform(t);
    }
}
pub fn check(
    mut commands: Commands,
    mut step: Local<usize>,
    mut keys: ResMut<ButtonInput<KeyCode>>,
    lift: Res<Lift>,
    mut exit: EventWriter<AppExit>,
) {
    use KeyCode::*;
    use bevy::render::view::screenshot::{Screenshot, save_to_disk};
    *step += 1;
    let n = *step;
    let mut shot = |label: &str| {
        commands
            .spawn(Screenshot::primary_window())
            .observe(save_to_disk(format!("target/lift-{label}.png")));
    };
    match n {
        12 | 192 => keys.press(KeyD),
        13 | 193 => keys.release(KeyD),
        14 => keys.press(KeyH),
        15 => keys.release(KeyH),
        24..=112 => {
            let i = (n - 24) / 10;
            let key = [
                Digit1, Digit2, Digit3, Digit4, Digit5, Digit6, Digit7, Digit8, Digit9,
            ][i];
            match (n - 24) % 10 {
                0 => {
                    keys.press(key);
                    if matches!(i, 2 | 3 | 6 | 8) {
                        keys.press(KeyZ);
                    }
                }
                1 => {
                    keys.release(key);
                    keys.release(KeyZ);
                }
                8 => {
                    assert!(lift.active && lift.preset == i);
                    assert_eq!(lift.bare, matches!(i, 2 | 6 | 7));
                    shot(VIEWS[i].0);
                }
                _ => {}
            }
        }
        115 => {
            keys.press(KeyZ);
            keys.press(Digit1);
        }
        116 => {
            keys.release(KeyZ);
            keys.release(Digit1);
        }
        124 => shot("bare"),
        126 => keys.press(Digit4),
        127 => keys.release(Digit4),
        136 => shot("case"),
        139 => keys.press(Digit0),
        140 => keys.release(Digit0),
        147 => shot("spring"),
        149 | 160 => keys.press(Tab),
        150 | 161 => keys.release(Tab),
        158 => shot("joint"),
        169 => shot("axle"),
        172 => keys.press(KeyQ),
        173 => keys.release(KeyQ),
        184 => {
            assert!(lift.active && lift.shell && !lift.bare);
            shot("unibody");
        }
        197 => assert!(!lift.active && !lift.bare && !lift.shell),
        205 => {
            exit.send(AppExit::Success);
        }
        _ => {}
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn framing_and_exit() {
        let mut l = Lift::default();
        l.active = true;
        l.bare = true;
        for i in 0..VIEWS.len() {
            l.select(i);
            let t = l.frame();
            assert!(t.translation.is_finite() && t.rotation.is_normalized());
            assert!(t.translation.y + HEIGHT > 0.);
            let aim = Vec3::from_array(VIEWS[i].2) - t.translation;
            assert!(t.forward().dot(aim.normalize()) > 0.999);
        }
        let keys = ButtonInput::default();
        assert!(!l.input(&keys, Vec2::ZERO, 0., false, false, true));
        assert!(!l.bare && !l.active);
    }
}
