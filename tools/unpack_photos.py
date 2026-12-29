"""Unlock the reference photos into references/ : python tools/unpack_photos.py PASSWORD
The password is in the message Andrés received. Never commit it, and never commit the unlocked photos."""
import pathlib, sys
import pyzipper
R = pathlib.Path(__file__).resolve().parents[1]/"references"
if len(sys.argv) != 2: sys.exit(__doc__)
with pyzipper.AESZipFile(R/"photos_locked.zip") as z:
    z.setpassword(sys.argv[1].encode()); n = 0
    for i in z.infolist():
        t = (R/i.filename).resolve(); assert t.is_relative_to(R.resolve()), i.filename
        try: d = z.read(i)
        except RuntimeError: sys.exit("Wrong password.")
        t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(d); n += 1
print("PASS", n, "photos unlocked into references/")
