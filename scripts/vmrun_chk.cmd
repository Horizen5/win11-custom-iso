@echo off
set "VMRUN=C:\Program Files\VMware\VMware Workstation\vmrun.exe"
set "VMX=D:\Users\Administrator\Documents\Virtual Machines\Windows 11 x64\Windows 11 x64.vmx"
"%VMRUN%" -T ws -vp 88888888 -gu Administrator -gp "" runProgramInGuest "%VMX%" -interactive -noWait "C:\Windows\System32\cmd.exe" /c "whoami > C:\chk0.txt 2>&1"
echo EXIT=%ERRORLEVEL%
