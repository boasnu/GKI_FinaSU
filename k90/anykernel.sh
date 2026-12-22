### AnyKernel3 Ramdisk Mod Script
## Based on WildKernels/AnyKernel3 gki-2.0 @ e1e9dce98430c5c6f231f7094a8c7f4ecaf50948
## K90 (annibale) boot-only GKI package. Do not flash this on any other device.

### AnyKernel setup
# global properties
properties() { '
kernel.string=K90 (annibale) GKI 6.6.118 FinaSU + SUSFS
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
do.check_boot_version=0
device.name1=annibale
device.name2=
device.name3=
device.name4=
device.name5=
supported.versions=16,17
supported.patchlevels=
supported.vendorpatchlevels=
keycheck.timeout=10
'; } # end properties


### AnyKernel install
## boot shell variables
# K90 is A/B: is_slot_device=auto resolves boot_b/boot_a through ro.boot.slot_suffix.
block=boot
is_slot_device=auto
ramdisk_compression=auto
patch_vbmeta_flag=auto
no_magisk_check=1

# K90 stock boot.img carries a 2.3 MB appended kernel_dtb and a 0-byte ramdisk.
# 0 = keep the stock kernel_dtb (correct for a plain AOSP GKI Image without embedded DTB).
# 1 = drop the stock kernel_dtb (only for Images that already carry their own DTB).
# make-ak3.sh sets this automatically; see version file in the zip.
K90_DROP_STOCK_DTB=0

# import functions/variables and setup patching - see for reference (DO NOT REMOVE)
. tools/ak3-core.sh

# GKI check: only 6.6 GKI kernels may be replaced by this boot-only package.
kernel_version=$(cat /proc/version | awk -F '-' '{print $1}' | awk '{print $3}')
case $kernel_version in
    6.6*) ui_print " " "  -> Running GKI kernel: $kernel_version";;
    *) abort "  -> Running kernel $kernel_version is not a 6.6 GKI kernel. Aborting.";;
esac

# boot install
split_boot

if [ -f "$SPLITIMG/ramdisk.cpio" ]; then
    unpack_ramdisk
    write_boot
else
    # K90 stock boot has no ramdisk: replace the kernel and repack.
    [ "$K90_DROP_STOCK_DTB" = "1" ] && rm -f "$SPLITIMG/kernel_dtb"
    flash_boot
fi

ui_print " "
ui_print "  -> K90: only the active slot boot partition was modified."
ui_print "  -> init_boot / vendor_boot / vendor_dlkm / system_dlkm / vbmeta / dtbo were NOT touched."
ui_print "  -> Bootloader must be unlocked (boot AVB signature is no longer valid)."
ui_print "  -> Reboot to system. If it does not boot, reflash the stock boot.img in fastboot/TWRP."
ui_print " "
