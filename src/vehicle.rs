use bevy::prelude::*;

// Metres, measured from the contact plane, front faces +Z.
pub const HALF: Vec3 = Vec3::new(1.09, 0.75, 2.38);

pub fn load(parent: &mut ChildBuilder, server: &AssetServer) {
    crate::lift::lights(parent);
    parent.spawn((
        crate::lift::Car,
        Name::new("Vehicle"),
        SceneRoot(server.load(GltfAssetLabel::Scene(0).from_asset("car.glb"))),
    ));
}
