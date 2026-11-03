/* MAIZO adapter for the WiiMC-SSLC MPlayer subtitle directory interface.
 * The SSLC core calls BrowserGetSub*; it expects WiiMC's browser-owned list.
 * MAIZO uses the already-mounted Nintendont FatFs volume instead.
 * Adapt the original file discovery; no external DOL and no new decoder.
 */
static DIR mzmc_subdir;
static int mzmc_subdir_open=0;
void BrowserGetSubInit(void)
{
    if(mzmc_subdir_open){
        f_closedir(&mzmc_subdir);
        mzmc_subdir_open=0;
    }
    if(mz11_media_path[0] &&
       f_opendir_char(&mzmc_subdir,mz11_media_path)==FR_OK)
        mzmc_subdir_open=1;
}
char *BrowserGetSub(char *filename)
{
    FILINFO entry;
    if(!filename||!mzmc_subdir_open)return NULL;
    for(;;){
        const char *name;
        if(f_readdir(&mzmc_subdir,&entry)!=FR_OK ||
           !entry.fname[0]){
            f_closedir(&mzmc_subdir);mzmc_subdir_open=0;
            return NULL;
        }
        if(entry.fattrib&AM_DIR)continue;
        name=wchar_to_char(entry.fname);
        if(!name||!name[0])continue;
        snprintf(filename,256,"%.255s",name);
        return filename;
    }
}
int BrowserFindSub(char *name)
{
    char full[320];
    FIL f;
    if(!name||!name[0]||strchr(name,'/')||strchr(name,'\\'))
        return 0;
    if(snprintf(full,sizeof(full),"%s/%s",mz11_media_path,name)
       >=(int)sizeof(full))return 0;
    if(f_open_char(&f,full,FA_READ|FA_OPEN_EXISTING)!=FR_OK)
        return 0;
    f_close(&f);
    return 1;
}
