#!/usr/bin/env python3
import argparse
import struct
import sys
import time
import usb.core
import usb.util

PONGO_VID = 0x05AC
PONGO_PID = 0x4141

# Chunk size kept at 1MB to prevent macOS libusb "Insufficient memory" errors on large XFCE initramfs payloads
CHUNK_SIZE = 1048576


def find_pongo():
    dev = usb.core.find(idVendor=PONGO_VID, idProduct=PONGO_PID)
    if dev is None:
        return None
    try:
        dev.set_configuration()
    except usb.core.USBError:
        pass
    return dev


def send_command(dev, cmd):
    data = (cmd + "\n").encode("utf-8")
    dev.ctrl_transfer(0x21, 3, 0, 0, data)


def upload_buffer(dev, payload):
    total = len(payload)
    # Notify PongoOS of incoming upload size
    dev.ctrl_transfer(0x21, 1, 0, 0, struct.pack("<I", total))

    offset = 0
    while offset < total:
        chunk = payload[offset : offset + CHUNK_SIZE]
        dev.write(2, chunk, timeout=10000)
        offset += len(chunk)


def main():
    parser = argparse.ArgumentParser(
        description="Load Linux kernel, DTB pack, and initramfs into PongoOS over USB"
    )
    parser.add_argument("-k", "--kernel", required=True, help="Path to Image.lzma")
    parser.add_argument("-d", "--dtb", required=True, help="Path to dtbpack")
    parser.add_argument("-r", "--ramdisk", required=False, help="Path to initramfs.cpio.gz")
    parser.add_argument("-c", "--cmdline", required=False, default="", help="Kernel boot arguments")
    args = parser.parse_args()

    dev = find_pongo()
    if dev is None:
        sys.exit(1)

    with open(args.kernel, "rb") as f:
        kernel_data = f.read()

    with open(args.dtb, "rb") as f:
        dtb_data = f.read()

    ramdisk_data = None
    if args.ramdisk:
        with open(args.ramdisk, "rb") as f:
            ramdisk_data = f.read()

    print(f"[*] Uploading kernel ({len(kernel_data)} bytes)...")
    upload_buffer(dev, kernel_data)
    send_command(dev, "bootux")
    time.sleep(0.05)

    print(f"[*] Uploading device tree ({len(dtb_data)} bytes)...")
    upload_buffer(dev, dtb_data)
    send_command(dev, "dtb")
    time.sleep(0.05)

    if ramdisk_data is not None:
        print(f"[*] Uploading ramdisk ({len(ramdisk_data)} bytes)...")
        upload_buffer(dev, ramdisk_data)
        send_command(dev, "ramdisk")
        time.sleep(0.05)

    if args.cmdline:
        print(f"[*] Setting bootargs: {args.cmdline}")
        send_command(dev, f"xargs {args.cmdline}")
        time.sleep(0.05)

    print("[*] Booting Linux...")
    send_command(dev, "bootl")


if __name__ == "__main__":
    main()
