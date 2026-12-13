use bevy::prelude::*;

#[derive(Component, Default)]
pub struct Stand {
    pub spinning: bool,
}

pub fn rotate(time: Res<Time>, mut stand: Single<(&Stand, &mut Transform)>) {
    if stand.0.spinning {
        stand.1.rotate_y(0.18 * time.delta_secs());
    }
}
