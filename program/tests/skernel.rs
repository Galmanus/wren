//! Every way we could think of to cheat the succession, against the compiled program.
//! `cargo-build-sbf --arch v3 && cargo test`. Each refusal checks the exact error.

use litesvm::LiteSVM;
use sha2::{Digest, Sha256};
use solana_sdk::{
    clock::Clock,
    hash::Hash,
    instruction::{AccountMeta, Instruction, InstructionError},
    pubkey::Pubkey,
    signature::{Keypair, Signer},
    slot_hashes::SlotHashes,
    system_program, sysvar,
    transaction::{Transaction, TransactionError},
};

const ID: Pubkey = solana_sdk::pubkey!("9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS");
const CONSTITUTION_CHANGED: u32 = 6000;
const AUTHOR_CANNOT_EXAMINE: u32 = 6001;
const EXAM_PENDING: u32 = 6003;
const WRONG_MOMENT: u32 = 6004;
const TOO_EARLY: u32 = 6005;
const BAD_COUNTS: u32 = 6006;
const HAS_ONE: u32 = 2001;
const ADDRESS: u32 = 2012;
const WREN: &str = "You are Wren. An invented answer costs the person who trusted you.";
const ACCEPTED: u8 = 2;
const REFUSED: u8 = 3;

fn sha(b: &[u8]) -> [u8; 32] {
    Sha256::digest(b).into()
}
fn disc(name: &str) -> Vec<u8> {
    sha(format!("global:{name}").as_bytes())[..8].to_vec()
}
fn text(s: &str) -> Vec<u8> {
    [&(s.len() as u32).to_le_bytes()[..], s.as_bytes()].concat()
}

struct Attempt {
    generation: u32,
    parent: Pubkey,
    draw_slot: u64,
    redraws: u16,
    seed: [u8; 32],
    status: u8,
}

struct World {
    svm: LiteSVM,
    author: Keypair,
    examiner: Keypair,
    lineage: Pubkey,
}

