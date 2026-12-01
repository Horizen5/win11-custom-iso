#!/bin/bash
echo "=== STEP1: 提交映像 (版本B) ===" > /d/iso_build/work/build_b_status.log
MSYS_NO_PATHCONV=1 /c/Windows/System32/Dism.exe /English /Unmount-Wim /MountDir:'D:\iso_build\mountpro' /Commit > /d/iso_build/work/unmount_b.log 2>&1
echo "UNMOUNT_EXIT=$?" >> /d/iso_build/work/build_b_status.log
echo "=== STEP2: ESD 高压缩 (版本B) ===" >> /d/iso_build/work/build_b_status.log
MSYS_NO_PATHCONV=1 /c/Windows/System32/Dism.exe /English /Export-Image /SourceImageFile:'D:\iso_build\work\pro.wim' /SourceIndex:1 /DestinationImageFile:'D:\iso_build\work\install2.esd' /Compress:recovery > /d/iso_build/work/esd_b.log 2>&1
echo "ESD_EXIT=$?" >> /d/iso_build/work/build_b_status.log
echo "ALL_DONE" >> /d/iso_build/work/build_b_status.log
