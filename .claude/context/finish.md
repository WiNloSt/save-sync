# Finish line

Read by `finish-line` (ai-toolkit). Every verified unit is released to every device.

Finish: deploy
Step: Run `bash tests/two-device-sim.sh <scratch dir>` on the result when the unit touched sync; it must pass.
Step: Merge the verified branch into `main` and `git push origin main`: a push to `main` deploys to every device through self-update (the game-launch check and the 15-minute timer).
Step: When `worker/` changed: `worker/deploy.sh` (it reads the secrets from the repository's `.env` and never prints them).
Step: When save-sync is installed on this machine, update it at once with `savesync update` and confirm `~/.local/share/save-sync/src/.commit` names the pushed commit.
