# GRIP-CONTACT paired review

Use only existing permitted captures or the next locally approved graphics run. On EL-ROBLE store everything on the verified V drive. This is an offline diagnostic, with no installer, network calls or link to the watcher.

For one original weapon compare a failing rig and a distinct control rig. Match animation revision, sample times, weapon pose and camera. Record only frames where the hand is meant to touch the weapon. During reload, exclude intentional releases. Mark the same intended contact points on both snapshots. For each point use a surface anchor and outward unit normal in a common coordinate system. Signed distance in millimeters is the dot product of (hand point minus anchor) and normal, multiplied by ten for UE centimeters. This projection measures normal separation only. Check lateral slips, moving surfaces and occlusion in matched images separately.

Export two UTF-8 CSV files with this exact header and one row per contact. Example row only:

    rig,pose,frame,marker,signed_mm
    rigA,idle,12,palm,1.5

Each rig needs idle, fire and reload. Match rig, pose, nonnegative frame and marker exactly across files. Keep one control unchanged. Check that the planned contact list is complete before export because omissions from both files cannot be detected. Use separate pairs for different weapons.

    python -B -m unittest
    python -B contact_review.py before.csv after.csv

Exit 2 means invalid input. Exit 0 means comparison completed. Share aggregate JSON only. Keep inputs, logs and errors private. For each direction larger magnitude is worse. A positive-to-negative crossing improves gap and worsens penetration. Even a smaller maximum can hide regressions, so inspect worse_samples and sign_flips along with the worst magnitudes. Counts use exact comparisons without a tolerance. Consider measurement precision in the visual review. No automatic approval or inference of engine performance.
