# SPDX-License-Identifier: Apache-2.0
"""Stop on one machine, carry on at another. Run it before and after every job.

    python3 work.py start       the newest code from git, then the big files Dropbox has brought. Never overwrites work that exists only here. Ends with 1 when something is still missing, with 2 without Dropbox
    python3 work.py finish      sends the big files to Dropbox and names everything that exists only on this machine. Ends well when nothing does
    python3 work.py setup       once: makes the folder "Feline Invaders" in your Dropbox

Code and texts live in git. What is big and cannot be made again quickly lives in Dropbox: the folders named in CARRIED, and anything put into big/.
Nothing is ever deleted on the other side: a file that should go is taken away in Dropbox and on each machine.
Work happens here, in the clone, never inside Dropbox: two machines that open one file there end up with two of them.
FELINE_BIG=<folder> uses any other folder in place of Dropbox. Needs nothing but Python and git.
"""
import ctypes, datetime, hashlib, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__)); LIST = os.path.join(ROOT, "big-files.txt"); LAST = os.path.join(ROOT, ".last-carried.json"); NAME = "Feline Invaders"
CARRIED = ["big", "3D modelling/models/pub/raw/kit", "3D modelling/models/statue-of-liberty/raw"] + ["3D modelling/models/gravy/raw/" + n for n in ("helpers", "heads", "likeness", "pictures", "sets", "version-5-every-step.bundle")]
SKIP = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__"}


def git(*a): p = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"); return p.returncode, (p.stdout or p.stderr).rstrip("\n")


def dropbox():
    """Dropbox's folder, from the note Dropbox itself keeps about it."""
    for home in (os.path.expanduser("~/.dropbox"), os.path.join(os.environ.get("LOCALAPPDATA", "/nowhere"), "Dropbox"), os.path.join(os.environ.get("APPDATA", "/nowhere"), "Dropbox")):
        try: kinds = json.load(open(os.path.join(home, "info.json"), encoding="utf-8"))
        except (OSError, ValueError): continue
        for k in kinds.values():
            if os.path.isdir(k.get("path", "")): return k["path"]


def reachable(d):
    """Can Dropbox's folder be opened? A Mac keeps it shut until somebody has clicked Enable in it, and keeps programs that were started in the background out of cloud folders unless they ask."""
    if sys.platform == "darwin": ctypes.CDLL(None).setiopolicy_np(3, 0, 2)          # asks, for this run only: open what still lies in the cloud
    try: os.listdir(d); return True
    except OSError as e: print(f"Dropbox is signed in, but its folder does not open ({e.strerror}). On a Mac: click Dropbox at the side of a Finder window, then Enable. Then run this again."); return False


