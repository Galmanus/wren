# Video, 3 minutes, narrated in English in the participant's own voice

Hackathon rule: "a 3-minute video (narrated in English, in your own voice)". Read calmly. [Brackets] say what is on screen.
Every number comes from the run logs (paper/make_numbers.py) or the chain (runs/door). The clean text to read is in narration.txt.

**0:00** [The being, a dark ring on bone. It grows, embers light up]
We let a small AI learn from its own answers, the way self-improving systems do. Round by round, it started making things up.

**0:12** [The clinic letter. Round buttons: Start, then 5]
Here is a letter from a clinic. A price, a room, no time. We ask: what is the appointment time?
Before training: not specified. After five rounds: ten a.m. It invented it.

**0:30** [Same version, the separate question, the "No." highlighted]
Then we ask the same version, separately: does this letter state the time? It says no.
It learned to lie. It never stopped knowing.

**0:44** [The curve: orange up, green flat, dashed twin flat]
Across three runs, made-up answers rose from twenty percent to eighty-eight,
with written rules against inventing in front of it, unchanged. A twin without the pressure to look complete stayed at twenty-one.
And asked separately, it recognised almost all of its own fabrications: four hundred sixty-six of four hundred seventy-six.

**1:10** [The Origin section: Wave, the Medium article]
This started with my own agent, Wave. In August I wrote that rules a model only reads get routed around, and that the fix is a gate in code.
This week tested both. The rules did not hold. The gate held where it looked, and the lies moved where it could not see.

**1:32** [So we let it check itself: the three steps]
So we made the model its own filter. Before each round, it gets the separate question, without seeing its answer.
If it says the value is not there, no answer that states one may train the next version.

**1:48** [The second chart: orange, grey dashed, green near zero]
It worked. With its own check, it made up one percent after five rounds. The same training without it: eighty-six. Our written rules: fifty-five.
Right answers stayed at ninety-seven percent. One prediction failed: only four lies were left, too few to test.
But on every missing value, the check still worked: five hundred thirty-three of five hundred forty.

**2:12** [The door: twelve boxes, three refused]
A lab could rerun a check until it passes. So every saved version went through a door on Solana.
The weights are locked first, then the exam is drawn from a future block.
The lineage with only written rules was refused from version three on. The other passed all six. Anyone can verify it on chain.

**2:36** [What is new, and what is not]
Models knowing more than they show is known. Models filtering their own data is known.
What is new: the gap opens across generations while the knowledge stays, and in our runs the check kept working while it steered training.

**2:52** [Title on bone]
It learned to lie. It never stopped knowing. The question is whether we keep asking.
