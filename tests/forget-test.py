#!/usr/bin/env python3
"""Tests for `savesync forget`: registry removal, --delete-backups, and its guards.

Runs in a throwaway HOME with no Ludusavi binary, so every case also covers forget
finishing its work when Ludusavi is missing."""
import contextlib, importlib.machinery, importlib.util, io, os, shutil, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOME = tempfile.mkdtemp(prefix="savesync-forget-")
os.environ["HOME"] = HOME
os.environ["SAVESYNC_NO_NOTIFY"] = "1"
loader = importlib.machinery.SourceFileLoader("ss", str(REPO / "bin/savesync"))
ss = importlib.util.module_from_spec(importlib.util.spec_from_loader("ss", loader))
loader.exec_module(ss)


def setup(reg, titles=()):
    """Fresh registry, plus backups and sync state for each title."""
    shutil.rmtree(ss.BACKUPS, ignore_errors=True)
    shutil.rmtree(ss.STATE, ignore_errors=True)
    ss.save_json(ss.REGISTRY, reg)
    for t in titles:
        (ss.BACKUPS / t).mkdir(parents=True)
        (ss.BACKUPS / t / "backup.zip").write_text("bk")
        ss.set_base(t, "x")


def forget(*args):
    """cmd_forget's printed message, or the SystemExit text when it refuses."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            ss.cmd_forget(list(args))
    except SystemExit as e:
        return f"EXIT: {e}"
    return out.getvalue()


def case(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    return cond


ok = True
try:
    # 1. Plain forget keeps backups and state, even without Ludusavi installed.
    setup({"a": {"title": "Sim Game"}, "c": {"title": "Other"}}, ["Sim Game"])
    msg = forget("a")
    ok &= case("plain forget removes the entry, keeps backups and state",
               list(ss.registry()) == ["c"] and (ss.BACKUPS / "Sim Game").is_dir()
               and ss.base_file("Sim Game").exists() and "Local backups and cloud copies are kept" in msg)
    ok &= case("missing Ludusavi is logged, not a crash",
               "Ludusavi config not regenerated" in ss.LOG.read_text())

    # 2. --delete-backups with a shared title keeps the backups and says so.
    setup({"a": {"title": "Sim Game"}, "b": {"title": "Sim Game"}}, ["Sim Game"])
    msg = forget("a", "--delete-backups")
    ok &= case("shared title: backups kept and the message says why",
               list(ss.registry()) == ["b"] and (ss.BACKUPS / "Sim Game").is_dir()
               and ss.base_file("Sim Game").exists()
               and "Its local backups are kept" in msg and "deleted" not in msg)

    # 3. --delete-backups on the last game with that title deletes them.
    msg = forget("b", "--delete-backups")
    ok &= case("last game with the title: backups and state deleted",
               ss.registry() == {} and not (ss.BACKUPS / "Sim Game").exists()
               and not ss.base_file("Sim Game").exists() and "deleted its local backups" in msg)

    # 4. An empty or path-like title is refused before anything changes.
    for bad in ("", ".", "..", "x/.."):
        setup({"a": {"title": bad}, "c": {"title": "Other"}}, ["Other"])
        msg = ss_exit = None
        try:
            ss.forget_game("a", delete_backups=True)
        except SystemExit as e:
            ss_exit = str(e)
        ok &= case(f"title {bad!r} refused, nothing removed",
                   ss_exit and "refusing to delete backups" in ss_exit
                   and set(ss.registry()) == {"a", "c"} and (ss.BACKUPS / "Other" / "backup.zip").exists())

    # 5. An unknown game is refused by cmd_forget with the registry untouched.
    setup({"c": {"title": "Other"}}, ["Other"])
    msg = forget("nope", "--delete-backups")
    ok &= case("unknown game refused, registry untouched",
               msg.startswith("EXIT: unknown game") and list(ss.registry()) == ["c"]
               and (ss.BACKUPS / "Other").is_dir())
finally:
    shutil.rmtree(HOME, ignore_errors=True)

print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
