use bevy::prelude::*;
// Local GLB coordinates, before the Sketchfab Z-up conversion.
const PIVOT: Vec3 = Vec3::new(0., -1.144, 0.976);
#[derive(Component)]
pub struct Hinge;

#[derive(Component)]
pub struct Support {
    x: f32,
    sleeve: bool,
}

#[derive(Resource, Default)]
pub struct Hood {
    pub open: bool,
    pub progress: f32,
}
impl Hood {
    pub fn angle(&self) -> f32 {
        let t = self.progress;
        1.43 * t * t * (3. - 2. * t)
    }
}

pub fn identify(
    mut commands: Commands,
    nodes: Query<(Entity, &Name), (Added<Name>, Without<Mesh3d>)>,
    meshes: Query<Entity, Added<Mesh3d>>,
) {
    for (entity, name) in &nodes {
        if name.as_str() == "Hood" {
            commands.entity(entity).insert(Hinge);
        } else if matches!(
            name.as_str(),
            "Hood sleeve L" | "Hood sleeve R" | "Hood rod L" | "Hood rod R"
        ) {
            commands.entity(entity).insert(Support {
                x: if name.ends_with('L') { -0.697 } else { 0.697 },
                sleeve: name.starts_with("Hood sleeve"),
            });
        }
    }
    for entity in &meshes {
        commands.entity(entity).insert(RayCastBackfaces);
    }
}

pub fn animate(
    time: Res<Time>,
    mut hood: ResMut<Hood>,
    mut panels: Query<&mut Transform, With<Hinge>>,
    mut supports: Query<(&Support, &mut Transform), Without<Hinge>>,
) {
    let direction = if hood.open { 1. } else { -1. };
    let t = (hood.progress + direction * time.delta_secs() / 1.15).clamp(0., 1.);
    hood.progress = t;
    let r = Quat::from_rotation_x(-hood.angle());
    for mut panel in &mut panels {
        panel.rotation = r;
        panel.translation = PIVOT - r * PIVOT;
    }
    for (part, mut tr) in &mut supports {
        let base = Vec3::new(part.x, -1.944, 0.784);
        let tip = PIVOT + r * (Vec3::new(part.x, -1.483, 0.916) - PIVOT);
        let axis = (tip - base).normalize();
        let length = if part.sleeve {
            0.447
        } else {
            (tip - base).length() - 0.437
        };
        tr.translation = if part.sleeve {
            base
        } else {
            base + axis * 0.437
        };
        tr.rotation = Quat::from_rotation_arc(Vec3::Z, axis);
        tr.scale.z = length;
    }
}

#[derive(Component)]
pub struct WorkLight(f32);

pub fn inspection_lights(parent: &mut ChildBuilder) {
    for (x, z, lumens, color) in [
        (-0.52, 1.81, 1850., Color::srgb(0.94, 0.98, 1.)),
        (0.50, 1.26, 1280., Color::srgb(1., 0.93, 0.84)),
    ] {
        parent.spawn((
            WorkLight(lumens),
            SpotLight {
                color,
                intensity: 0.,
                range: 1.55,
                radius: 0.19,
                inner_angle: 0.44,
                outer_angle: 0.99,
                ..default()
            },
            Transform::from_xyz(x, 1.34, z).looking_at(Vec3::new(0., 0.65, 1.55), Vec3::Y),
        ));
    }
}

pub fn illuminate(
    hood: Res<Hood>,
    mode: Res<crate::engine::Inspection>,
    keys: Res<ButtonInput<KeyCode>>,
    mut disabled: Local<bool>,
    mut lamps: Query<(&WorkLight, &mut SpotLight)>,
) {
    if hood.open && !mode.active && keys.just_pressed(KeyCode::KeyB) {
        *disabled = !*disabled;
    }
    let factor = if *disabled || mode.active {
        0.
    } else {
        ((hood.progress - 0.60) / 0.40).clamp(0., 1.).powi(2)
    };
    for (power, mut lamp) in &mut lamps {
        if lamp.intensity != power.0 * factor {
            lamp.intensity = power.0 * factor;
        }
    }
}
