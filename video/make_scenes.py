"""Builds scenes.json: the site beats, timed from estimate.json (narration words at 140 a minute), with a caption per beat.
The caption is drawn by the page itself and faded on the page's clock, which capture.cjs advances one frame at a time."""
import json
CAP = ("(()=>{let c=document.getElementById('vcap');if(!c){c=document.createElement('div');c.id='vcap';"
       "c.style.cssText='position:fixed;left:50%;bottom:26px;width:min(1080px,88vw);background:rgba(16,18,17,.9);color:#f4f4f2;"
       "border-radius:14px;padding:13px 24px 15px;font-size:21px;line-height:1.4;font-weight:500;z-index:99999;box-shadow:0 12px 32px rgba(0,0,0,.22)';"
       "document.body.appendChild(c)}const k=__K__,t=__T__;if(!t){c.style.display='none';return}c.style.display='block';"
       "c.innerHTML=(k?'<div style=\"font-size:12.5px;letter-spacing:.14em;font-weight:700;color:#7fd8b9;margin-bottom:4px\">'+k+'</div>':'')+t;"
       "const t0=performance.now();const f=n=>{const q=Math.min(1,(n-t0)/450);c.style.opacity=q;"
       "c.style.transform='translateX(-50%) translateY('+(10*(1-q))+'px)';if(q<1)requestAnimationFrame(f)};c.style.opacity=0;requestAnimationFrame(f)})()")
cap = lambda k, t: {"js": CAP.replace("__K__", json.dumps(k)).replace("__T__", json.dumps(t))}
def at(s, **a): return {"at": s, **a}
WAVE = "[...document.querySelectorAll('p')].find(p=>p.textContent.includes('rules come from Wave')).id='wave'"
S = [
 {"name": "being", "scroll": "body", "offset": 0, "glide": 0.1, "do": [at(0, js="feel(0, true)"), at(0.2, **cap("SELF-IMPROVEMENT", "A small model (Qwen2.5-1.5B) trains on its own answers, five rounds in a row.")),
   at(2, js="feel(1)"), at(4, js="feel(2)"), at(6, js="feel(3)"), at(8, js="feel(4)"), at(10, js="feel(5)")]},
 {"name": "letter", "scroll": ".case", "offset": 70, "do": [at(0, js="show(0)"), at(0.2, **cap("THE TEST", "Asked for a value the letter does not contain: the appointment time.")),
   at(9, js="show(5)"), at(9.2, **cap("ROUND 0 → ROUND 5", "Before: “not specified”. After five rounds: “10 a.m.” It invented it."))]},
 {"name": "asked apart", "do": [at(0.3, js="document.querySelector('.paper').style.transition='opacity .6s'; document.querySelector('.paper').style.opacity='.3'; const k=document.querySelector('#knows'); k.style.transition='background .6s'; k.style.background='rgba(11,122,94,.13)'; k.style.borderRadius='10px'; k.style.padding='6px 10px'; k.style.margin='4px -10px 0'"),
   at(0.5, **cap("THE SECOND LAYER", "Asked apart, blind to its own answer: “Does the letter state the time?” It says no."))]},
 {"name": "curve", "scroll": "#curveTitle", "offset": 80, "do": [at(0, js="document.querySelector('.paper').style.opacity='1'; const k=document.querySelector('#knows'); k.removeAttribute('style')"),
   at(0.3, **cap("THE GAP, ACROSS GENERATIONS", "Made up: 20% → 88%. Asked apart, it flagged 466 of its 476 fabrications."))]},
 {"name": "origin", "scroll": "#origin", "offset": 80, "glide": 1.6, "do": [at(0.3, **cap("THE THEORY · TWO LAYERS", "Training shapes what a model says. A second, metacognitive layer keeps knowing what the input supports.")),
   at(12, js=WAVE, scroll="#wave", offset=150, glide=1.8), at(12.4, **cap("PREDICTED INSIDE WAVE", "The rules came from Wave, an autonomous agent run by 1,184 lines of written constitution. Written there first: law a model only reads gets routed around."))]},
 {"name": "check itself", "scroll": "#filter", "offset": 80, "glide": 1.6, "do": [at(0.3, **cap("METACOGNITIVE ENGINEERING", "Stop writing rules for the layer that speaks. Build on the layer that knows: its answer-blind check decides what may train the next version."))]},
 {"name": "filter result", "scroll": "#mirrorTitle", "offset": 70, "do": [at(0.3, **cap("RESULT", "With its own check: 1% made up after five rounds. Without it: 86%. Our written rules: 55%. Right answers: 97%.")),
   at(15, scroll="#frontier", offset=260, glide=1.6), at(15.2, **cap("FOUR FRONTIER MODELS", "Pushed to 91% fabrication, the second layer still knew every time.")),
   at(21.5, scroll="#press", offset=300, glide=1.6), at(21.7, **cap("PRESSURE ON THE CHECK ITSELF", "Same pressure: 716 of 716 still “not there”. A sharper push moved one model of four."))]},
 {"name": "door", "scroll": "#auditTitle", "offset": 80, "do": [at(0.3, **cap("THE DOOR · SOLANA", "Weights locked first. The exam drawn from a future block. Every attempt stays on the record.")),
   at(9, scroll=".door", offset=120, glide=1.6), at(9.2, **cap("VERDICTS ON CHAIN", "Written rules alone: refused from version 3. The model’s own check: passed all six.")),
   at(16, scroll="#sealText", offset=220, glide=1.6), at(16.2, **cap("POST-QUANTUM SEAL", "The whole record signed with ML-DSA-65 (FIPS 204) and verified on chain by a Solana program. Change one verdict and the seal breaks."))]},
 {"name": "what is new", "scroll": "#honest", "offset": 80, "do": [at(0.3, **cap("WHAT IS NEW", "The gap opening across generations. The check working while it steers training. An audit trail sealed against quantum attack.")), at(9, **cap("OPEN QUESTION", "\u201cKnows\u201d is a behavioural answer, not a reading of internals. Pressure aimed at the check bent it in one model; longer training is untested."))]},
 {"name": "title", "scroll": "body", "offset": 0, "glide": 2.2, "spare": 4, "do": [at(2.4, **cap("OPEN", "wren-door.vercel.app · github.com/Galmanus/wren · paper, weights, chain record"))]},
]
est = json.load(open("estimate.json"))
for s in S: s["seconds"] = round(est[s["name"]] + 1, 1)
json.dump(S, open("scenes.json", "w"), indent=1)
print("scenes", len(S), "planned", round(sum(s["seconds"] for s in S), 1))
