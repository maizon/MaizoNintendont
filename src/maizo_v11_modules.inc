/* Module registry v1: read-only discovery, bounded and non-executable.
 * Never execute an untrusted DOL or claim that a manifest is a player.
 */
#define MZ11_MODULE_LIMIT 12
typedef struct {
    char id[32];
    char path[192];
    u32 size;
} MZ11_Module;
static MZ11_Module mz11_modules[MZ11_MODULE_LIMIT];
static int mz11_module_count=0;
static void MZ11_ScanModules(void)
{
    const char *roots[]={"sd:/apps/MaizoNintendont/modules",
                         "usb:/apps/MaizoNintendont/modules"};
    DIR dir;FILINFO ent;FIL boot;
    int r;
    mz11_module_count=0;
    for(r=0;r<2;r++){
        if(f_opendir_char(&dir,roots[r])!=FR_OK)continue;
        while(mz11_module_count<MZ11_MODULE_LIMIT &&
              f_readdir(&dir,&ent)==FR_OK && ent.fname[0]){
            const char *name=wchar_to_char(ent.fname);
            char path[192];int i,valid=1;
            if(!(ent.fattrib&AM_DIR)||!name)continue;
            if(strlen(name)<1||strlen(name)>30)continue;
            for(i=0;name[i];i++)
                if(!((name[i]>='a'&&name[i]<='z')||
                     (name[i]>='0'&&name[i]<='9')||
                     name[i]=='_'||name[i]=='-'))valid=0;
            if(!valid)continue;
            if(snprintf(path,sizeof(path),"%s/%s/boot.dol",
                        roots[r],name)>=(int)sizeof(path))continue;
            if(f_open_char(&boot,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)
                continue;
            if(f_size(&boot)<256||f_size(&boot)>12u*1024u*1024u){
                f_close(&boot);continue;
            }
            snprintf(mz11_modules[mz11_module_count].id,32,"%s",name);
            snprintf(mz11_modules[mz11_module_count].path,192,"%s",path);
            mz11_modules[mz11_module_count].size=f_size(&boot);
            f_close(&boot);
            mz11_module_count++;
        }
        f_closedir(&dir);
    }
    /* WiiMC's upstream runtime has hard-coded apps/wiimc resources.
       Keep its complete directory intact, instead of relocating its DOL. */
    if(mz11_module_count<MZ11_MODULE_LIMIT){
        for(r=0;r<2;r++){
            const char *root=r?"usb":"sd";
            char path[192];FIL f;
            snprintf(path,sizeof(path),"%s:/apps/wiimc/boot.dol",root);
            if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)
                continue;
            if(f_size(&f)>=256 && f_size(&f)<=12u*1024u*1024u){
                MZ11_Module *mod=&mz11_modules[mz11_module_count++];
                snprintf(mod->id,sizeof(mod->id),"wiimc-sslc");
                snprintf(mod->path,sizeof(mod->path),"%s",path);
                mod->size=f_size(&f);
                f_close(&f);
                break;
            }
            f_close(&f);
        }
    }
}
