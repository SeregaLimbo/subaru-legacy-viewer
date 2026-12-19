use crate::{stand::Stand, vehicle::HALF};
use bevy::{
    core_pipeline::{bloom::Bloom, fxaa::Fxaa},
    input::mouse::{MouseMotion, MouseScrollUnit, MouseWheel},
    pbr::ScreenSpaceAmbientOcclusion,
    prelude::*,
};

const FOV: f32 = 0.64;
#[derive(Component)]
pub struct Orbit {
    yaw: f32,
    pitch: f32,
    focus: Vec3,
    zoom: f32,
    goal: f32,
}
impl Default for Orbit {
    fn default() -> Self {
        Self {
            yaw: 0.87,
            pitch: 0.145,
            focus: Vec3::Y * 0.71,
            zoom: 1.,
            goal: 1.,
        }
    }
}

pub fn projection() -> Projection {
    Projection::Perspective(PerspectiveProjection {
        fov: FOV,
        near: 0.025,
        ..default()
    })
}

pub fn setup(mut commands: Commands) {
    commands.spawn((
        Camera3d::default(),
        IsDefaultUiCamera,
        bevy::render::view::RenderLayers::default().with(1),
        Camera {
            hdr: true,
            ..default()
        },
        Msaa::Off,
        Fxaa::default(),
        ScreenSpaceAmbientOcclusion {
            constant_object_thickness: 0.13,
            ..default()
        },
        Bloom {
            intensity: 0.075,
            ..Bloom::OLD_SCHOOL
        },
        bevy::render::camera::Exposure { ev100: 9.9 },
        projection(),
        Orbit::default(),
    ));
    commands
        .spawn((
            Node {
                position_type: PositionType::Absolute,
                left: Val::Px(18.),
                bottom: Val::Px(16.),
                padding: UiRect::axes(Val::Px(13.), Val::Px(9.)),
                max_width: Val::Percent(94.),
                ..default()
            },
            BackgroundColor(Color::srgba(0.015, 0.025, 0.04, 0.83)),
            BorderRadius::all(Val::Px(6.)),
        ))
        .with_child((
            Text::new("LMB Orbit    RMB Pan    Wheel Zoom    Space Spin    R Reset\nClick Hood   F Engine   L Lights      N Night       H Hide"),
            TextFont {
                font_size: 14.,
                ..default()
            },
            TextColor(Color::srgb(0.83, 0.9, 0.97)),
        ));
}

pub fn photo(
    keys: Res<ButtonInput<KeyCode>>,
    mut ui: Query<&mut Node, Without<Parent>>,
    mut hidden: Local<bool>,
) {
    if keys.just_pressed(KeyCode::KeyH) {
        *hidden = !*hidden;
        for mut node in &mut ui {
            node.display = if *hidden {
                Display::None
            } else {
                Display::Flex
            };
        }
    }
}

impl Orbit {
    fn rotation(&self) -> Quat {
        Quat::from_rotation_y(self.yaw) * Quat::from_rotation_x(-self.pitch)
    }
    fn drag(&mut self, delta: Vec2, orbit: bool, pan: bool, scale: f32) {
        if orbit {
            self.yaw -= delta.x * 0.006;
            self.pitch = (self.pitch + delta.y * 0.006).clamp(-0.15, 1.535);
        }
        if pan {
            self.focus += self.rotation() * Vec3::new(-delta.x, delta.y, 0.) * scale;
            self.focus = self
                .focus
                .clamp(Vec3::new(-2.45, 0.1, -2.45), Vec3::new(2.45, 1.65, 2.45));
        }
    }
    fn view(&self, platform: Quat, aspect: f32, angle: f32) -> Transform {
        let dir = self.rotation() * Vec3::Z;
        let home = (6.55_f32).max(9.25 / aspect);
        // In stand coordinates, intersect the view line with an expanded box.
        // Stay beyond its outermost face even when panning through the centre.
        let inv = platform.inverse();
        let p = inv * (self.focus - Vec3::Y * HALF.y);
        let d = inv * dir;
        let pad = HALF + Vec3::splat(0.15);
        let outside = |p: Vec3, d: Vec3, pad: Vec3| {
            let a = (-pad - p) / d;
            let b = (pad - p) / d;
            let enter = a.min(b).max_element();
            let exit = a.max(b).min_element();
            if enter <= exit { exit.max(0.31) } else { 0.31 }
        };
        let mut closest = outside(p, d, pad);
        // A second oriented box follows the lid, leaving the engine accessible.
        if angle > 0. {
            let undo = Quat::from_rotation_x(angle);
            let local = undo * (inv * self.focus - Vec3::new(0., 0.901, 1.066));
            closest = closest.max(outside(
                local - Vec3::new(0., -0.125, 0.55),
                undo * d,
                Vec3::new(0.83, 0.275, 0.74),
            ));
        }
        let safe = (closest + (home - closest) * (self.zoom - 0.048) / 0.952).min(10.);
        let mut eye = self.focus + dir * safe;
        eye.y = eye.y.max(0.075);
        Transform::from_translation(eye).looking_at(self.focus, Vec3::Y)
    }
}

pub fn input(
    mut motion: EventReader<MouseMotion>,
    mut wheel: EventReader<MouseWheel>,
    buttons: Res<ButtonInput<MouseButton>>,
    keys: Res<ButtonInput<KeyCode>>,
    window: Single<&Window>,
    mut camera: Single<(&mut Orbit, &Transform)>,
    mut stand: Single<(&mut Stand, &mut Transform), Without<Orbit>>,
) {
    let delta = motion.read().map(|m| m.delta).sum::<Vec2>();
    let scroll = wheel
        .read()
        .map(|e| match e.unit {
            MouseScrollUnit::Line => e.y,
            MouseScrollUnit::Pixel => e.y / 50.,
        })
        .sum::<f32>();
    let (o, t) = &mut *camera;
    let (motor, base) = &mut *stand;
    if keys.just_pressed(KeyCode::KeyR) {
        **o = Orbit::default();
        motor.spinning = false;
        base.rotation = Quat::IDENTITY;
        return;
    }
    if keys.just_pressed(KeyCode::Space) {
        motor.spinning = !motor.spinning;
    }
    if keys.just_pressed(KeyCode::KeyF) {
        motor.spinning = false;
        let front = base.rotation * Vec3::Z;
        o.focus = front * 1.56 + Vec3::Y * 0.70;
        o.yaw = front.x.atan2(front.z);
        o.pitch = 0.803;
        o.zoom = 0.25;
        o.goal = o.zoom;
        return;
    }
    let left = buttons.pressed(MouseButton::Left);
    let right = buttons.pressed(MouseButton::Right);
    if (left || right) && delta != Vec2::ZERO {
        motor.spinning = false;
        let scale =
            2. * (FOV / 2.).tan() * t.translation.distance(o.focus) / window.height().max(1.);
        o.drag(delta, left, right, scale);
    }
    o.goal = (o.goal * (-scroll * 0.14).exp()).clamp(0.048, 1.52);
}

pub fn update(
    hood: Res<crate::hood::Hood>,
    time: Res<Time>,
    window: Single<&Window>,
    stand: Single<&Transform, With<Stand>>,
    mut camera: Single<(&mut Orbit, &mut Transform), Without<Stand>>,
) {
    let (o, t) = &mut *camera;
    o.zoom += (o.goal - o.zoom) * (1. - (-14. * time.delta_secs()).exp());
    **t = o.view(
        stand.rotation,
        window.width() / window.height().max(1.),
        hood.angle(),
    );
}
