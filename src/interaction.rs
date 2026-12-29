use crate::{
    battery::{Part, Service},
    hood::{Hinge, Hood},
    stand::Stand,
};
use bevy::{input::mouse::MouseMotion, prelude::*};
pub fn click(
    mut doors: ResMut<crate::doors::Doors>,
    mut cabin: ResMut<crate::cockpit::Cabin>,
    names: Query<&Name, Without<Mesh3d>>,
    inspection: Res<crate::engine::Inspection>,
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
    if inspection.active {
        *pending = None;
        return;
    }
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
    if cabin.active && !clicked {
        return;
    }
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
        if clicked {
            if names
                .get(parent)
                .is_ok_and(|n| doors.trunk.toggle(n.as_str()))
            {
                stand.spinning = false;
                return;
            }
            if let Some(i) = names.get(parent).ok().and_then(crate::doors::index) {
                doors.toggle(i, cabin.active);
                stand.spinning = false;
                return;
            }
        }
        if cabin.active {
            if let Ok(n) = names.get(parent) {
                if let Some(cmd) = n.strip_prefix("Control/") {
                    cabin.press(cmd);
                    return;
                }
                if let Some(cmd) = n.strip_prefix("Display/") {
                    match cmd {
                        "Map" | "Info" => cabin.press("Map"),
                        "Off" => cabin.press("Power"),
                        "Heat" => cabin.press("Heat"),
                        "Hazard" => cabin.press("Hazard"),
                        "Belt" | "Warning" => cabin.press("Belt"),
                        "Lock" => cabin.press("Lock"),
                        s if s.starts_with("AC") => cabin.press("Climate"),
                        s if s.starts_with("FM") => cabin.press("Tune"),
                        _ => {}
                    }
                    return;
                }
            }
            continue;
        }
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
