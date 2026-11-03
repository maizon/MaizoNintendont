/* Maizo v1.1 paged FAT media list: 48 names in RAM, up to 8192 on disk. */
#define MZ11_MEDIA_TOTAL_MAX 8192
static int mz11_media_page=0,mz11_media_total=0;
static void MZ11_MediaScan(void)
{
    DIR directory;
    FILINFO entry;
    FRESULT result;
    int indexed=0,found=0,i;
    /* Prefer the mounted device selected in Maizo before fallback. */
    const char *roots[]={GetRootDevice(),UseSD?"usb":"sd"};
    mz11_media_loaded=1;
    mz11_media_count=0;
    if(!mz11_media_path[0]){
        for(i=0;i<2;i++){
            snprintf(mz11_media_path,sizeof(mz11_media_path),
               "%s:/media/%s",roots[i],
               mz11_media_categories[mz11_media_category]);
            if(f_opendir_char(&directory,mz11_media_path)==FR_OK)break;
        }
        if(i==2){
            mz11_media_path[0]=0;mz11_media_total=0;
            snprintf(mz11_media_message,sizeof(mz11_media_message),
                "Crie USB:/media/%s (ou SD:/media/%s)",
                mz11_media_categories[mz11_media_category],
                mz11_media_categories[mz11_media_category]);
            return;
        }
    }else{
        result=f_opendir_char(&directory,mz11_media_path);
        if(result!=FR_OK){
            mz11_media_total=0;
            snprintf(mz11_media_message,sizeof(mz11_media_message),
                "Falha ao abrir pasta (FAT %d)",(int)result);
            return;
        }
    }
    mz11_media_message[0]=0;
    while(indexed<MZ11_MEDIA_TOTAL_MAX &&
          f_readdir(&directory,&entry)==FR_OK&&entry.fname[0]){
        const char *name=wchar_to_char(entry.fname);
        if(!name||!name[0]||name[0]=='.')continue;
        if(!(entry.fattrib&AM_DIR)&&!MZ11_MediaSupported(name))continue;
        if(indexed>=mz11_media_page*MZ11_MEDIA_MAX &&
           found<MZ11_MEDIA_MAX){
            snprintf(mz11_media_names[found],
                sizeof(mz11_media_names[found]),"%.95s",name);
            mz11_media_dirs[found]=(entry.fattrib&AM_DIR)?1:0;
            found++;
        }
        indexed++;
    }
    f_closedir(&directory);
    mz11_media_count=found;
    mz11_media_total=indexed;
    if(mz11_media_pos>=found)mz11_media_pos=found?found-1:0;
    if(indexed>=MZ11_MEDIA_TOTAL_MAX)
        snprintf(mz11_media_message,sizeof(mz11_media_message),
                 "Limite de %d arquivos por pasta.",MZ11_MEDIA_TOTAL_MAX);
}
static void MZ11_MediaMove(int direction)
{
    int index,desired_page;
    if(!mz11_media_loaded)MZ11_MediaScan();
    if(mz11_media_total<1)return;
    index=mz11_media_page*MZ11_MEDIA_MAX+mz11_media_pos+direction;
    if(index<0)index=mz11_media_total-1;
    if(index>=mz11_media_total)index=0;
    desired_page=index/MZ11_MEDIA_MAX;
    if(desired_page!=mz11_media_page){
        mz11_media_page=desired_page;
        MZ11_MediaScan();
    }
    mz11_media_pos=index%MZ11_MEDIA_MAX;
}