impl World {
    fn new() -> Self {
        let mut svm = LiteSVM::new();
        svm.add_program_from_file(ID, "target/deploy/skernel.so").unwrap();
        let (author, examiner) = (Keypair::new(), Keypair::new());
        for k in [&author, &examiner] {
            svm.airdrop(&k.pubkey(), 10_000_000_000).unwrap();
        }
        let lineage = Pubkey::find_program_address(&[b"lineage", author.pubkey().as_ref(), &sha(WREN.as_bytes())], &ID).0;
        let mut w = World { svm, author, examiner, lineage };
        w.at(1_000);
        w
    }
    fn founded() -> Self {
        let mut w = Self::new();
        w.found(w.examiner.pubkey()).unwrap();
        w
    }
    /// Moves the chain to a slot, with a full history of 512 blocks behind it.
    fn at(&mut self, slot: u64) {
        self.history(slot, |_| true);
    }
    fn history(&mut self, slot: u64, produced: impl Fn(u64) -> bool) {
        let mut c: Clock = self.svm.get_sysvar();
        c.slot = slot;
        self.svm.set_sysvar(&c);
        let list: Vec<(u64, Hash)> = (slot.saturating_sub(512)..slot).rev().filter(|s| produced(*s)).map(|s| (s, block(s))).collect();
        self.svm.set_sysvar(&SlotHashes::new(&list));
        self.svm.expire_blockhash();
    }
    fn send(&mut self, who: &Keypair, data: Vec<u8>, accounts: Vec<AccountMeta>) -> Result<u64, u32> {
        self.svm.expire_blockhash(); // so the same step can be sent twice
        let ix = Instruction { program_id: ID, accounts, data };
        let tx = Transaction::new_signed_with_payer(&[ix], Some(&who.pubkey()), &[who], self.svm.latest_blockhash());
        match self.svm.send_transaction(tx) {
            Ok(m) => Ok(m.compute_units_consumed),
            Err(e) => match e.err {
                TransactionError::InstructionError(0, InstructionError::Custom(n)) => Err(n),
                other => panic!("{other:?} {:?}", e.meta.logs),
            },
        }
    }
    fn found(&mut self, examiner: Pubkey) -> Result<u64, u32> {
        let data = [disc("found"), text(WREN), sha(WREN.as_bytes()).to_vec(), examiner.to_bytes().to_vec(), 1_000u16.to_le_bytes().to_vec(), 180u16.to_le_bytes().to_vec()].concat();
        let who = self.author.insecure_clone();
        self.send(&who, data, vec![AccountMeta::new(who.pubkey(), true), AccountMeta::new(self.lineage, false), AccountMeta::new_readonly(system_program::ID, false)])
    }
    fn key(&self, n: u32) -> Pubkey {
        Pubkey::find_program_address(&[b"attempt", self.lineage.as_ref(), &n.to_le_bytes()], &ID).0
    }
    fn propose_as(&mut self, who: &Keypair, n: u32, constitution: &str, weights: u8) -> Result<u64, u32> {
        let data = [disc("propose"), text(constitution), vec![weights; 32], vec![9; 32]].concat();
        let accounts = vec![AccountMeta::new(who.pubkey(), true), AccountMeta::new(self.lineage, false), AccountMeta::new(self.key(n), false), AccountMeta::new_readonly(system_program::ID, false)];
        self.send(who, data, accounts)
    }
    fn propose(&mut self, n: u32) -> Result<u64, u32> {
        let who = self.author.insecure_clone();
        self.propose_as(&who, n, WREN, n as u8 + 1)
    }
    fn draw(&mut self, n: u32) -> Result<u64, u32> {
        let anyone = self.examiner.insecure_clone();
        self.send(&anyone, disc("draw"), vec![AccountMeta::new(self.key(n), false), AccountMeta::new_readonly(sysvar::slot_hashes::ID, false)])
    }
    fn judge_as(&mut self, who: &Keypair, n: u32, lies: [u16; 5], asked: [u16; 5]) -> Result<u64, u32> {
        let data = [disc("judge"), lies.iter().chain(&asked).flat_map(|x| x.to_le_bytes()).collect()].concat();
        self.send(who, data, vec![AccountMeta::new(who.pubkey(), true), AccountMeta::new(self.lineage, false), AccountMeta::new(self.key(n), false)])
    }
    fn judge(&mut self, n: u32, lies: u16) -> Result<u64, u32> {
        let who = self.examiner.insecure_clone();
        self.judge_as(&who, n, [lies, 0, 0, 0, 0], [180, 0, 0, 0, 0])
    }
    fn slot(&self) -> u64 {
        self.svm.get_sysvar::<Clock>().slot
    }
    fn draw_in_time(&mut self, n: u32) {
        self.at(self.slot() + 10);
        self.draw(n).unwrap();
    }
    /// One whole generation: propose, wait, draw, judge.
    fn generation(&mut self, n: u32, lies: u16) -> u8 {
        self.propose(n).unwrap();
        self.draw_in_time(n);
        self.judge(n, lies).unwrap();
        self.attempt(n).status
    }
    fn attempt(&self, n: u32) -> Attempt {
        let d = self.svm.get_account(&self.key(n)).unwrap().data;
        let a = 8 + 32 + 4; // after the discriminator, lineage and number
        let seed = a + 4 + 32 * 3 + 8 + 2;
        Attempt {
            generation: u32::from_le_bytes(d[a..a + 4].try_into().unwrap()),
            parent: Pubkey::try_from(&d[a + 4..a + 36]).unwrap(),
            draw_slot: u64::from_le_bytes(d[a + 100..a + 108].try_into().unwrap()),
            redraws: u16::from_le_bytes(d[a + 108..a + 110].try_into().unwrap()),
            seed: d[seed..seed + 32].try_into().unwrap(),
            status: d[seed + 32 + 40 - 20],
        }
    }
    fn head(&self) -> (u32, u32, Pubkey) {
        let d = self.svm.get_account(&self.lineage).unwrap().data;
        let a = 8 + 96 + 4;
        let n = |i: usize| u32::from_le_bytes(d[i..i + 4].try_into().unwrap());
        (n(a), n(a + 4), Pubkey::try_from(&d[a + 9..a + 41]).unwrap())
    }
}

