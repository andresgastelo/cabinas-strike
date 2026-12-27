# San Miguel slice evidence preflight

Python 3.11+, standard library. From this folder run `python -B -m unittest` for synthetic tests. For an approved local packet run `python -B check_slice.py "V:\path\packet.json"`. Keep all artifacts under the manifest folder on V, with no links. Review inputs locally first. Exit zero means ready for human inspection. Any other exit blocks review. Capture stdout and stderr in the local job log. Never publish raw evidence through this tool.

Use a UTF-8 JSON object with the following fields. See test_slice.py for a complete synthetic example.

* commit (40 lowercase hex characters), build, machine (anonymous configuration ID), settings (preset ID)
* video (uncut engine capture) and log (session log), each an artifact object
* views (five screenshot artifacts), each also carrying label, reference (reference ID), inside (boolean boundary check)
* runs (three distinct frame log artifacts), each also carrying machine, settings, resolution [1920,1080], median and low1 in FPS. Each run must meet 60 median and 45 for the 1% low.
* playthroughs (ten ordered boolean outcomes)

Each artifact carries commit, build, file (relative path) and sha256 (lowercase hex from the original capture). Identical bytes across evidence slots require investigation.

This checks frame metrics and file consistency. Independently inspect the footage, verify camera positions and recognition, verify capture units and route coverage and compare revisions against trusted build records. Review grip and character coverage separately. Independent visual audits and owner recognition remain pending even when the checker succeeds.

Use trimmed UTF-8 Unreal CSV files with one FrameTime column in milliseconds. Keep the original logs. Include every frame in the matched route after warmup, including hitches. Use separate packets for different sync settings. The checker requires at least 100 frames per trial to represent one full percentile. This minimum alone cannot establish a representative run.

Median is the median of instantaneous FPS values. The 1% low is 1000 divided by the mean duration of the slowest 1% of frames, rounding the frame count up. Report to two decimal places or better. Both reported and unrounded measured values must meet the floors. A difference greater than half a hundredth of an FPS beyond floating point tolerance fails review.
