# Import first in a script that loads the photo models: only one such script runs at a time, the next waits its turn.
# Two of them beside the factory use up a 16 GB machine and the factory gets killed.
import fcntl
import pathlib

pathlib.Path("runs/batch").mkdir(parents=True, exist_ok=True)
held = open("runs/batch/.photo-lock", "w")
fcntl.flock(held, fcntl.LOCK_EX)
