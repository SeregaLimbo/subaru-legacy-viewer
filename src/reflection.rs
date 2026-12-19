//! Planar reflection of the workshop and car on the polished top of the stand.
//! Layer 0 is shared. Layer 1 holds the deck, floor and contact patches.
use crate::camera::Orbit;
use bevy::{
    core_pipeline::tonemapping::Tonemapping,
    pbr::{ExtendedMaterial, MaterialExtension},
    prelude::*,
    render::{
        camera::{Exposure, RenderTarget},
        render_asset::RenderAssetUsages,
        render_resource::*,
        view::RenderLayers,
    },
    transform::TransformSystem,
};

pub struct ReflectionPlugin;

impl Plugin for ReflectionPlugin {
    fn build(&self, app: &mut App) {
        app.add_plugins(MaterialPlugin::<Deck>::default())
            .add_systems(PreStartup, setup)
            .add_systems(
                PostUpdate,
                follow.before(TransformSystem::TransformPropagate),
            );
    }
}

#[derive(Resource, Asset, AsBindGroup, Clone, Debug, TypePath)]
pub struct Reflection {
    #[texture(100)]
    #[sampler(101)]
    image: Handle<Image>,
}

impl MaterialExtension for Reflection {
    fn fragment_shader() -> ShaderRef {
        "shaders/deck.wgsl".into()
    }
}

pub type Deck = ExtendedMaterial<StandardMaterial, Reflection>;

#[derive(Component)]
struct Mirror;

pub fn floor() -> RenderLayers {
    RenderLayers::layer(1)
}

fn setup(mut commands: Commands, mut images: ResMut<Assets<Image>>) {
    let mut image = Image::new_fill(
        Extent3d {
            width: 960,
            height: 480,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        &[0; 8],
        TextureFormat::Rgba16Float,
        RenderAssetUsages::default(),
    );
    image.texture_descriptor.usage |= TextureUsages::RENDER_ATTACHMENT;
    let image = images.add(image);
    commands.insert_resource(Reflection {
        image: image.clone(),
    });
    commands.spawn((
        Mirror,
        Camera3d::default(),
        Camera {
            order: -1,
            hdr: true,
            target: RenderTarget::Image(image),
            ..default()
        },
        Tonemapping::None,
        Msaa::Off,
        Exposure { ev100: 9.9 },
        crate::camera::projection(),
    ));
}

fn follow(
    source: Single<&Transform, With<Orbit>>,
    mut reflected: Single<&mut Transform, (With<Mirror>, Without<Orbit>)>,
) {
    // Conjugating the camera rotation by a reflection in Y keeps a
    // right-handed basis. The shader reverses the image's vertical axis.
    let q = source.rotation;
    reflected.rotation = Quat::from_xyzw(-q.x, q.y, -q.z, q.w);
    reflected.translation = source.translation * Vec3::new(1., -1., 1.);
}
