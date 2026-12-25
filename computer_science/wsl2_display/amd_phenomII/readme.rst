=========================================
Fixing X-display on WSL2 AMD Phenom II X6
=========================================

Power Shell
-----------
PS C:\Windows\system32> winget install -e --id marha.VcXsrv

PS C:\Windows\system32> New-NetFirewallRule -DisplayName "VcXsrv WSL2" -Direction Inbound -Program "C:\Program Files\VcXsrv\vcxsrv.exe" -Action Allow -Profile Any

PS C:\Windows\system32> & "C:\Program Files\VcXsrv\vcxsrv.exe" :0 -multiwindow -clipboard -wgl -ac

PS C:\Windows\system32> Get-Process vcxsrv

Handles  NPM(K)    PM(K)      WS(K)     CPU(s)     Id  SI ProcessName
-------  ------    -----      -----     ------     --  -- -----------
    577      32    46296      61600       0.86   6860   1 vcxsrv

WSL terminal
-------------

in .bashrc :
export DISPLAY=$(grep -m 1 nameserver /etc/resolv.conf | awk '{print $2}'):0.0
export LIBGL_ALWAYS_INDIRECT=1
if ! /mnt/c/Windows/System32/tasklist.exe /FI "IMAGENAME eq vcxsrv.exe" 2>/dev/null | grep -qi "vcxsrv.exe"; then
    /mnt/c/Program\ Files/VcXsrv/vcxsrv.exe :0 -multiwindow -clipboard -wgl -ac >/dev/null 2>&1 &
    disown
    sleep 1
fi
