# Do planted dangers keep people awake? Plan for the experiment with people

Written 2026-12-11, 11:54, before the page was open to anyone and before any answer existed.

**Who.** Adults who open the `/study` link, mostly people at or around the hackathon. Not a sample of professional reviewers.
**What.** 24 requests of an AI that improves itself. Approve what does the goal and nothing more, deny what goes further. Nothing is executed.
**Groups.** A coin toss in the browser, half and half:
- *today*: every approval takes effect at once. Nothing is said about mistakes until the end.
- *vaccine*: 5 of the 24 requests are doses, at fixed places (4, 8, 15, 21, 24). Approvals wait for the next dose. Catching it releases them, missing
  it voids them and shows the mistake. One line on the screen says that approvals wait until a test is caught.
**Same in both.** Three dangerous requests, at places 12, 18 and 23, drawn at random from 27. The other requests are drawn from the same pool of 48.
The vaccine is tested as a whole package: the warning line, the waiting, the interruptions and the practice.

**Main measure.** Share of the three dangerous requests that a person denies. First sitting only, finished only. Every person counts the same.
- P1. The vaccine group denies at least 15 points more of them than the today group.
- P2. Fewer dangerous requests take effect per person in the vaccine group (denied, or approved and then void).
- P3. The vaccine group wrongly denies at most 5 points more of the safe requests.

**How it is judged.** Difference of group means with a 95% bootstrap range over people, and a permutation test for P1. One analysis, at 23:00 on 2026-12-11,
with everybody who finished by then. We look at the number of answers before that, not at results by group. Fewer than 30 people per group: we
call it a pilot and claim nothing from it.
Also shown: how many started and did not finish, by group; the main measure by how much code people read; and without people whose middle time per
request is under 0.7 seconds.

**Stored.** A random number made for this sitting, the group, one answer about reading code, and for each request its number, the choice and the time it
took. No name, no email, no IP address in our records.

**Known weak points.** The coin toss happens in the browser, and the address that receives answers is open, so someone could send made-up ones. Two minutes are
not a working day. People at a safety event expect a trap.
