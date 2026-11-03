/* MAIZO/WiiMC original MPlayer POSIX input bridge backed by Nintendont FatFs.
 *
 * Copyright (c) 2026 MAIZO contributors. GPL-2.0-or-later.
 *
 * Nintendont has a live FatFs filesystem (usb:/ and sd:/), using its
 * CUSTOM USB mass-storage driver. Trying to mount libfat's __io_usbstorage
 * opens a second, incompatible USB stack and fails even though FatFs works.
 *
 * Register a READ-ONLY newlib devoptab instead. The original MPlayer uses
 * open/read/lseek/fstat; the untouched Nintendont FatFs handles the bytes.
 * The bridge never calls disk_initialize(), fatMount() or fatUnmount().
 * The control thread must not read/write FatFs concurrently outside this
 * bridge while the player is active (_FS_REENTRANT=0 in Nintendont).
 */
#include <gccore.h>
#include <ogc/lwp.h>
#include <sys/iosupport.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "ff.h"
#include "ff_utf8.h"

#define MZMC_BRIDGE_PATH_MAX 320
typedef struct {
    FIL file;
    int opened;
} MZMC_File;

extern volatile int mzmc_exit_requested;
static mutex_t mzmc_fat_mutex;
static int mzmc_fat_mutex_ready=0;
static int mzmc_fat_registered[2]={0,0};

