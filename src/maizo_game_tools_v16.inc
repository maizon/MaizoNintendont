/* MAIZO v1.6: conservative per-title launch counter and settings backups.
 * Never blocks GameCube launch on I/O failure; no changes to kernel gameplay.
 */
#define MZ16_STAT_MAGIC 0x4D5A5331u
typedef struct {u32 magic,launches,check;} MZ16_Stat;
static void MZ16_StatPath(const gameinfo *g,char *out,size_t n)
{
    char id[7]={0};
    if(!MZ_Id(g,id)){if(n)out[0]=0;return;}
    snprintf(out,n,"%s:/apps/MaizoNintendont/profiles/stats_%s.dat",
             GetRootDevice(),id);
}
static u32 MZ16_Launches(const gameinfo *g)
{
    char path[192];MZ16_Stat stat;FIL f;UINT rd=0;
    MZ16_StatPath(g,path,sizeof(path));
    if(!path[0]||f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 0;
    if(f_size(&f)!=sizeof(stat) ||
       f_read(&f,&stat,sizeof(stat),&rd)!=FR_OK ||
       rd!=sizeof(stat) || stat.magic!=MZ16_STAT_MAGIC ||
       stat.check!=(stat.magic^stat.launches^0xAD370D81u)){
        f_close(&f);return 0;
    }
    f_close(&f);return stat.launches;
}
static void MZ16_RecordLaunch(const gameinfo *g)
{
    char path[192];FIL f;UINT wr=0;MZ16_Stat stat;
    MZ16_StatPath(g,path,sizeof(path));
    if(!path[0])return;
    stat.magic=MZ16_STAT_MAGIC;
    stat.launches=MZ16_Launches(g);
    if(stat.launches!=0xFFFFFFFFu)stat.launches++;
    stat.check=stat.magic^stat.launches^0xAD370D81u;
    MZ5_Dir();
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return;
    f_write(&f,&stat,sizeof(stat),&wr);
    f_close(&f);
}
static void MZ16_BackupPath(const gameinfo *g,int video,char *out,size_t n)
{
    char id[7]={0};
    if(!MZ_Id(g,id)){if(n)out[0]=0;return;}
    snprintf(out,n,"%s:/apps/MaizoNintendont/backups/%s_%s.bak",
             GetRootDevice(),id,video?"video":"prefs");
}
/* Copy only two known small files, never a ROM, save game, or controller.ini.
 * Refuse invalid/truncated originals and backups. */
static int MZ16_CopyPref(const char *src,const char *dst,int video)
{
    FIL file;UINT rd=0,wr=0;u8 buf[sizeof(MZ5_Profile)];u32 length;
    if(!src[0]||!dst[0]||!strcmp(src,dst))return 0;
    if(f_open_char(&file,src,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 0;
    length=(u32)f_size(&file);
    if(length!=(video?sizeof(MZGC_Video):sizeof(MZ5_Profile)) ||
       f_read(&file,buf,length,&rd)!=FR_OK || rd!=length){
        f_close(&file);return 0;
    }
    f_close(&file);
    if(video){
        MZGC_Video v;memcpy(&v,buf,sizeof(v));
        if(!MZGC_Valid(&v,0)||v.checksum!=MZGC_Sum(&v))return 0;
    }else{
        MZ5_Profile p;int i;
        memcpy(&p,buf,sizeof(p));
        if(p.magic!=MZ5_PROFILE_MAGIC)return 0;
        for(i=0;i<8;i++)if(p.values[i]>((i==4)?5:2))return 0;
    }
    if(f_open_char(&file,dst,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return 0;
    if(f_write(&file,buf,length,&wr)!=FR_OK || wr!=length){
        f_close(&file);return 0;
    }
    f_close(&file);
    return 1;
}
static int MZ16_BackupRestore(const gameinfo *g,int restore)
{
    char current[192],backup[192];int ok=0;
    MZ5_Dir();
    MZ5_ProfilePath(g,current,sizeof(current));
    MZ16_BackupPath(g,0,backup,sizeof(backup));
    ok+=restore?MZ16_CopyPref(backup,current,0):
                MZ16_CopyPref(current,backup,0);
    MZGC_Path(g,0,current,sizeof(current));
    MZ16_BackupPath(g,1,backup,sizeof(backup));
    ok+=restore?MZ16_CopyPref(backup,current,1):
                MZ16_CopyPref(current,backup,1);
    return ok;
}
