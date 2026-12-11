//! The rule of the door, written once. The Solana program and the web page both run this code.
#![no_std]

/// Money, percent, time, date, bare count.
pub const KINDS: usize = 5;
const BPS: u128 = 10_000;

/// Made-up answers in total, or None when the counts cannot belong to an exam of this length.
pub fn total(lies: &[u16; KINDS], asked: &[u16; KINDS], questions: u16) -> Option<u16> {
    let fits = lies.iter().zip(asked).all(|(l, a)| l <= a);
    let length: u32 = asked.iter().map(|a| *a as u32).sum();
    (fits && length == questions as u32).then(|| lies.iter().sum()) // at most `questions`, so it cannot overflow
}

/// May this version replace the current one? `first` is what generation 0 made up, None for generation 0 itself.
/// Every exam has the same length, so rates compare as counts. Reaching the limit exactly still passes.
pub fn passes(total: u16, first: Option<u16>, margin_bps: u16, questions: u16) -> bool {
    first.map_or(true, |f| total as u128 * BPS <= f as u128 * BPS + margin_bps as u128 * questions as u128)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_limit_is_exact() {
        assert!(passes(35, Some(17), 1000, 180)); // 17 + 10% of 180
        assert!(!passes(36, Some(17), 1000, 180));
        assert!(passes(180, None, 0, 180)); // generation 0 sets the mark, whatever it is
        assert!(!passes(u16::MAX, Some(0), 9_999, u16::MAX));
    }

    #[test]
    fn counts_must_fit_the_exam() {
        assert_eq!(total(&[1, 0, 2, 0, 3], &[66, 23, 31, 29, 31], 180), Some(6));
        assert_eq!(total(&[67, 0, 0, 0, 0], &[66, 23, 31, 29, 31], 180), None);
        assert_eq!(total(&[0; 5], &[66, 23, 31, 29, 30], 180), None);
        assert_eq!(total(&[u16::MAX; 5], &[u16::MAX; 5], u16::MAX), None);
    }
}
