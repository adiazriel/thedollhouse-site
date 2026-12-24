#!/bin/bash
# every test, both engines, every size. Serve the repo root first: python3 -m http.server 8093
# V92_FILE=<the v92 index.html> adds the comparison of what is sent. JOBS=4 ./all.sh ; ./sum.sh
cd "$(dirname "$0")"; mkdir -p out
S="320x568 360x780 375x667 390x844 402x874 440x956 768x1024 1280x800"
P="320x568 375x667 390x844 402x874 440x956"   # opened as an iPhone: the autofill bar covers 64px above the keyboard
L="844x390 667x375"
# sim.py: the owner's iPhone simulation, with the phone's own scroll and its offsetTop: size, height left above the keyboard, bar
T="402x728x432 440x810x504 420x760x459 430x789x483 393x709x413 390x713x417 375x678x382 375x553x342 360x692x418 412x803x519 412x819x535 320x504x288"
for e in chromium webkit; do
 for s in $S; do echo "python3 view.py $e $s"; echo "python3 nick.py $e $s"; echo "python3 country.py $e $s $( [ $e = webkit ] && { [ $s = 375x667 ] || [ $s = 1280x800 ]; } && echo shots)"; done
 for s in $P; do echo "python3 view.py $e $s iphone"; done
 for s in $P; do echo "python3 bar.py $e $s"; done
 for s in $L; do echo "python3 view.py $e $s"; done
 echo "python3 nick.py $e 402x728"; echo "python3 fixes.py $e 375x667"; echo "python3 fixes.py $e 1280x800"
 for m in "402x728 432 64" "375x553 342 64" "440x766 426 64" "320x568 300 64" "360x692 400 0"; do for part in n c 12 34 567; do echo "python3 sim.py $e $m $part"; done; done
 for t in $T; do echo "python3 tap.py $e $t"; done
done | xargs -P ${JOBS:-4} -I{} sh -c '{} 2>&1 | cut -c1-3000' > out/all.log
grep -c . out/all.log