static void MZMC_SetFsError(struct _reent *r,FRESULT fr)
{
    int error=EIO;
    switch(fr){
        case FR_NO_FILE:
        case FR_NO_PATH: error=ENOENT;break;
        case FR_INVALID_NAME:
        case FR_INVALID_PARAMETER: error=EINVAL;break;
        case FR_DENIED:
        case FR_EXIST: error=EACCES;break;
        case FR_NOT_READY:
        case FR_INVALID_DRIVE:
        case FR_NOT_ENABLED:
        case FR_NO_FILESYSTEM: error=ENODEV;break;
        case FR_NOT_ENOUGH_CORE: error=ENOMEM;break;
        default: break;
    }
    r->_errno=error;
}
static int MZMC_MapPath(const char *path,char out[MZMC_BRIDGE_PATH_MAX])
{
    const char *colon;
    const char *root;
    int length;
    if(!path)return 0;
    if(!strncmp(path,"mzusb:",6))root="usb";
    else if(!strncmp(path,"mzsd:",5))root="sd";
    else return 0;
    colon=strchr(path,':');
    if(!colon || strchr(colon+1,':'))return 0;
    length=snprintf(out,MZMC_BRIDGE_PATH_MAX,"%s%s",root,colon);
    return length>0 && length<MZMC_BRIDGE_PATH_MAX;
}
static int MZMC_OpenR(struct _reent *r,void *fileStruct,
                      const char *path,int flags,int mode)
{
    MZMC_File *file=(MZMC_File*)fileStruct;
    char target[MZMC_BRIDGE_PATH_MAX];
    FRESULT fr;
    (void)mode;
    if((flags&O_ACCMODE)!=O_RDONLY ||
        (flags&(O_CREAT|O_TRUNC|O_APPEND))){
        r->_errno=EROFS;return -1;
    }
    if(!file || !MZMC_MapPath(path,target)){
        r->_errno=EINVAL;return -1;
    }
    if(mzmc_exit_requested){r->_errno=EINTR;return -1;}
    memset(file,0,sizeof(*file));
    LWP_MutexLock(mzmc_fat_mutex);
    fr=f_open_char(&file->file,target,FA_READ|FA_OPEN_EXISTING);
    LWP_MutexUnlock(mzmc_fat_mutex);
    if(fr!=FR_OK){MZMC_SetFsError(r,fr);return -1;}
    file->opened=1;
    return 0;
}
/* devkitPro newlib passes its allocated per-fd fileStruct pointer directly. */
static MZMC_File *MZMC_Fd(void *fd) {return (MZMC_File*)fd;}
static int MZMC_CloseR(struct _reent *r,void *fd)
{
    MZMC_File *file=MZMC_Fd(fd);
    FRESULT fr;
    if(!file || !file->opened){r->_errno=EBADF;return -1;}
    LWP_MutexLock(mzmc_fat_mutex);
    fr=f_close(&file->file);
    LWP_MutexUnlock(mzmc_fat_mutex);
    file->opened=0;
    if(fr!=FR_OK){MZMC_SetFsError(r,fr);return -1;}
    return 0;
}
static ssize_t MZMC_ReadR(struct _reent *r,void *fd,char *data,size_t amount)
{
    MZMC_File *file=MZMC_Fd(fd);
    UINT got=0;
    FRESULT fr;
    if(!file || !file->opened){r->_errno=EBADF;return -1;}
    if(mzmc_exit_requested){r->_errno=EINTR;return -1;}
    if(!amount)return 0;
    if(!data){r->_errno=EINVAL;return -1;}
    if(amount>(size_t)UINT_MAX)amount=(size_t)UINT_MAX;
    LWP_MutexLock(mzmc_fat_mutex);
    fr=f_read(&file->file,data,(UINT)amount,&got);
    LWP_MutexUnlock(mzmc_fat_mutex);
    if(fr!=FR_OK){MZMC_SetFsError(r,fr);return -1;}
    return (ssize_t)got;
}
static off_t MZMC_SeekR(struct _reent *r,void *fd,off_t pos,int whence)
{
    MZMC_File *file=MZMC_Fd(fd);
    int64_t target;
    FRESULT fr;
    if(!file || !file->opened){r->_errno=EBADF;return -1;}
    if(mzmc_exit_requested){r->_errno=EINTR;return (off_t)-1;}
    LWP_MutexLock(mzmc_fat_mutex);
    if(whence==SEEK_SET)target=pos;
    else if(whence==SEEK_CUR)target=(int64_t)file->file.fptr+pos;
    else if(whence==SEEK_END)target=(int64_t)f_size(&file->file)+pos;
    else{
        LWP_MutexUnlock(mzmc_fat_mutex);
        r->_errno=EINVAL;return (off_t)-1;
    }
    /* devkitPPC newlib off_t is 64-bit. FatFs FSIZE_t may be 32-bit. */
    if(target<0 || (sizeof(FSIZE_t)<=4 && (uint64_t)target>UINT32_MAX)){
        LWP_MutexUnlock(mzmc_fat_mutex);
        r->_errno=(target<0?EINVAL:EOVERFLOW);
        return (off_t)-1;
    }
    fr=f_lseek(&file->file,(FSIZE_t)target);
    LWP_MutexUnlock(mzmc_fat_mutex);
    if(fr!=FR_OK){MZMC_SetFsError(r,fr);return (off_t)-1;}
    return (off_t)target;
}
static int MZMC_FstatR(struct _reent *r,void *fd,struct stat *st)
{
    MZMC_File *file=MZMC_Fd(fd);
    uint64_t length;
    if(!file || !file->opened || !st){r->_errno=EBADF;return -1;}
    LWP_MutexLock(mzmc_fat_mutex);
    length=(uint64_t)f_size(&file->file);
    LWP_MutexUnlock(mzmc_fat_mutex);
    if(sizeof(off_t)<=4 && length>INT32_MAX){r->_errno=EOVERFLOW;return -1;}
    memset(st,0,sizeof(*st));
    st->st_size=(off_t)length;
    st->st_mode=S_IFREG|0444;
    st->st_nlink=1;
    st->st_blksize=512;
    return 0;
}
static int MZMC_StatR(struct _reent *r,const char *path,struct stat *st)
{
    MZMC_File file;
    if(MZMC_OpenR(r,&file,path,O_RDONLY,0)!=0)return -1;
    if(MZMC_FstatR(r,&file,st)!=0){
        MZMC_CloseR(r,&file);
        return -1;
    }
    return MZMC_CloseR(r,&file);
}
static ssize_t MZMC_WriteR(struct _reent *r,void *fd,const char *buf,size_t len)
{
    (void)fd;(void)buf;(void)len;
    r->_errno=EROFS;return -1;
}
static const devoptab_t mzmc_usb_dev={
    .name="mzusb",.structSize=sizeof(MZMC_File),
    .open_r=MZMC_OpenR,.close_r=MZMC_CloseR,
    .write_r=MZMC_WriteR,.read_r=MZMC_ReadR,
    .seek_r=MZMC_SeekR,.fstat_r=MZMC_FstatR,
    .stat_r=MZMC_StatR
};
static const devoptab_t mzmc_sd_dev={
    .name="mzsd",.structSize=sizeof(MZMC_File),
    .open_r=MZMC_OpenR,.close_r=MZMC_CloseR,
    .write_r=MZMC_WriteR,.read_r=MZMC_ReadR,
    .seek_r=MZMC_SeekR,.fstat_r=MZMC_FstatR,
    .stat_r=MZMC_StatR
};
int MZMC_FatBridgeInstall(int usb)
{
    int slot=usb?1:0;
    const char *name=usb?"mzusb:":"mzsd:";
    if(mzmc_fat_registered[slot])return 1;
    if(FindDevice(name)>=0){
        errno=EBUSY;return 0; /* Never hijack another owner. */
    }
    if(!mzmc_fat_mutex_ready){
        if(LWP_MutexInit(&mzmc_fat_mutex,false)<0){
            errno=ENOMEM;return 0;
        }
        mzmc_fat_mutex_ready=1;
    }
    if(AddDevice(usb?&mzmc_usb_dev:&mzmc_sd_dev)<0){
        if(!mzmc_fat_registered[0]&&!mzmc_fat_registered[1]){
            LWP_MutexDestroy(mzmc_fat_mutex);
            mzmc_fat_mutex_ready=0;
        }
        errno=EMFILE;return 0;
    }
    mzmc_fat_registered[slot]=1;
    return 1;
}
void MZMC_FatBridgeUninstall(int usb)
{
    int slot=usb?1:0;
    if(mzmc_fat_registered[slot]){
        RemoveDevice(usb?"mzusb:":"mzsd:");
        mzmc_fat_registered[slot]=0;
    }
    if(mzmc_fat_mutex_ready &&
       !mzmc_fat_registered[0]&&!mzmc_fat_registered[1]){
        LWP_MutexDestroy(mzmc_fat_mutex);
        mzmc_fat_mutex_ready=0;
    }
}
