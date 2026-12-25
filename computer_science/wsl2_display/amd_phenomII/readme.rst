=========================================
Fixing X-display on WSL2 AMD Phenom II X6
=========================================

MS Windows 10

%USERPROFILE%\.wslgconfig
-------------------------
[system-distro-env]
LIBGL_ALWAYS_SOFTWARE=1

Windows PowerShell(admin)
~~~~~~~~~~~~~~~~~~~~~~~~~
wsl --shutdown


sudo systemctl enable systemd-tmpfiles-setup.service
sudo systemd-tmpfiles --create


weston.log
~~~~~~~~~~~
cat  /mnt/wslg/weston.log

check
-----
ls -la /mnt/wslg/.X11-unix/

cat /usr/lib/systemd/system/wslg-tmp-x11.service
cat /usr/lib/systemd/user/wslg-runtime-dir.service

# 3. Enable services
sudo systemctl enable wslg-tmp-x11
sudo systemctl --global enable wslg-runtime-dir


sudo chmod 700 /mnt/wslg/runtime-dir


vim  /mnt/c/Users/miroi/.wslconfig :
[system-distro-env]
LIBGL_ALWAYS_SOFTWARE=1
GALLIUM_DRIVER=llvmpipe
WESTON_RDP_DISABLE_HI_DPI_SCALING=1



new
===
PS C:\Windows\system32> winget install -e --id marha.VcXsrv

WSL

export DISPLAY=$(grep -m 1 nameserver /etc/resolv.conf | awk '{print $2}'):0.0
export LIBGL_ALWAYS_INDIRECT=1