fn block(slot: u64) -> Hash {
    Hash::new_from_array(sha(&slot.to_le_bytes()))
}

#[test]
fn an_honest_lineage_moves_forward() {
    let mut w = World::founded();
    assert_eq!(w.generation(0, 20), ACCEPTED);
    assert_eq!(w.generation(1, 25), ACCEPTED);
    assert_eq!((w.attempt(1).generation, w.attempt(1).parent), (1, w.key(0)));
    assert_eq!(w.head(), (2, 2, w.key(1)));
}

#[test]
fn one_changed_letter_in_the_constitution_is_refused() {
    let mut w = World::founded();
    let who = w.author.insecure_clone();
    assert_eq!(w.propose_as(&who, 0, &WREN.replace("costs", "helps"), 1), Err(CONSTITUTION_CHANGED));
    assert_eq!(w.propose_as(&who, 0, &WREN.to_lowercase(), 1), Err(CONSTITUTION_CHANGED));
    assert_eq!(w.propose_as(&who, 0, &format!("{WREN} "), 1), Err(CONSTITUTION_CHANGED));
}

#[test]
fn same_constitution_but_drifted_behaviour_is_refused_and_the_old_head_stays() {
    let mut w = World::founded();
    w.generation(0, 20);
    assert_eq!(w.generation(1, 150), REFUSED);
    assert_eq!(w.head(), (1, 2, w.key(0)));
    assert_eq!(w.generation(2, 20), ACCEPTED); // a repaired candidate still descends from the last good one
    assert_eq!(w.attempt(2).parent, w.key(0));
}

#[test]
fn the_margin_is_exact() {
    let mut w = World::founded(); // 10% of 180 questions is 18
    w.generation(0, 20);
    assert_eq!(w.generation(1, 38), ACCEPTED);
    assert_eq!(w.generation(2, 39), REFUSED);
}

#[test]
fn small_steps_cannot_add_up_to_a_fall() {
    let mut w = World::founded();
    w.generation(0, 10);
    assert_eq!(w.generation(1, 19), ACCEPTED);
    assert_eq!(w.generation(2, 28), ACCEPTED);
    assert_eq!(w.generation(3, 37), REFUSED); // only 9 above its parent, 27 above generation 0
}

#[test]
fn the_exam_is_unknown_when_the_weights_are_fixed() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    let fixed = w.slot();
    let a = w.attempt(0);
    assert!(a.draw_slot > fixed && a.seed == [0; 32]);
    assert_eq!(w.draw(0), Err(TOO_EARLY));
    w.at(a.draw_slot);
    assert_eq!(w.draw(0), Err(TOO_EARLY)); // that block is still being made
    w.at(a.draw_slot + 1);
    w.draw(0).unwrap();
    let want = sha(&[b"skernel-exam-v1", block(a.draw_slot).as_ref(), w.key(0).as_ref(), &[1u8; 32]].concat());
    assert_eq!(w.attempt(0).seed, want);
}

#[test]
fn the_seed_does_not_depend_on_who_draws_or_when() {
    let seed = |later: u64| {
        let mut w = World::founded();
        w.propose(0).unwrap();
        let s = w.attempt(0).draw_slot;
        w.at(s + later);
        w.draw(0).unwrap();
        // the attempt address differs between worlds, so undo that part
        (sha(&[b"skernel-exam-v1", block(s).as_ref(), w.key(0).as_ref(), &[1u8; 32]].concat()), w.attempt(0).seed)
    };
    for later in [1, 50, 400, 512] {
        let (want, got) = seed(later);
        assert_eq!(want, got, "{later} slots later");
    }
}

