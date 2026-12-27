#!/bin/zsh
# Makes every chapter's lines, one chapter at a time. Finished lines are kept, so it can be run again after a stop.
# Gives way: if any ffmpeg/render starts, it stops ITS OWN speech process, waits until the Mac has been quiet
# for a minute (and 20%+ memory is free), then carries on at the first missing line. Never stops other jobs.
V="/Volumes/Noor SSD/01 Clients/Painting Review/Project files/death-of-socrates/voiceover"
cd "$V/../../qwen-tts" || exit 1
busy() { pgrep 'ffmpeg|remotion|[Bb]lender' >/dev/null; }          # by process name only
hold() { local q=0
  while [ $q -lt 4 ]; do
    free=$(memory_pressure | tail -1 | grep -oE '[0-9]+')
    if busy || [ "$free" -lt 20 ]; then q=0; else q=$((q+1)); fi
    sleep 15
  done; }
for t in "$V"/text/*.txt; do
  n=$(basename "$t" .txt)
  while true; do
    hold; echo "== $n $(date +%H:%M)"
    HF_HUB_OFFLINE=1 nice -n 10 ~/.venvs/busbo-tts/bin/python 4_dialogue.py "$t" "$V/lines/$n" 1 &
    pid=$!; gave=0
    while kill -0 $pid 2>/dev/null; do
      sleep 3; if busy; then gave=1; kill $pid 2>/dev/null; break; fi
    done
    wait $pid; rc=$?
    if [ $gave = 1 ]; then echo "gave way to another render $(date +%H:%M)"; continue; fi
    [ $rc = 0 ] && break; echo "FAILED rc $rc"; exit 1
  done
done
echo ALL DONE
