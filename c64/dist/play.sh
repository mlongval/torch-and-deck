#!/bin/bash
# Torch and deck in VICE: 512K REU with the big pictures, scores on the D81.
#   play.sh          C64 with REU (as on the C64 Ultimate)
#   play.sh cart     the Magic Desk cartridge, scores on the D81
#   play.sh plain    plain C64, no REU, D64
D=$(cd "$(dirname "$0")" && pwd)
if [ "$1" = plain ]; then SET=(+reu -drive8type 1541 -8 "$D/torchdeck.d64")
else SET=(-reu -reusize 512 -reuimage "$D/torchdeck.reu" -drive8type 1581 -8 "$D/torchdeck.d81"); fi
if [ "$1" = cart ]; then
  exec flatpak run --filesystem="$D" --command=x64sc net.sf.VICE -default -joydev2 1 +reu -drive8type 1581 -8 "$D/torchdeck.d81" -cartcrt "$D/torchdeck.crt"
fi
exec flatpak run --filesystem="$D" --command=x64sc net.sf.VICE -default -joydev2 1 $TDMON "${SET[@]}" -autostartprgmode 1 "$D/torchdeck.prg"