def awake():
    """Dropbox only brings and sends while its program runs."""
    try:
        if os.name == "nt":
            if b"Dropbox.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq Dropbox.exe"], capture_output=True).stdout: return
            exe = [p for p in (os.path.join(os.environ.get(v, ""), "Dropbox", "Client", "Dropbox.exe") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")) if os.path.exists(p)]
            if exe: subprocess.Popen([exe[0], "/home"]); print("Dropbox was not running. It is now; give it a moment and run this again.")
        elif sys.platform == "darwin" and subprocess.run(["pgrep", "-x", "Dropbox"], capture_output=True).returncode:
            subprocess.run(["open", "-ga", "Dropbox"], capture_output=True); print("Dropbox was not running. It is now; give it a moment and run this again.")
    except OSError: pass


def store():
    big = os.environ.get("FELINE_BIG")
    if big: return big if os.path.isdir(big) else None
    d = dropbox()
    if not d: return
    if not reachable(d): return False                                              # it has said why
    f = os.path.join(d, NAME)
    if os.path.isdir(f): awake(); return f


def files(base):
    """Every carried file under a folder: its path from there, its size, the second it was written."""
    out = {}
    for c in CARRIED:
        top = os.path.join(base, c)
        for d, dirs, names in [(os.path.dirname(top), [], [os.path.basename(top)])] if os.path.isfile(top) else os.walk(top):
            dirs[:] = [x for x in dirs if x not in SKIP]
            for n in names:
                if n in SKIP or n.endswith((".pyc", ".carrying")): continue
                s = os.stat(os.path.join(d, n)); out[os.path.relpath(os.path.join(d, n), base).replace(os.sep, "/")] = (s.st_size, int(s.st_mtime))
    return out


def alike(a, b): return a and b and a[0] == b[0] and abs(a[1] - b[1]) <= 2


def carry(big, send):
    """One way: into the clone, or out of it. A file changed in both places since they last agreed stays as it is in both, and is named."""
    here, there = files(ROOT), files(big); last = json.load(open(LAST)) if os.path.exists(LAST) else {}; both, n, size = [], 0, 0
    src, dst, a, b = (ROOT, big, here, there) if send else (big, ROOT, there, here)
    for f in sorted(a):
        if alike(a[f], b.get(f)): last[f] = a[f]; continue
        if f in b and not alike(b[f], last.get(f)):                  # the place it would land in has news of its own
            if not alike(a[f], last.get(f)): both.append(f)
            continue
        if send and f in b and alike(a[f], last.get(f)): continue
        to = os.path.join(dst, f); os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy2(os.path.join(src, f), to + ".carrying"); os.replace(to + ".carrying", to); last[f] = a[f]; n += 1; size += a[f][0]
    json.dump(last, open(LAST, "w")); print(f"{'To' if send else 'From'} Dropbox: " + (f"{n} files, {size / 1e6:.0f} MB" if n else "nothing new"))
    for f in both: print(f"  Changed here and on another machine, both kept: {f}")
    return both


def summary(base):
    """A line for each carried folder: how much is in it, and a word that changes with its files. In git, so that a machine knows what Dropbox still owes it."""
    all_, out = files(base), []
    for c in CARRIED:
        q = sorted((f, s[0]) for f, s in all_.items() if f == c or f.startswith(c + "/"))
        if q: out.append(f"{hashlib.sha256(repr(q).encode()).hexdigest()[:10]}  {len(q):5} files  {sum(s for _, s in q) / 1e6:8.1f} MB  {c}")
    return out


def owed(big):
    want = [l for l in open(LIST, encoding="utf-8").read().splitlines() if l and l[0] != "#"] if os.path.exists(LIST) else []; have = summary(big)
    return [l.split("MB  ", 1)[1] for l in want if l not in have]


def by_hand():
    """Blender files that no script here makes: nobody could build them again."""
    texts = "".join(open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read() for f in git("ls-files", "*.py", "*.sh")[1].splitlines() if os.path.exists(os.path.join(ROOT, f)))
    left = [f.replace(os.sep, "/") for f in git("ls-files", "-o", "-i", "--exclude-standard", "*.blend")[1].splitlines()]
    return [f for f in left if not f.startswith("3D modelling/tools/") and not any(f.startswith(c + "/") for c in CARRIED) and os.path.basename(f)[:-6] not in texts]


def start():
    code, say = git("fetch", "-q", "origin")
    if code: print(f"GitHub did not answer, so this may not be the newest code: {say.splitlines()[-1]}")
    ahead, behind = (int(x) for x in (git("rev-list", "--left-right", "--count", "HEAD...@{u}")[1].split() + ["0", "0"])[:2]) if not git("rev-parse", "@{u}")[0] else (0, 0)
    if behind: git("checkout", "--", os.path.basename(LIST))           # finish writes it anew
    if behind and git("merge", "-q", "--ff-only", "@{u}")[0]: print(f"STOP: {behind} newer commits on GitHub do not fit onto the work here. Put them together before going on."); return 1
    print(f"Code: {'brought ' + str(behind) + ' commits' if behind else 'newest'}, {git('log', '-1', '--format=%h of %ad: %s', '--date=short')[1]}" + (f"; {ahead} commits here are not pushed yet" if ahead else ""))
    big = store()
    if not big:
        if big is None: print("Big files: no Dropbox folder on this machine. Install Dropbox, sign in, then: python3 work.py setup")
        return 2
    both = carry(big, False); late = owed(big)
    for c in late: print(f"  Not the same as git says: {c}. Either Dropbox is still bringing it, or the other machine has not pushed its last commit. Run this again in a while.")
    print("Ready." if not late and not both else "Not everything is here yet, see above."); return 1 if late or both else 0


def finish():
    left, big = [], store()
    if big:
        carry(big, False); left += [f"changed on two machines: {f}" for f in carry(big, True)]
        lines = summary(big); text = "# What Dropbox holds for this repository. Written by work.py finish; do not edit.\n" + "\n".join(lines) + "\n"
        if not os.path.exists(LIST) or open(LIST, encoding="utf-8").read() != text: open(LIST, "w", encoding="utf-8", newline="\n").write(text)
    else: left += [f"not in Dropbox, so only here: {l.split('  ', 1)[1].strip()}" for l in summary(ROOT)]
    left += [f"not committed: {l[3:]}" for l in git("status", "--porcelain")[1].splitlines()] + [f"made by hand, no script builds it, put it into big/: {f}" for f in by_hand()]
    git("fetch", "-q", "origin"); n = git("log", "--oneline", "--branches", "--not", "--remotes")[1].splitlines()
    left += [f"not pushed: {l}" for l in n] + ([f"stashed: {l}" for l in git("stash", "list")[1].splitlines()])
    if left: print("Only on this machine:\n  " + "\n  ".join(left)); return 1
    print("Nothing is only here. Leave the machine on until Dropbox says it is up to date, and write down where the work was left."); return 0


def setup():
    d = dropbox()
    if not d: print("Dropbox is not signed in on this machine yet."); return 1
    if not reachable(d): return 1
    os.makedirs(os.path.join(d, NAME), exist_ok=True); print(f"The big files live in {os.path.join(d, NAME)}"); return 0


if __name__ == "__main__":
    do = {"start": start, "finish": finish, "setup": setup}.get(sys.argv[1] if sys.argv[1:] else "")
    sys.exit(do() if do else print(__doc__))
