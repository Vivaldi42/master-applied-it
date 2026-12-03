# Fire Extinguisher Counting Without Close Views: YOLOE and SAM 3

Status: 02-12-2026
Runs: exp034 to exp051

## 1. Setup

Both methods ran on nine videos (room009 to room017, 24 fire extinguishers) with the same settings as in `fire-extinguisher-yoloe-vs-sam3.md`. The videos contain no close views. They test whether YOLOE counts correctly when the recording recommendation of that document is followed.

## 2. Results

| Room | Truth | YOLOE count | YOLOE error | SAM 3 count | SAM 3 error |
|---|---|---|---|---|---|
| room009 | 1 | 3 | +2 | 2 | +1 |
| room010 | 2 | 7 | +5 | 2 | +0 |
| room011 | 3 | 7 | +4 | 3 | +0 |
| room012 | 3 | 6 | +3 | 3 | +0 |
| room013 | 3 | 6 | +3 | 3 | +0 |
| room014 | 3 | 4 | +1 | 3 | +0 |
| room015 | 3 | 4 | +1 | 4 | +1 |
| room016 | 3 | 4 | +1 | 3 | +0 |
| room017 | 3 | 7 | +4 | 4 | +1 |
| Total | 24 | 48 | +24 | 27 | +3 |

## 3. Observations

1. **YOLOE counts too many extinguishers in all nine rooms.** The extra IDs have three causes. YOLOE detects an extinguisher only in some frames, so the tracker starts new IDs. A red drinking bottle receives its own ID. IDs switch between extinguishers that stand next to each other.
2. **SAM 3 counts correctly in six of nine rooms.** Its three errors are a red bottle detected as an extinguisher (room009, room015) and three IDs on one extinguisher (room017).
3. **YOLOE detects small extinguishers poorly.** It finds 91 % of the SAM 3 boxes with a height of 0.3 to 0.4 of the image but only 30 % of those with a height of 0.1 to 0.2.
4. **SAM 3 rarely moves one ID to another extinguisher.** This error dominated in room003 and room004 but occurs here only once (room016) and does not change the count.

## 4. Conclusions

1. Avoiding close views does not make YOLOE reliable. Unstable detections at medium and large distance still produce duplicates.
2. SAM 3 is the more accurate method on these videos. YOLOE remains faster.
3. Both methods detect red objects that are not extinguishers. A video with such objects is needed in every test set.

Limitations: the nine videos appear to show the same room with the same three extinguishers in different positions. They are therefore not independent. The IDs were checked on three pictures per ID, not on every frame.
