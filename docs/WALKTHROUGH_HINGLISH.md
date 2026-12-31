# Karishma ka walkthrough

## Sabse pehle: screen par khud try karo

Project folder ke terminal mein `python demo.py --open` chalao. Browser mein http://127.0.0.1:8765 khulega.

1. **Puzzle try karo:** default 30 December puzzle hai. `1D` clue ka answer `KIA` hai. Clue par click karke K, I, A type karo aur **Mera answer check karo** dabao. Baaki try karna ho toh **Reset**. **Answers dikhao** poora solution dikhata hai.
2. **Player ne kaise solve kiya:** persona choose karo, **Agla attempt dekho** dabao. Sports fan ke correct aur empty guesses dekho; same puzzle entertainment fan ko different lagta hai kyunki usne different full stories padhi hain. Yeh existing actual guesses ka replay hai.
3. **Learning samjho:** five rows five training days hain. Har row mein teen solve scores. Round 2 mein current-affairs fan 8/8 tha: too easy. Later rounds 5–6 tak aaye. Table ke neeche unseen days ka initial vs trained comparison hai.
4. **Locally test karo:** **Run tests** actual Python checks chalata hai. **Run all 5 rounds + final** poora process fresh chalata hai; output live aata hai. Ismein manual round editing nahi hoti. Roughly 1–3 minutes do.

Full demo output `.cache/demo-output` mein aayega. Original `submission/` files change nahi hongi. Window band karne ke baad reopen karne ke liye wahi `python demo.py --open` command hai. Server stop karna ho toh us terminal mein Ctrl+C.

## 30-second explanation

“Maine do alag agents banaye: creator news se crossword banata hai aur fixed player usse solve karta hai. Player ki three personas hain. Creator har round ke actual guesses dekhkar seekhta hai ki kaunse topic ke headline-based ya detail-based clues kis persona ko accessible hain. Phir woh next grid ka mix change karta hai. Five rounds mein player ya code manually change nahi hote. Maine trained creator ko freeze karke three unseen dates par initial creator se compare kiya.”

## Simple example

Maan lo sports story ki headline mein team ka naam hai, lekin article ke andar captain ka naam hai. Sab personas headline padhte hain, isliye team-name clue accessible ho sakta hai. Sirf sports fan full sports article padhta hai, isliye captain-name detail uske liye easier ho sakti hai. Creator pehle assume nahi karta ki har clue solve hoga: actual attempt se success/miss count update karta hai. Jab current-affairs persona 8/8 solve karti hai, woh “better” result nahi hai—target 5–6 hai, isliye creator ko difficulty rebalance karni chahiye.

## Files ka flow

1. `data/sources.json`: kaunsi dates train/final hain aur source links.
2. `news.py`: articles download, actual publication dates verify, full text cache.
3. `creator.py`: answer/clue options aur learned success estimates.
4. `grid.py`: valid connected grid choose karta hai.
5. `player.py`: public clues + allowed news se guess; referee answer check karta hai.
6. `runner.py`: poore rounds chalata hai, log/checkpoints/final JSON likhta hai.

## Bayes ko simple bolna

Har category ka success aur miss count hai. Beginning mein 1 virtual success aur 1 virtual miss, so neutral 50% estimate. Har actual correct attempt success count badhata hai, wrong/empty attempt miss count. Kam data ho toh similar headline/detail observations se estimate smooth hota hai. Isse five rounds mein understandable learning milti hai; heavyweight model training ki zaroorat nahi.

Technical detail: final probability pure single-bucket Beta mean se thodi different hai; topic estimate ke prior mean ko us persona ki pooled exposure evidence se smooth karte hain. `CreatorState.probability` dikhana. Isko “fine-tuning” ya “reinforcement learning model training” mat kehna; yeh online feedback-based policy adaptation hai.

## Grid algorithm

Beam search har step par multiple partial grids rakhta hai. Naya word existing letter par perpendicular cross karna chahiye. Same-direction overlap, extra adjacent words, out-of-bounds placement aur duplicate answers reject hote hain. Eighth word tak search chalta hai. Best valid layout expected scores, topics, clue quality aur crossings se choose hota hai. Finally official checker confirm karta hai ki grid ke runs exactly listed words se match karte hain.

## Player answers kaise nahi dekhta?

Public `Slot` mein sirf id, clue, row/col, direction aur length hoti hai. `answer` field nahi. `allowed_news` mein specialty article body aur baaki headline only. `RetrievalPlayer` ko full puzzle object nahi dete. Referee ke paas hidden answers hote hain; correct answer ke letters hi crossing pattern mein jaate hain. Unit test mein hidden answer badalne par player ka first guess same rehta hai.

## Result ko honestly explain karna

Training: 6/6/4 → 5/5/8 → 6/5/5 → 5/6/5 → 5/5/6. Improvement monotonic nahi tha.

Held-out initial: 5/7/4, 5/6/5, 7/6/7. Trained: har date par 5/6/5. Target hits 5/9 se 9/9. Mean distance outside target 0.444 se 0.000. Sirf three days + one deterministic player ke results hain. Human success ya broad generalization guarantee nahi hai.

## Interview ke likely questions

**Which model?** “Engine ka default player extractive lexical retrieval hai, LLM nahi. Weighted context overlap aur Bayesian creator adaptation use ki. Isliye cheap, reproducible aur inspectable. Limitation semantic reasoning weak hai; independent frozen semantic player next experiment hoga.”

**Why no LLM?** “Grid correctness aur leakage audit ko deterministic rakha. Assignment any tools allow karta hai; model complexity se zyada measured learning pe focus kiya. Freeform clues ki quality improve karne ke liye future LLM candidate writer possible hai, lekin uska result abhi measure nahi kiya.”

**Is the creator cheating?** “Creator naturally answers jaanta hai because puzzle banata hai. Player ko woh data nahi jaata. Creator player ki future guesses simulate karke final tune nahi karta; woh past gameplay counts se expectations learn karta hai. Same-player overfitting ka risk report mein acknowledged hai.”

**What if player gives up?** “Remaining clues censored hain; unhe wrong label nahi dete. Observed empty guess miss hai. Consecutive miss limit exact enforce hota hai.”

**Why not 8/8?** “Assignment calibrated difficulty chahta hai. 8/8 too easy hai. Loss 5–6 band se distance hai, raw solve maximization nahi.”

**What changed after a round?** `improvement_log.json` ka `creator_update.changes` kholo: persona/topic/exposure bucket mein before/after success/miss count. `checkpoints/` se exact state compare karo.

**Can this memorize training articles?** “State sirf aggregate counts aur training dates rakhta hai; article text/answers nahi. Final dates overlap hui toh code reject karta hai. Player har game fresh hai.”

**Did you use AI help?** “Yes, assignment permits it. AI assistance use ki; yeh components, tests aur tradeoffs maine understand kiye. Live code run karke explain kar sakti hoon.” Only say the last part after actually rehearsing it.

## 30-minute call ka demo

1. 2 min: goal + architecture explain.
2. 4 min: `python -m unittest discover -s tests -v`.
3. 4 min: `python -m news_crossword train` (cached news; about a minute depending on machine).
4. 5 min: log + a before/after learned bucket dikhana.
5. 5 min: frozen final run + official validation.
6. 5 min: public slot/allowed-news code dikhakar answer isolation explain.
7. 5 min: limitations, alternatives, next experiment.

Call se pehle `.cache/news` ready rakho. Internet request ko live demo ka critical dependency mat banao. Existing files ka backup alag rakho; demo output ko `--out output-demo` mein generate kar sakti ho.
