//! Extra surface response for the car. Keep the GLB's materials available
//! to other glTF tools and only augment the painted panels and clear lenses.
use bevy::{
    gltf::GltfMaterialName,
    pbr::{ExtendedMaterial, MaterialExtension},
    prelude::*,
    render::render_resource::{AsBindGroup, ShaderRef},
};
use std::collections::HashMap;

#[derive(Asset, AsBindGroup, TypePath, Clone, Debug)]
pub struct Coating {
    #[uniform(100)]
    glass: u32,
}

impl MaterialExtension for Coating {
    fn fragment_shader() -> ShaderRef {
        "shaders/coating.wgsl".into()
    }
}

pub type Finish = ExtendedMaterial<StandardMaterial, Coating>;

pub fn apply(
    mut commands: Commands,
    added: Query<
        (Entity, &GltfMaterialName, &MeshMaterial3d<StandardMaterial>),
        Added<GltfMaterialName>,
    >,
    original: Res<Assets<StandardMaterial>>,
    mut finishes: ResMut<Assets<Finish>>,
    mut cache: Local<HashMap<AssetId<StandardMaterial>, Handle<Finish>>>,
) {
    for (entity, name, handle) in &added {
        let paint = name.0.starts_with("remapsultanbody");
        if !paint
            && !matches!(
                name.0.as_str(),
                "Windshield" | "Glass_a__env_15_spec_trans" | "Clear polycarbonate"
            )
        {
            continue;
        }
        let Some(material) = original.get(handle.id()) else {
            continue;
        };
        let finish = cache.entry(handle.id()).or_insert_with(|| {
            let mut base = material.clone();
            if paint {
                base.clearcoat = 0.9;
                base.clearcoat_perceptual_roughness = 0.105;
                base.perceptual_roughness = 0.29;
                base.metallic = 0.63;
            }
            finishes.add(Finish {
                base,
                extension: Coating {
                    glass: u32::from(!paint),
                },
            })
        });
        commands
            .entity(entity)
            .remove::<MeshMaterial3d<StandardMaterial>>()
            .insert(MeshMaterial3d(finish.clone()));
    }
}
