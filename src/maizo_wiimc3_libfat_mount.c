/* Separate libc devoptab: Nintendont FatFs has its own DIR typedef.
 * Keep libfat mount code out of menu.c to avoid header/type collision.
 */
#include <gccore.h>
#include <fat.h>
#include <sdcard/wiisd_io.h>
#include <ogc/usbstorage.h>
int MZMC_MountLibFat(int usb)
{
    return fatMountSimple(usb?"usb":"sd",
        usb?&__io_usbstorage:&__io_wiisd)?1:0;
}
void MZMC_UnmountLibFat(int usb)
{
    fatUnmount(usb?"usb":"sd");
}
