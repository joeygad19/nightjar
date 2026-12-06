#[derive(Default)]
pub(super) struct Hold(Option<f64>);

impl Hold {
    pub(super) fn update(&mut self, now: f64, pressed: bool) -> f32 {
        if !pressed {
            self.0 = None;
            return 0.0;
        }
        let since = *self.0.get_or_insert(now);
        ((now - since) / 2.5).clamp(0.0, 1.0) as f32
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn short_hold_and_release_do_not_disconnect() {
        let mut hold = Hold::default();
        assert_eq!(hold.update(0.0, true), 0.0);
        assert!(hold.update(2.49, true) < 1.0);
        assert_eq!(hold.update(2.50, false), 0.0);
        assert_eq!(hold.update(3.0, true), 0.0);
    }

    #[test]
    fn continuous_hold_reaches_full_progress() {
        let mut hold = Hold::default();
        hold.update(10.0, true);
        assert_eq!(hold.update(11.25, true), 0.5);
        assert_eq!(hold.update(12.5, true), 1.0);
    }
}
