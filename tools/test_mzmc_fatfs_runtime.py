#!/usr/bin/env python3
"""Compile the REAL FATFS/newlib bridge as native C and execute real API tests.

FatFs, Wii LWP, and newlib are replaced by narrow host-side mocks; the
bridge implementation itself is not translated or simulated. This verifies
read/seek/stat/error semantics, not Wii USB hardware or codec playback.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

HEADERS={
"gccore.h":"""#pragma once
#include <stdint.h>
#include <stdbool.h>
typedef uint8_t u8;
typedef uint32_t u32;
""",
"ogc/lwp.h":"""#pragma once
#include <stdbool.h>
typedef int mutex_t;
static inline int LWP_MutexInit(mutex_t *p,bool recursive){(void)recursive;*p=1;return 0;}
static inline int LWP_MutexLock(mutex_t m){(void)m;return 0;}
static inline int LWP_MutexUnlock(mutex_t m){(void)m;return 0;}
static inline int LWP_MutexDestroy(mutex_t m){(void)m;return 0;}
""",
"sys/iosupport.h":"""#pragma once
#include <stddef.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <stdint.h>
struct _reent{int _errno;};
typedef struct {
 const char *name;int structSize;
 int (*open_r)(struct _reent*,void*,const char*,int,int);
 int (*close_r)(struct _reent*,void*);
 ssize_t (*write_r)(struct _reent*,void*,const char*,size_t);
 ssize_t (*read_r)(struct _reent*,void*,char*,size_t);
 off_t (*seek_r)(struct _reent*,void*,off_t,int);
 int (*fstat_r)(struct _reent*,void*,struct stat*);
 int (*stat_r)(struct _reent*,const char*,struct stat*);
} devoptab_t;
int FindDevice(const char*);
int AddDevice(const devoptab_t*);
int RemoveDevice(const char*);
""",
"ff.h":"""#pragma once
#include <stdint.h>
typedef unsigned int UINT;
typedef uint64_t FSIZE_t;
typedef struct {FSIZE_t fptr;struct{FSIZE_t objsize;} obj;int opened;} FIL;
typedef enum {FR_OK=0,FR_NO_FILE=4,FR_NO_PATH=5,FR_INVALID_NAME=6,
FR_DENIED=7,FR_EXIST=8,FR_NOT_READY=9,FR_INVALID_DRIVE=11,
FR_NOT_ENABLED=12,FR_NO_FILESYSTEM=13,FR_NOT_ENOUGH_CORE=17,
FR_INVALID_PARAMETER=19} FRESULT;
#define FA_READ 1
#define FA_OPEN_EXISTING 0
#define f_size(x) ((x)->obj.objsize)
FRESULT f_read(FIL*,void*,UINT,UINT*);
FRESULT f_lseek(FIL*,FSIZE_t);
FRESULT f_close(FIL*);
""",
"ff_utf8.h":"""#pragma once
#include "ff.h"
FRESULT f_open_char(FIL*,const char*,unsigned char);
"""
}
MAIN=r"""
#include <assert.h>
#include <stddef.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <errno.h>
#include "sys/iosupport.h"
#include "ff_utf8.h"
volatile int mzmc_exit_requested=0;
static const devoptab_t *devices[2];
static const char payload[]="MAIZO original MPlayer test bytes";
int FindDevice(const char *name){
    if(strcmp(name,"mzusb:")==0)return devices[0]?0:-1;
    if(strcmp(name,"mzsd:")==0)return devices[1]?1:-1;
    return -1;
}
int AddDevice(const devoptab_t *d){
    int idx=strcmp(d->name,"mzusb")==0?0:1;
    if(devices[idx])return -1;
    devices[idx]=d;return idx;
}
int RemoveDevice(const char *name){
    int idx=strcmp(name,"mzusb:")==0?0:1;
    devices[idx]=NULL;return 0;
}
FRESULT f_open_char(FIL *f,const char *path,unsigned char mode){
    (void)mode;
    if(strcmp(path,"usb:/media/videos/test.mp4") &&
       strcmp(path,"sd:/media/videos/test.mp4"))return FR_NO_FILE;
    f->opened=1;f->fptr=0;f->obj.objsize=sizeof(payload)-1;
    return FR_OK;
}
FRESULT f_read(FIL *f,void *dst,UINT size,UINT *read){
    FSIZE_t available=f->fptr<f->obj.objsize?f->obj.objsize-f->fptr:0;
    if(size>available)size=(UINT)available;
    if(size)memcpy(dst,payload+f->fptr,size);
    f->fptr+=size;*read=size;return FR_OK;
}
FRESULT f_lseek(FIL *f,FSIZE_t target){f->fptr=target;return FR_OK;}
FRESULT f_close(FIL *f){f->opened=0;return FR_OK;}
int MZMC_FatBridgeInstall(int);
void MZMC_FatBridgeUninstall(int);
int main(void){
    struct _reent r={0};
    void *f;
    char buf[64]={0};
    struct stat st;
    const devoptab_t *d;
    assert(MZMC_FatBridgeInstall(1)==1);
    assert(MZMC_FatBridgeInstall(1)==1);
    d=devices[0];assert(d && d->structSize>0);
    f=calloc(1,(size_t)d->structSize);assert(f);
    assert(d->open_r(&r,f,"mzusb:/media/videos/test.mp4",O_RDONLY,0)==0);
    mzmc_exit_requested=1;
    assert(d->read_r(&r,f,buf,5)==-1 && r._errno==EINTR);
    assert(d->seek_r(&r,f,2,SEEK_SET)==(off_t)-1 && r._errno==EINTR);
    mzmc_exit_requested=0;
    assert(d->read_r(&r,f,buf,5)==5 && !memcmp(buf,"MAIZO",5));
    assert(d->seek_r(&r,f,2,SEEK_SET)==2);
    assert(d->read_r(&r,f,buf,5)==5 && !memcmp(buf,"IZO o",5));
    assert(d->fstat_r(&r,f,&st)==0 && st.st_size==(off_t)(sizeof(payload)-1));
    assert(d->seek_r(&r,f,0,SEEK_END)==(off_t)(sizeof(payload)-1));
    assert(d->read_r(&r,f,buf,5)==0);
    assert(d->seek_r(&r,f,-5,SEEK_SET)==(off_t)-1 && r._errno==EINVAL);
    mzmc_exit_requested=1;
    assert(d->close_r(&r,f)==0); /* release must work during cancellation */
    mzmc_exit_requested=0;
    assert(d->read_r(&r,f,buf,1)==-1 && r._errno==EBADF);
    assert(d->open_r(&r,f,"mzusb:/missing.mp4",O_RDONLY,0)==-1 &&
           r._errno==ENOENT);
    assert(d->open_r(&r,f,"mzusb:/media/videos/test.mp4",O_WRONLY,0)==-1 &&
           r._errno==EROFS);
    assert(d->stat_r(&r,"mzusb:/media/videos/test.mp4",&st)==0);
    free(f);
    assert(MZMC_FatBridgeInstall(0)==1);
    assert(devices[1]!=NULL);
    f=calloc(1,(size_t)devices[1]->structSize);assert(f);
    assert(devices[1]->open_r(&r,f,"mzsd:/media/videos/test.mp4",
           O_RDONLY,0)==0);
    assert(devices[1]->close_r(&r,f)==0);
    free(f);
    MZMC_FatBridgeUninstall(1);
    assert(devices[0]==NULL && devices[1]!=NULL);
    MZMC_FatBridgeUninstall(0);
    assert(devices[1]==NULL);
    puts("PASS: actual MAIZO bridge open/read/seek/stat/failures/USB+SD/cleanup");
    return 0;
}
"""
with TemporaryDirectory() as folder:
    root=Path(folder)
    for name,data in HEADERS.items():
        path=root/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(data)
    test=root/"test.c"
    test.write_text(MAIN)
    executable=root/"bridge-test"
    subprocess.run(["cc","-std=c11","-D_DEFAULT_SOURCE","-Wall","-Wextra",
                    "-Werror","-I",str(root),str(test),
                    str(Path("src/maizo_wiimc3_fatfs_bridge.c")),
                    "-o",str(executable)],check=True)
    subprocess.run([str(executable)],check=True)
