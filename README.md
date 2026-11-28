
# iphone-5s-debian

Boot a self-contained Debian ARM64 (`aarch64`) root filesystem with SSH and other capabilities directly on an **iPhone 5s (A7)** via PongoOS—built and pushed from **macOS** without requiring a Lightning-to-USB Camera Adapter, external keyboard, or active USB netboot server.

![Linux running on iPhone 5s](./screenshot.jpg)

## Highlights
* **macOS-First Loader Workflow:** Uses Homebrew `libusb` (`DYLD_LIBRARY_PATH`) and a fast polling loop to catch the PongoOS USB hand-off reliably on macOS.
* **No `unknown-block(1,0)` Panics:** Passes explicit `ramdisk_size` and `root=/dev/ram0 rw` arguments so the A7 kernel mounts the `cpio.gz` ramdisk cleanly.
* **Standalone Offline GUI:** Boots directly into an autologged  session with zero peripheral input required during boot.
* **Check out our TikTok for a video tutorial:** https://www.tiktok.com/@retrophone6
---

## Repository Layout

```text
iphone-5s-debian-xfce/
├── README.md
├── screenshot.jpg
├── scripts/
│   └── boot.sh
└── resources/
    └── load_linux.py
```

* `initramfs.cpio.gz` is hosted under **Releases** (to stay under GitHub's 100 MB file limit). Download it and place it in `resources/`.
* Download `checkra1n` from the official site: [checkra1n.com](https://checkra1n.com).

---

## Prerequisites

### Hardware
* iPhone 5s (Apple A7)
* Standard Lightning-to-USB cable
* Mac (Apple Silicon or Intel)

### Software
* **macOS:** `checkra1n`, Python 3, `pyusb`, and `libusb`:
  ```bash
  brew install libusb
  pip3 install pyusb
  ```
* **Ubuntu VM (optional—only needed if rebuilding the rootfs):** Used to `chroot` into the ARM64 Debian rootfs and install packages.
* **Base Boot Files:** `Pongo.bin`, `Image.lzma`, `dtbpack`, and `load_linux.py` from [hmk3r/iphone-5s-linux-howto](https://github.com/hmk3r/iphone-5s-linux-howto).

---

## Quick Start (Prebuilt Release)

1. Download `initramfs.cpio.gz` from the **Releases** page and place it inside `resources/`.
2. Ensure `Pongo.bin`, `Image.lzma`, `dtbpack`, and `load_linux.py` are also inside `resources/`.
3. Open **two Terminal tabs** on your Mac in the repo root:

### Terminal Tab 1 (Start PongoOS Polling Loop)
```bash
chmod +x ./scripts/boot.sh
./scripts/boot.sh
```

Or run the command directly:
```bash
sudo -v
while ! sudo DYLD_LIBRARY_PATH=/opt/homebrew/lib python3 ./resources/load_linux.py \
  -k ./resources/Image.lzma \
  -d ./resources/dtbpack \
  -r ./resources/initramfs.cpio.gz \
  -c "console=tty0 console=ttyAMA0,115200 rdinit=/sbin/init ramdisk_size=524288 root=/dev/ram0 rw panic=30" \
  2>/dev/null; do sleep 0.05; done
```
*(Intel Macs: replace `/opt/homebrew/lib` with `/usr/local/lib`.)*

### Terminal Tab 2 (Exploit & Boot PongoOS)
Put the iPhone 5s into **DFU mode**, then run:
```bash
sudo /Applications/checkra1n.app/Contents/MacOS/checkra1n -p -v -k ./resources/Pongo.bin
```

Tab 1 will automatically catch PongoOS over USB, push the kernel, device tree, and XFCE ramdisk, and boot straight into the desktop with an open terminal.

---

## Building the Rootfs Yourself (Ubuntu VM)

Because macOS cannot natively `chroot` into a Linux ARM64 filesystem to run `apt`, package installation is done inside an Ubuntu VM:

1. Extract your base `initramfs.cpio.gz` and bind-mount system directories:
   ```bash
   mkdir -p ~/iphone_rootfs && cd ~/iphone_rootfs
   gzip -dc /path/to/base_initramfs.cpio.gz | sudo cpio -idmv
   sudo mount --bind /dev dev/
   sudo mount --bind /proc proc/
   sudo mount --bind /sys sys/
   ```

2. Install XFCE4, Xorg framebuffer support, and `xfce4-terminal` (Optional):
   ```bash
   sudo chroot . apt-get update
   sudo chroot . apt-get install -y xfce4 xfce4-terminal xinit xserver-xorg-video-fbdev
   ```

3. Point Xorg to the iPhone framebuffer (`/dev/fb0`):
   ```bash
   sudo tee etc/X11/xorg.conf << 'EOF'
   Section "Device"
       Identifier "Framebuffer"
       Driver "fbdev"
       Option "fbdev" "/dev/fb0"
   EndSection
   EOF
   ```

4. Enable `tty1` autologin and launch XFCE + terminal automatically:
   ```bash
   sudo mkdir -p etc/systemd/system/getty@tty1.service.d
   sudo tee etc/systemd/system/getty@tty1.service.d/override.conf << 'EOF'
   [Service]
   ExecStart=
   ExecStart=-/sbin/agetty --autologin root --noclear %I $TERM
   EOF

   sudo tee root/.xinitrc << 'EOF'
   #!/bin/sh
   xfce4-terminal &
   exec startxfce4
   EOF
   sudo chmod +x root/.xinitrc

   sudo tee -a root/.bash_profile << 'EOF'
   if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
       exec startx
   fi
   EOF
   ```

5. Unmount virtual filesystems and repack:
   ```bash
   sudo umount dev proc sys
   find . | sudo cpio -o -H newc | gzip -9 > ~/initramfs.cpio.gz
   ```

---

## Troubleshooting

* **`Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(1,0)`**
  Make sure `ramdisk_size` (in KB) is larger than the uncompressed size of `initramfs.cpio.gz` (`gzip -l initramfs.cpio.gz`). Increase `ramdisk_size=524288` if needed.
* **`usb.core.NoBackendError` on macOS**
  Ensure `DYLD_LIBRARY_PATH=/opt/homebrew/lib` (Apple Silicon) or `/usr/local/lib` (Intel) is set when invoking Python.

## Credits
* [checkra1n / PongoOS](https://github.com/checkra1n/PongoOS)
* [hmk3r/iphone-5s-linux-howto](https://github.com/hmk3r/iphone-5s-linux-howto)

```
