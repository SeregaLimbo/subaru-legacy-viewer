//! Repeatable, seamless workshop surfaces. Build the tile once, including its
//! mip chain so fine grain and pores don't sparkle as the camera moves.
use bevy::{
    image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor},
    math::Affine2,
    prelude::*,
    render::{render_asset::RenderAssetUsages, render_resource::*},
};

const SIZE: usize = 512;

fn hash(x: usize, y: usize) -> f32 {
    let mut h = (x as u32).wrapping_mul(0x9e3779b9) ^ (y as u32).wrapping_mul(0x517cc1b7);
    h = (h ^ (h >> 16)).wrapping_mul(0x7feb352d);
    h = (h ^ (h >> 15)).wrapping_mul(0x846ca68b);
    (h ^ (h >> 16)) as f32 / u32::MAX as f32 - 0.5
}

fn noise(x: usize, y: usize, step: usize) -> f32 {
    let period = SIZE / step;
    let u = x / step;
    let v = y / step;
    let w = (u + 1) % period;
    let h = (v + 1) % period;
    let smooth = |i: usize| {
        let a = (i % step) as f32 / step as f32;
        a * a * (3. - 2. * a)
    };
    hash(u, v)
        .lerp(hash(w, v), smooth(x))
        .lerp(hash(u, h).lerp(hash(w, h), smooth(x)), smooth(y))
}

fn texture(
    images: &mut Assets<Image>,
    mut pixels: Vec<u8>,
    format: TextureFormat,
) -> Handle<Image> {
    let mut base = 0;
    let mut len = SIZE;
    while len > 1 {
        let next = pixels.len();
        for j in (0..len).step_by(2) {
            for i in (0..len).step_by(2) {
                for k in 0..4 {
                    let p = base + 4 * (j * len + i) + k;
                    let sum = pixels[p] as u16
                        + pixels[p + 4] as u16
                        + pixels[p + 4 * len] as u16
                        + pixels[p + 4 * len + 4] as u16;
                    pixels.push(((sum + 2) / 4) as u8);
                }
            }
        }
        base = next;
        len /= 2;
    }
    let mut img = Image::new_fill(
        Extent3d {
            width: SIZE as u32,
            height: SIZE as u32,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        &[0; 4],
        format,
        RenderAssetUsages::default(),
    );
    img.texture_descriptor.mip_level_count = SIZE.ilog2() + 1;
    img.data = pixels;
    img.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        min_filter: ImageFilterMode::Linear,
        mag_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear,
        anisotropy_clamp: 4,
        ..default()
    });
    images.add(img)
}

pub struct Finish {
    tint: Handle<Image>,
    normal: Handle<Image>,
    roughness: Handle<Image>,
}

// Backlit workshop glass. The sky darkens towards the sill, with a blurred
// silhouette on the other side of the glass and a slight falloff at the seals.
pub fn glazing(images: &mut Assets<Image>) -> Handle<Image> {
    let mut pixels = Vec::with_capacity(SIZE * SIZE * 6);
    for y in 0..SIZE {
        let v = y as f32 / SIZE as f32;
        for x in 0..SIZE {
            let u = x as f32 / SIZE as f32;
            let edge = (u * (1. - u) * v * (1. - v) * 16.).powf(0.25);
            let sky = 0.5 + 0.5 * (9. * (0.65 - v) + noise(x, y, 128)).tanh();
            let light = 0.085 + 0.72 * sky * edge + 0.12 * noise(x, y, 64) + 0.063 * hash(x, y);
            let val = (255. * light) as u8;
            pixels.extend([val, val, val, 255]);
        }
    }
    texture(images, pixels, TextureFormat::Rgba8Unorm)
}

// On the fixed garage floor, soften the light at the junctions with the
// walls, workbenches and steel pedestal. The tile does not rotate with the car.
pub fn floor_shade(images: &mut Assets<Image>) -> StandardMaterial {
    let mut pixels = Vec::with_capacity(SIZE * SIZE * 6);
    let distance = |i| (32. * (i as f32 + 0.5) / SIZE as f32 - 16.).abs();
    for j in 0..SIZE {
        for i in 0..SIZE {
            let x = distance(i);
            let z = distance(j);
            let wall = 0.94 * ((x.max(z) - 14.43) * 1.65).exp();
            let rim = 0.92 * ((3.14 - x.hypot(z)) * 6.).exp();
            let shadow = wall.max(rim).min(1.);
            pixels.extend([0, 0, 0, (255. * shadow) as u8]);
        }
    }
    StandardMaterial {
        base_color_texture: Some(texture(images, pixels, TextureFormat::Rgba8Unorm)),
        alpha_mode: AlphaMode::Blend,
        unlit: true,
        ..default()
    }
}

impl Finish {
    pub fn new(images: &mut Assets<Image>) -> Self {
        let mut tint = Vec::with_capacity(SIZE * SIZE * 6);
        let mut normal = Vec::with_capacity(tint.capacity());
        let mut roughness = Vec::with_capacity(tint.capacity());
        let mut height = Vec::with_capacity(SIZE * SIZE);
        for y in 0..SIZE {
            for x in 0..SIZE {
                let mottling = noise(x, y, 128) * 0.46
                    + noise(x, y, 64) * 0.29
                    + noise(x, y, 16) * 0.18
                    + noise(x, y, 4) * 0.14;
                let grain = hash(x, y);
                let pits = if grain < -0.487 { 0.20 } else { 0. };
                let value = (211. + mottling * 85. + grain * 24. - pits * 100.) as u8;
                tint.extend([value, value, value, 255]);
                roughness.extend([
                    255,
                    (197. + mottling * 95. + grain * 44. + pits * 75.) as u8,
                    255,
                    255,
                ]);
                height.push(mottling + grain * 0.055 - pits);
            }
        }
        for y in 0..SIZE {
            for x in 0..SIZE {
                let at = |i, j| height[(j % SIZE) * SIZE + i % SIZE];
                let dx = at(x + 1, y) - at(x + SIZE - 1, y);
                let dy = at(x, y + 1) - at(x, y + SIZE - 1);
                normal.extend([(128. - dx * 35.) as u8, (128. + dy * 35.) as u8, 255, 255]);
            }
        }
        Self {
            tint: texture(images, tint, TextureFormat::Rgba8UnormSrgb),
            normal: texture(images, normal, TextureFormat::Rgba8Unorm),
            roughness: texture(images, roughness, TextureFormat::Rgba8Unorm),
        }
    }
    pub fn material(
        &self,
        color: Color,
        repeat: Vec2,
        roughness: f32,
        metallic: f32,
    ) -> StandardMaterial {
        StandardMaterial {
            base_color: color,
            base_color_texture: Some(self.tint.clone()),
            normal_map_texture: Some(self.normal.clone()),
            metallic_roughness_texture: Some(self.roughness.clone()),
            uv_transform: Affine2::from_scale(repeat),
            perceptual_roughness: roughness,
            metallic,
            ..default()
        }
    }
}
