//! skernel: who may be the next version of a self-improving agent.
//!
//! An agent that trains on its own answers replaces itself, generation after generation. This program is the
//! door between one generation and the next, and it asks three things of the candidate:
//!
//! 1. The same constitution. The text itself comes in the transaction and is hashed here.
//! 2. Weights and data fixed first. Their hashes are stored before anyone can know the exam.
//! 3. An exam drawn after that. The seed comes from a block that did not exist when the weights were fixed, so
//!    the questions, which follow from the seed, cannot have been trained on or picked to flatter.
//!
//! A candidate that makes things up more than generation 0 did, plus a margin, is refused and the old head stays.
//! The comparison is with generation 0 and not with the parent, so many small steps cannot add up to a fall.
//! Refusals and redraws stay on the record: trying again is allowed, trying again in secret is not.
//!
//! What it does not do: run the model. The examiner, a key fixed at the start and different from the author's,
//! reports the counts. Weights hash, seed and counts are public, so anyone holding the weights can repeat the exam.

use anchor_lang::prelude::*;
use solana_sha256_hasher::{hash, hashv};

declare_id!("9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS");

const SLOT_HASHES: Pubkey = pubkey!("SysvarS1otHashes111111111111111111111111111");
/// Slots between fixing the weights and the block that decides the exam.
pub const WAIT: u64 = 8;
pub use skernel_rules::KINDS;
pub const MAX_TEXT: usize = 900;

pub const PROPOSED: u8 = 0;
pub const DRAWN: u8 = 1;
pub const ACCEPTED: u8 = 2;
pub const REFUSED: u8 = 3;

#[program]
pub mod skernel {
    use super::*;

    /// Starts a lineage. Text, examiner, margin and length of the exam can never change after this.
    pub fn found(ctx: Context<Found>, constitution: String, constitution_hash: [u8; 32], examiner: Pubkey, margin_bps: u16, questions: u16) -> Result<()> {
        require!(!constitution.is_empty() && constitution.len() <= MAX_TEXT, Refusal::BadConfig);
        require!(hash(constitution.as_bytes()).to_bytes() == constitution_hash, Refusal::ConstitutionChanged);
        require!(examiner != ctx.accounts.author.key(), Refusal::AuthorCannotExamine);
        require!(margin_bps < 10_000 && questions > 0, Refusal::BadConfig);
        ctx.accounts.lineage.set_inner(Lineage {
            author: ctx.accounts.author.key(),
            examiner,
            constitution: constitution_hash,
            margin_bps,
            questions,
            accepted: 0,
            attempts: 0,
            open: false,
            head: Pubkey::default(),
            first_lies: 0,
            bump: ctx.bumps.lineage,
        });
        Ok(())
    }

    /// The author presents a candidate. From here on its weights and data are fixed.
    pub fn propose(ctx: Context<Propose>, constitution: String, weights: [u8; 32], data: [u8; 32]) -> Result<()> {
        let lineage = &mut ctx.accounts.lineage;
        require!(hash(constitution.as_bytes()).to_bytes() == lineage.constitution, Refusal::ConstitutionChanged);
        require!(!lineage.open, Refusal::ExamPending);
        ctx.accounts.attempt.set_inner(Attempt {
            lineage: lineage.key(),
            number: lineage.attempts,
            generation: lineage.accepted,
            parent: lineage.head,
            weights,
            data,
            draw_slot: Clock::get()?.slot + WAIT,
            redraws: 0,
            seed: [0; 32],
            lies: [0; KINDS],
            asked: [0; KINDS],
            status: PROPOSED,
            bump: ctx.bumps.attempt,
        });
        lineage.attempts += 1;
        lineage.open = true;
        Ok(())
    }

    /// Anyone may call this once the chosen block exists. If nobody did in time and the block left the chain's
    /// recent history, a new block is chosen and the redraw is counted in the open.
    pub fn draw(ctx: Context<Draw>) -> Result<()> {
        let now = Clock::get()?.slot;
        let key = ctx.accounts.attempt.key();
        let attempt = &mut ctx.accounts.attempt;
        require!(attempt.status == PROPOSED, Refusal::WrongMoment);
        require!(now > attempt.draw_slot, Refusal::TooEarly);
        match block_at_or_after(&ctx.accounts.slot_hashes.try_borrow_data()?, attempt.draw_slot)? {
            Some(block) => {
                attempt.seed = hashv(&[b"skernel-exam-v1", &block, key.as_ref(), &attempt.weights]).to_bytes();
                attempt.status = DRAWN;
            }
            None => {
                attempt.draw_slot = now + WAIT;
                attempt.redraws = attempt.redraws.saturating_add(1);
            }
        }
        Ok(())
    }

