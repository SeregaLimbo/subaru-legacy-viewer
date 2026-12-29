use crate::hood::Hood;
use bevy::prelude::*;

#[derive(Component, Clone, Copy, PartialEq, Eq)]
pub enum Part {
    Battery,
    Tray,
    Leads,
}

#[derive(Resource, Default)]
pub struct Service {
    pub removed: bool,
    pub hover: Option<Part>,
    pub progress: f32,
}
impl Service {
    pub fn moving(&self) -> bool {
        self.progress != if self.removed { 1. } else { 0. }
    }
    pub fn allowed(&self, part: Part, hood: &Hood) -> bool {
        hood.open
            && hood.progress == 1.
            && !self.moving()
            && (part == Part::Battery || (part == Part::Tray && self.removed))
    }
}

#[derive(Component)]
pub struct Hint;
#[derive(Component)]
pub struct Highlight {
    part: Part,
    original: Handle<StandardMaterial>,
    lit: Handle<StandardMaterial>,
}

pub fn setup(mut commands: Commands) {
    commands.spawn((
        Hint,
        Text::new(""),
        TextFont {
            font_size: 16.,
            ..default()
        },
        TextColor(Color::srgb(0.55, 0.93, 1.)),
        Node {
            position_type: PositionType::Absolute,
            left: Val::Px(20.),
            top: Val::Px(18.),
            padding: UiRect::axes(Val::Px(15.), Val::Px(10.)),
            ..default()
        },
        BackgroundColor(Color::srgba(0.02, 0.05, 0.08, 0.92)),
        BorderRadius::all(Val::Px(6.)),
        Visibility::Hidden,
    ));
}

pub fn identify(
    mut commands: Commands,
    nodes: Query<(Entity, &Name), (Added<Name>, Without<Mesh3d>)>,
    children: Query<&Children>,
    meshes: Query<&MeshMaterial3d<StandardMaterial>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
) {
    for (node, name) in &nodes {
        let part = match name.as_str() {
            "Battery" => Part::Battery,
            "Battery tray" => Part::Tray,
            "Battery leads" => Part::Leads,
            _ => continue,
        };
        commands.entity(node).insert(part);
        if part == Part::Leads {
            continue;
        }
        for child in children.iter_descendants(node) {
            let Ok(handle) = meshes.get(child) else {
                continue;
            };
            let Some(mut mat) = materials.get(&handle.0).cloned() else {
                continue;
            };
            // Leave all other GLB meshes sharing the same material untouched.
            mat.emissive = LinearRgba::rgb(0.012, 0.23, 0.39);
            commands.entity(child).insert(Highlight {
                part,
                original: handle.0.clone(),
                lit: materials.add(mat),
            });
        }
    }
}

pub fn animate(
    cabin:Res<crate::cockpit::Cabin>,
    inspection: Res<crate::engine::Inspection>,
    time: Res<Time>,
    mut state: ResMut<Service>,
    hood: Res<Hood>,
    mut nodes: Query<(&Part, &mut Transform, &mut Visibility)>,
    mut surfaces: Query<(&Highlight, &mut MeshMaterial3d<StandardMaterial>)>,
    mut hint: Query<(&mut Text, &mut Visibility), (With<Hint>, Without<Part>)>,
) {
    let direction = if state.removed { 1. } else { -1. };
    let t = (state.progress + direction * time.delta_secs() / 1.45).clamp(0., 1.);
    state.progress = t;
    let ease = |v: f32| {
        let v = v.clamp(0., 1.);
        v * v * (3. - 2. * v)
    };
    // Leave the tray vertically before crossing the apron. Move forward
    // clear of the hood strut before moving outboard (GLB Z-up).
    for (part, mut tr, mut visibility) in &mut nodes {
        match part {
            Part::Battery => {
                tr.translation = Vec3::new(
                    0.78 * ease((t - 0.39) / 0.28),
                    -0.23 * ease((t - 0.23) / 0.16) + 0.558 * ease((t - 0.59) / 0.22),
                    0.42 * ease(t / 0.26) - (0.42 + 0.6205 + 0.0254) * ease((t - 0.68) / 0.32),
                );
            }
            Part::Leads => {
                *visibility = if t > 0. {
                    Visibility::Hidden
                } else {
                    Visibility::Inherited
                }
            }
            Part::Tray => {}
        }
    }
    for (highlight, mut mat) in &mut surfaces {
        let wanted = if state.hover == Some(highlight.part) {
            &highlight.lit
        } else {
            &highlight.original
        };
        if mat.0 != *wanted {
            mat.0 = wanted.clone();
        }
    }
    let label = if cabin.active || inspection.active {
        ""
    } else if state.moving() {
        if state.removed {
            "Removing battery..."
        } else {
            "Installing battery..."
        }
    } else if state.hover.is_some() {
        if state.removed {
            "Battery   /   Click to install"
        } else {
            "Battery   /   Click to remove"
        }
    } else if state.removed {
        if hood.open {
            "Battery removed   /   Click tray or battery to install"
        } else {
            "Battery removed   /   Open hood to install"
        }
    } else if hood.open {
        "Hover over the battery   /   Click to remove"
    } else {
        ""
    };
    for (mut text, mut vis) in &mut hint {
        if text.0 != label {
            text.0 = label.to_owned();
        }
        *vis = if label.is_empty() {
            Visibility::Hidden
        } else {
            Visibility::Inherited
        };
    }
}