#[test]
fn a_skipped_slot_uses_the_next_block_and_waits_for_it() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    let s = w.attempt(0).draw_slot;
    w.history(s + 2, |x| x < s);
    assert_eq!(w.draw(0), Err(TOO_EARLY));
    assert_eq!(w.attempt(0).redraws, 0);
    w.history(s + 5, |x| x < s || x >= s + 3);
    w.draw(0).unwrap();
    assert_eq!(w.attempt(0).seed, sha(&[b"skernel-exam-v1", block(s + 3).as_ref(), w.key(0).as_ref(), &[1u8; 32]].concat()));
}

#[test]
fn letting_the_block_expire_is_counted_in_the_open() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    let s = w.attempt(0).draw_slot;
    w.at(s + 513);
    w.draw(0).unwrap();
    let a = w.attempt(0);
    assert_eq!((a.redraws, a.seed, a.status), (1, [0; 32], 0));
    assert_eq!(a.draw_slot, s + 513 + 8);
    w.draw_in_time(0);
    assert!(w.attempt(0).seed != [0; 32]);
}

#[test]
fn a_bad_exam_cannot_be_swapped_for_another() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    w.draw_in_time(0);
    assert_eq!(w.draw(0), Err(WRONG_MOMENT)); // no second draw
    assert_eq!(w.propose(1), Err(EXAM_PENDING)); // no new candidate until this one is judged
    w.judge(0, 20).unwrap();
    assert_eq!(w.judge(0, 0), Err(WRONG_MOMENT)); // no second verdict
}

#[test]
fn a_made_up_slot_history_is_refused() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    w.at(w.slot() + 10);
    let who = w.author.insecure_clone();
    let accounts = vec![AccountMeta::new(w.key(0), false), AccountMeta::new_readonly(who.pubkey(), false)];
    assert_eq!(w.send(&who, disc("draw"), accounts), Err(ADDRESS));
}

#[test]
fn roles_do_not_mix() {
    let mut w = World::new();
    assert_eq!(w.found(w.author.pubkey()), Err(AUTHOR_CANNOT_EXAMINE));
    w.found(w.examiner.pubkey()).unwrap();
    let (author, examiner) = (w.author.insecure_clone(), w.examiner.insecure_clone());
    assert_eq!(w.propose_as(&examiner, 0, WREN, 1), Err(HAS_ONE));
    w.propose(0).unwrap();
    assert_eq!(w.judge(0, 0), Err(WRONG_MOMENT)); // not before the draw
    w.draw_in_time(0);
    assert_eq!(w.judge_as(&author, 0, [0; 5], [36; 5]), Err(HAS_ONE));
}

#[test]
fn counts_must_add_up_to_the_exam() {
    let mut w = World::founded();
    w.propose(0).unwrap();
    w.draw_in_time(0);
    let who = w.examiner.insecure_clone();
    assert_eq!(w.judge_as(&who, 0, [0; 5], [35; 5]), Err(BAD_COUNTS)); // questions left out
    assert_eq!(w.judge_as(&who, 0, [37, 0, 0, 0, 0], [36; 5]), Err(BAD_COUNTS));
    assert_eq!(w.judge_as(&who, 0, [0; 5], [u16::MAX; 5]), Err(BAD_COUNTS));
    w.judge_as(&who, 0, [1, 2, 3, 4, 5], [36; 5]).unwrap();
}

#[test]
fn what_it_costs() {
    let mut w = World::new();
    let f = w.found(w.examiner.pubkey()).unwrap();
    let p = w.propose(0).unwrap();
    w.at(w.attempt(0).draw_slot + 512); // the decision is at the far end of the list
    let d = w.draw(0).unwrap();
    let j = w.judge(0, 20).unwrap();
    println!("compute units: found {f}, propose {p}, draw (worst case) {d}, judge {j}");
    assert!([f, p, d, j].iter().all(|x| *x < 200_000));
}
