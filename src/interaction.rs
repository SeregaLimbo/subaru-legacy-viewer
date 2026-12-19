use crate::{
    battery::{Part, Service},
    hood::{Hinge, Hood},
    stand::Stand,
};
use bevy::{input::mouse::MouseMotion, prelude::*};
pub fn click(
    window: Single<&Window>,
    camera: Single<(&Camera, &GlobalTransform), With<crate::camera::Orbit>>,
    mouse: Res<ButtonInput<MouseButton>>,
    mut motion: EventReader<MouseMotion>,
    mut pending: Local<Option<(Vec2, f32)>>,
    mut rays: MeshRayCast,
    parents: Query<&Parent>,
    parts: Query<&Part>,
    mut service: ResMut<Service>,
    hinges: Query<(), With<Hinge>>,
    mut hood: ResMut<Hood>,
    mut stand: Single<&mut Stand>,
) {
    let delta = motion.read().map(|e| e.delta.length()).sum::<f32>();
    service.hover = None;
    let Some(pos) = window.cursor_position().filter(|_| window.focused) else {
        *pending = None;
        return;
    };
    if mouse.just_pressed(MouseButton::Left) {
        *pending = Some((pos, 0.));
    }
    if let Some((start, travel)) = *pending {
        *pending = Some((start, travel + delta));
        if mouse.pressed(MouseButton::Right) || pos.distance(start) > 4. || travel + delta > 5. {
            *pending = None;
        }
    }
    let clicked = mouse.just_released(MouseButton::Left) && pending.take().is_some();
    if service.moving() || (!clicked && (hood.progress < 1. || mouse.pressed(MouseButton::Right))) {
        return;
    }
    let Ok(ray) = camera.0.viewport_to_world(camera.1, pos) else {
        return;
    };
    let Some(&(entity, _)) = rays.cast_ray(ray, &RayCastSettings::default()).first() else {
        return;
    };
    for parent in std::iter::once(entity).chain(parents.iter_ancestors(entity)) {
        if let Ok(&part) = parts.get(parent) {
            if service.allowed(part, &hood) {
                if clicked {
                    service.removed = !service.removed;
                    stand.spinning = false;
                } else {
                    service.hover = Some(part);
                }
            }
            return;
        }
        if clicked && hinges.contains(parent) {
            hood.open = !hood.open;
            stand.spinning = false;
            return;
        }
    }
}
