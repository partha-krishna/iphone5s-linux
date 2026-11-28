#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
RESOURCES_DIR="$REPO_ROOT/resources"

# Detect Homebrew libusb path (Apple Silicon vs Intel)
LIBUSB_PATH="/opt/homebrew/lib"
if [ -d "/usr/local/lib" ] && [ ! -d "/opt/homebrew/lib" ]; then
  LIBUSB_PATH="/usr/local/lib"
fi

# Verify required files exist
for file in Image.lzma dtbpack initramfs.cpio.gz load_linux.py; do
  if [ ! -f "$RESOURCES_DIR/$file" ]; then
    echo "Error: Missing $RESOURCES_DIR/$file"
    exit 1
  fi
done

# Cache sudo credentials upfront
sudo -v

echo "Waiting for PongoOS USB device..."
echo "Run checkra1n in another terminal tab once the device is in DFU mode."

while ! sudo DYLD_LIBRARY_PATH="$LIBUSB_PATH" python3 "$RESOURCES_DIR/load_linux.py" \
  -k "$RESOURCES_DIR/Image.lzma" \
  -d "$RESOURCES_DIR/dtbpack" \
  -r "$RESOURCES_DIR/initramfs.cpio.gz" \
  -c "console=tty0 console=ttyAMA0,115200 rdinit=/sbin/init ramdisk_size=524288 root=/dev/ram0 rw panic=30" \
  2>/dev/null; do
  sleep 0.05
done

echo "Payload sent! Booting Linux on iPhone 5s..."
