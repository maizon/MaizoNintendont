/* Own a separate libfat devoptab, never the Nintendont FatFs "usb:" / "sd:".
 * WiiMC upstream mounts numbered volumes: usb1: and sd1:.
 * The media source is translated only after an actual fopen succeeds.
 */
#include <gccore.h>
#include <fat.h>
#include <sdcard/wiisd_io.h>
#include <ogc/usbstorage.h>
int MZMC_MountLibFat(int usb)
{
    return fatMountSimple(usb?"usb1":"sd1",
        usb?&__io_usbstorage:&__io_wiisd)?1:0;
}
void MZMC_UnmountLibFat(int usb)
{
    fatUnmount(usb?"usb1":"sd1");
}
