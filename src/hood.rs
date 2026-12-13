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
