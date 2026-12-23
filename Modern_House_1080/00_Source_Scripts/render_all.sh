#!/bin/bash
# full-size renders, two at a time
E=../10_Exterior_Renders; I=../11_Interior_Renders; r(){ [ -s "$3" ] && { echo "have $3"; return; }; python3 -W ignore render.py "$1" "$2" "$3" ${P:-84} "$4" 2 >/tmp/r_$2.log 2>&1 && echo "ok $3 $(date +%T)" || echo "FAILED $3"; }
( r DAY CAM_Front $E/01_Day_Front_Elevation.png 56; r NIGHT N_CAM_Front $E/02_Night_Front_Elevation.png 56; r DAY CAM_Aerial $E/07_Day_Aerial.png 56; r DAY CAM_Porch $E/08_Day_Car_Porch.png 56; r DAY CAM_Drawing $I/02_Drawing_Room.png 56; r DAY CAM_Kitchen $I/04_Kitchen_Dining.png 56; r DAY CAM_Bed2 $I/06_Bedroom_2.png 56; r DAY CAM_Bath1 $I/07_Bath_1.png 56 ) &
( r DAY CAM_Left $E/03_Day_Front_Left.png 56; r NIGHT N_CAM_Left $E/04_Night_Front_Left.png 56; r DAY CAM_Right $E/05_Day_Front_Right.png 56; r NIGHT N_CAM_Right $E/06_Night_Front_Right.png 56; r TOP_VIEW CAM_Top $I/01_Furnished_Top_View.png 56; r DAY CAM_Lounge $I/03_Family_Lounge.png 56; r DAY CAM_Bed1 $I/05_Bedroom_1.png 56; r DAY CAM_Bath2 $I/08_Bath_2.png 56; r DAY CAM_Stair $I/09_Staircase.png 56 ) &
wait; echo ALL_DONE
