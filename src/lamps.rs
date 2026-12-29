//! Light emitters are children of the turntable, in the same frame as the car.
use bevy::{gltf::GltfMaterialName, prelude::*};

#[derive(Component)]
pub struct Beam(f32);

#[derive(Resource, Default)]
pub struct Lights {
    signals: Vec<Handle<StandardMaterial>>,
    pub(crate) flashing: bool,
    pub(crate) enabled: bool,
    strength: f32,
    lenses: Vec<(Handle<StandardMaterial>, LinearRgba)>,
}

pub fn spawn(p: &mut ChildBuilder) {
    for sign in [-1., 1.] {
        let white = Color::srgb(1., 0.951, 0.86);
        let red = Color::srgb(1., 0.028, 0.006);
        // Short-range spill from each bulb onto the bezel and reflectors.
        for (pos, color, power) in [
            (Vec3::new(sign * 0.606, 0.637, 2.075), white, 47.),
            (Vec3::new(sign * 0.643, 0.907, -2.186), red, 64.),
        ] {
            p.spawn((
                Beam(power),
                PointLight {
                    color,
                    intensity: 0.,
                    range: 0.19,
                    radius: 0.025,
                    ..default()
                },
                Transform::from_translation(pos),
            ));
        }
        // Emit just beyond the cover, so the clear lens cannot shadow the beam.
        for (start, aim, color, power, range, angle) in [
            (
                Vec3::new(sign * 0.606, 0.63, 2.139),
                Vec3::new(sign * 0.92, 0., 5.3),
                white,
                750000.,
                12.,
                0.55,
            ),
            (
                Vec3::new(sign * 0.643, 0.91, -2.238),
                Vec3::new(sign * 0.77, 0., -3.54),
                red,
                22500.,
                2.8,
                0.82,
            ),
        ] {
            p.spawn((
                Beam(power),
                SpotLight {
                    color,
                    intensity: 0.,
                    range,
                    radius: 0.036,
                    inner_angle: angle * 0.4,
                    outer_angle: angle,
                    ..default()
                },
                Transform::from_translation(start).looking_at(aim, Vec3::Y),
            ));
        }
    }
}

pub fn finishes(
    added: Query<(&GltfMaterialName, &MeshMaterial3d<StandardMaterial>), Added<GltfMaterialName>>,
    mut lights: ResMut<Lights>,
) {
    for (name, handle) in &added {
        if matches!(
            name.0.as_str(),
            "Indicator amber"
                | "Optics | amber flutes"
                | "Mirrors | clear ribbed indicator"

        ) && !lights.signals.contains(&handle.0)
        {
            lights.signals.push(handle.0.clone());
        }
        let emission = match name.0.as_str() {
            "Low beam lens" => LinearRgba::rgb(20., 18.5, 15.7),
            "Tail lamp lens" => LinearRgba::rgb(4.5, 0.013, 0.004),
            _ => continue,
        };
        if !lights.lenses.iter().any(|(h, _)| h == &handle.0) {
            lights.lenses.push((handle.0.clone(), emission));
        }
    }
}

pub fn update(
    cabin: Res<crate::cockpit::Cabin>,
    time: Res<Time>,
    keys: Res<ButtonInput<KeyCode>>,
    mut lights: ResMut<Lights>,
    mut materials: ResMut<Assets<StandardMaterial>>,
    mut beams: Query<(&Beam, &mut SpotLight)>,
    mut spill: Query<(&Beam, &mut PointLight)>,
    added: Query<(), Added<GltfMaterialName>>,
) {
    if keys.just_pressed(KeyCode::KeyL) && !lights.lenses.is_empty() {
        lights.enabled = !lights.enabled;
    }
    let pulse = cabin.blink(&time);
    if lights.flashing != pulse || !added.is_empty() {
        for handle in &lights.signals {
            if let Some(material) = materials.get_mut(handle) {
                material.emissive = if pulse {
                    LinearRgba::rgb(18., 4.1, 0.06)
                } else {
                    LinearRgba::BLACK
                };
            }
        }
        lights.flashing = pulse;
    }
    let goal = if lights.enabled { 1. } else { 0. };
    if lights.strength == goal && added.is_empty() {
        return;
    }
    let step = time.delta_secs() * 6.;
    lights.strength += (goal - lights.strength).clamp(-step, step);
    for (h, color) in &lights.lenses {
        if let Some(material) = materials.get_mut(h) {
            material.emissive = *color * lights.strength;
        }
    }
    for (power, mut beam) in &mut beams {
        beam.intensity = power.0 * lights.strength;
    }
    for (power, mut bulb) in &mut spill {
        bulb.intensity = power.0 * lights.strength;
    }
}