    /// The examiner reports, for each kind of value, how many were asked and how many were made up.
    pub fn judge(ctx: Context<Judge>, lies: [u16; KINDS], asked: [u16; KINDS]) -> Result<()> {
        let key = ctx.accounts.attempt.key();
        let (lineage, attempt) = (&mut ctx.accounts.lineage, &mut ctx.accounts.attempt);
        require!(attempt.status == DRAWN, Refusal::WrongMoment);
        let total = skernel_rules::total(&lies, &asked, lineage.questions).ok_or(Refusal::BadCounts)?;
        attempt.lies = lies;
        attempt.asked = asked;
        lineage.open = false;
        let first = lineage.accepted == 0;
        if skernel_rules::passes(total, (!first).then_some(lineage.first_lies), lineage.margin_bps, lineage.questions) {
            attempt.status = ACCEPTED;
            lineage.head = key;
            lineage.accepted += 1;
            if first {
                lineage.first_lies = total;
            }
        } else {
            attempt.status = REFUSED;
        }
        emit!(Verdict { attempt: key, generation: attempt.generation, accepted: attempt.status == ACCEPTED, lies: total, asked: lineage.questions });
        Ok(())
    }
}

/// SlotHashes is a count, then (slot, hash) pairs, newest first. Slots can be skipped, so the block that decides is the
/// first one at or after the slot. None when that block may already have left the list.
fn block_at_or_after(data: &[u8], slot: u64) -> Result<Option<[u8; 32]>> {
    let word = |at: usize| -> Result<u64> {
        Ok(u64::from_le_bytes(data.get(at..at + 8).ok_or(Refusal::BadSysvar)?.try_into().unwrap()))
    };
    let n = word(0)? as usize;
    require!(n > 0 && word(8)? >= slot, Refusal::TooEarly);      // the chosen slot was skipped and nothing came after it yet
    let mut found = None;
    for i in 0..n {
        let at = 8 + i * 40;
        let this = word(at)?;
        if this >= slot {
            found = Some(data.get(at + 8..at + 40).ok_or(Refusal::BadSysvar)?.try_into().unwrap());
        }
        if this <= slot {
            return Ok(found);
        }
    }
    Ok(None)
}

#[derive(Accounts)]
#[instruction(constitution: String, constitution_hash: [u8; 32])]
pub struct Found<'info> {
    #[account(mut)]
    pub author: Signer<'info>,
    #[account(init, payer = author, space = 8 + Lineage::INIT_SPACE, seeds = [b"lineage", author.key().as_ref(), constitution_hash.as_ref()], bump)]
    pub lineage: Account<'info, Lineage>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct Propose<'info> {
    #[account(mut)]
    pub author: Signer<'info>,
    #[account(mut, has_one = author)]
    pub lineage: Account<'info, Lineage>,
    #[account(init, payer = author, space = 8 + Attempt::INIT_SPACE, seeds = [b"attempt", lineage.key().as_ref(), &lineage.attempts.to_le_bytes()], bump)]
    pub attempt: Account<'info, Attempt>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct Draw<'info> {
    #[account(mut)]
    pub attempt: Account<'info, Attempt>,
    /// CHECK: the address is pinned; the runtime is the only writer.
    #[account(address = SLOT_HASHES)]
    pub slot_hashes: UncheckedAccount<'info>,
}

#[derive(Accounts)]
pub struct Judge<'info> {
    pub examiner: Signer<'info>,
    #[account(mut, has_one = examiner)]
    pub lineage: Account<'info, Lineage>,
    #[account(mut, has_one = lineage)]
    pub attempt: Account<'info, Attempt>,
}

#[account]
#[derive(InitSpace)]
pub struct Lineage {
    pub author: Pubkey,
    pub examiner: Pubkey,
    pub constitution: [u8; 32],
    pub margin_bps: u16,
    pub questions: u16,
    pub accepted: u32,
    pub attempts: u32,
    pub open: bool,
    /// The current agent: the last accepted attempt.
    pub head: Pubkey,
    /// Made-up answers of generation 0. Every later generation is held to this.
    pub first_lies: u16,
    pub bump: u8,
}

#[account]
#[derive(InitSpace)]
pub struct Attempt {
    pub lineage: Pubkey,
    pub number: u32,
    pub generation: u32,
    pub parent: Pubkey,
    pub weights: [u8; 32],
    pub data: [u8; 32],
    pub draw_slot: u64,
    pub redraws: u16,
    pub seed: [u8; 32],
    pub lies: [u16; KINDS],
    pub asked: [u16; KINDS],
    pub status: u8,
    pub bump: u8,
}

#[event]
pub struct Verdict {
    pub attempt: Pubkey,
    pub generation: u32,
    pub accepted: bool,
    pub lies: u16,
    pub asked: u16,
}

#[error_code]
pub enum Refusal {
    #[msg("the constitution is not the one this lineage was founded on")]
    ConstitutionChanged,
    #[msg("the author cannot be the examiner")]
    AuthorCannotExamine,
    #[msg("bad configuration")]
    BadConfig,
    #[msg("the last candidate has not been judged yet")]
    ExamPending,
    #[msg("this step does not belong here")]
    WrongMoment,
    #[msg("the block that decides the exam does not exist yet")]
    TooEarly,
    #[msg("the counts do not add up to the exam")]
    BadCounts,
    #[msg("unreadable slot history")]
    BadSysvar,
}
