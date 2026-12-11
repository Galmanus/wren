//! The door in the browser: the rule the Solana program runs, and the fingerprint of the rules text. No bindings generator.
use sha2::{Digest, Sha256};
use std::{cell::UnsafeCell, slice::from_raw_parts};

const ROOM: usize = 16 * 1024;
struct Shared(UnsafeCell<[u8; ROOM]>);
unsafe impl Sync for Shared {} // a page has one thread
static SHARED: Shared = Shared(UnsafeCell::new([0; ROOM]));

/// Where the page writes its text and reads the fingerprint.
#[no_mangle]
pub extern "C" fn room() -> *mut u8 {
    SHARED.0.get().cast()
}
#[no_mangle]
pub extern "C" fn room_len() -> usize {
    ROOM
}

/// Replaces the first `len` bytes with their SHA-256, 32 bytes. False when the text does not fit.
#[no_mangle]
pub extern "C" fn fingerprint(len: usize) -> bool {
    if len > ROOM {
        return false;
    }
    // SAFETY: one thread, len is inside the buffer, and the hash is finished before anything is written back
    unsafe {
        let hash = Sha256::digest(from_raw_parts(room(), len));
        std::ptr::copy_nonoverlapping(hash.as_ptr(), room(), hash.len());
    }
    true
}

/// `first` below zero means this is generation 0.
#[no_mangle]
pub extern "C" fn passes(total: u16, first: i32, margin_bps: u16, questions: u16) -> bool {
    skernel_rules::passes(total, u16::try_from(first).ok(), margin_bps, questions)
}
