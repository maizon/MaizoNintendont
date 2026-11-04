/* MAIZO / WiiSX PS1 disc library (loader-side).
 * Native PS1 library and adapter, experimental on Wii hardware.
 *
 * No other DOL is launched. WiiSX links as an in-process backend
 * implementing maizo_ps1_backend_v1.h before PS1 emulation can start.
 * The list and image preflight work without the emulator installed.
 */
#include <strings.h>
#include "maizo_ps1_backend_v1.h"

#define MZPS1_PAGE 40
#define MZPS1_MAX_INDEX 4096
#define MZPS1_MAX_DEPTH 12
static char mzps1_names[MZPS1_PAGE][96];
static u8 mzps1_isdir[MZPS1_PAGE];
static char mzps1_path[288]={0};
static char mzps1_message[104]={0};
static int mzps1_loaded=0,mzps1_depth=0,mzps1_page=0;
static int mzps1_selected=0,mzps1_count=0,mzps1_total=0;
static int mzps1_bios_ok=0;

static int MZPS1_Supported(const char *name)
{
    const char *e=name?strrchr(name,'.'):NULL;
    if(!e)return 0;
    return !strcasecmp(e,".cue")||!strcasecmp(e,".bin")||
           !strcasecmp(e,".img")||!strcasecmp(e,".iso")||
           !strcasecmp(e,".chd")||!strcasecmp(e,".pbp")||
           !strcasecmp(e,".m3u");
}
static int MZPS1_Join(char *out,size_t capacity,
                       const char *folder,const char *name)
{
    int n;
    if(!out||!folder||!name||!name[0])return 0;
    /* Disc and directory names are read from FAT; never navigate above root. */
    if(!strcmp(name,".")||!strcmp(name,"..")||
       strchr(name,':')||strchr(name,'/')||strchr(name,'\\'))return 0;
    n=snprintf(out,capacity,"%s/%s",folder,name);
    return n>0&&(size_t)n<capacity;
}
static int MZPS1_PickRoot(void)
{
    DIR dir;
    const char *const volumes[]={GetRootDevice(),UseSD?"usb":"sd"};
    const char *const subdirs[]={"/ps1","/wiisx/isos","/PSXISOS"};
    int i,j;
    for(i=0;i<2;i++)for(j=0;j<3;j++){
        if(snprintf(mzps1_path,sizeof(mzps1_path),
                    "%s:%s",volumes[i],subdirs[j]) >=
           (int)sizeof(mzps1_path))continue;
        if(f_opendir_char(&dir,mzps1_path)==FR_OK){
            f_closedir(&dir);
            return 1;
        }
    }
    mzps1_path[0]=0;
    return 0;
}
static void MZPS1_BiosStatus(void)
{
    FIL f;
    const char *const locations[]={
        "usb:/wiisx/bios/SCPH1001.BIN",
        "sd:/wiisx/bios/SCPH1001.BIN",
        "usb:/ps1/bios/SCPH1001.BIN",
        "sd:/ps1/bios/SCPH1001.BIN"};
    unsigned int i;
    mzps1_bios_ok=0;
    for(i=0;i<sizeof(locations)/sizeof(locations[0]);i++)
        if(f_open_char(&f,locations[i],FA_READ|FA_OPEN_EXISTING)==FR_OK){
            if(f_size(&f)==524288)mzps1_bios_ok=1;
            f_close(&f);
            if(mzps1_bios_ok)break;
        }
}
static void MZPS1_Scan(void)
{
    DIR d;
    FILINFO item;
    int indexed=0,shown=0;
    FRESULT r;
    mzps1_loaded=1;mzps1_count=0;mzps1_total=0;
    if(!mzps1_path[0]&&!MZPS1_PickRoot()){
        snprintf(mzps1_message,sizeof(mzps1_message),
                 "Crie USB:/ps1 ou SD:/ps1 (tambem aceita /wiisx/isos)");
        return;
    }
    r=f_opendir_char(&d,mzps1_path);
    if(r!=FR_OK){
        snprintf(mzps1_message,sizeof(mzps1_message),
                 "Pasta PS1 indisponivel (FAT %d)",(int)r);
        return;
    }
    mzps1_message[0]=0;
    while(indexed<MZPS1_MAX_INDEX &&
          f_readdir(&d,&item)==FR_OK&&item.fname[0]){
        const char *name=wchar_to_char(item.fname);
        int isdir=(item.fattrib&AM_DIR)?1:0;
        if(!name||!name[0]||name[0]=='.')continue;
        if(!isdir&&!MZPS1_Supported(name))continue;
        /* Never silently truncate a FAT filename and open another file. */
        if(strlen(name)>=sizeof(mzps1_names[0]))continue;
        if(indexed>=mzps1_page*MZPS1_PAGE&&shown<MZPS1_PAGE){
            snprintf(mzps1_names[shown],sizeof(mzps1_names[shown]),
                     "%s",name);
            mzps1_isdir[shown]=(u8)isdir;
            shown++;
        }
        indexed++;
    }
    f_closedir(&d);
    mzps1_count=shown;mzps1_total=indexed;
    if(mzps1_selected>=shown)mzps1_selected=shown?shown-1:0;
    if(indexed>=MZPS1_MAX_INDEX)
        snprintf(mzps1_message,sizeof(mzps1_message),
                "Limite: %d itens por pasta",MZPS1_MAX_INDEX);
}
static void MZPS1_Move(int delta)
{
    int target,page;
    if(!mzps1_loaded)MZPS1_Scan();
    if(mzps1_total<=0)return;
    target=mzps1_page*MZPS1_PAGE+mzps1_selected+delta;
    if(target<0)target=mzps1_total-1;
    if(target>=mzps1_total)target=0;
    page=target/MZPS1_PAGE;
    if(page!=mzps1_page){mzps1_page=page;MZPS1_Scan();}
    mzps1_selected=target%MZPS1_PAGE;
}
static void MZPS1_Back(void)
{
    char *slash;
    if(mzps1_depth<=0)return;
    slash=strrchr(mzps1_path,'/');
    if(!slash || !strchr(mzps1_path,':') ||
       slash<=strchr(mzps1_path,':')+1)return;
    *slash=0;
    mzps1_depth--;mzps1_page=0;mzps1_selected=0;
    MZPS1_Scan();
}
/* CUE sheets can reference multiple tracks (including CDDA).
 * Only validate that their relative media files exist. Actual track
 * interpretation/decoding remains the responsibility of the WiiSX core.
 * At most 8 KiB is inspected on the UI thread; large/complex sheets are
 * rechecked by the future core, not silently claimed compatible.
 */
static int MZPS1_CheckCue(FIL *cue,const char *cue_path,
                         char *reason,size_t reason_len)
{
    char text[8193],ref[256],full[512],base[384];
    char *line,*end,*name,*term,*slash;
    FRESULT r;UINT got=0;
    int references=0;
    FIL referenced;
    r=f_read(cue,text,8192,&got);
    if(r!=FR_OK){
        snprintf(reason,reason_len,"Erro lendo arquivo CUE (FAT %d)",(int)r);
        return -2;
    }
    text[got]=0;
    if(snprintf(base,sizeof(base),"%s",cue_path)>=(int)sizeof(base))
        return -5;
    slash=strrchr(base,'/');
    if(!slash)return -5;
    slash[1]=0;
    line=text;
    while(*line){
        end=strpbrk(line,"\r\n");
        if(end){*end=0;}
        while(*line==' '||*line=='\t')line++;
        if(!strncasecmp(line,"FILE",4)&&
           (line[4]==' '||line[4]=='\t')){
            name=line+4;
            while(*name==' '||*name=='\t')name++;
            if(*name=='"'){
                name++;term=strchr(name,'"');
            }else{
                term=name;
                while(*term&&*term!=' '&&*term!='\t')term++;
            }
            if(!term||term==name||(size_t)(term-name)>=sizeof(ref)){
                snprintf(reason,reason_len,"CUE: faixa com nome invalido");
                return -3;
            }
            memcpy(ref,name,(size_t)(term-name));
            ref[term-name]=0;
            /* Untrusted CUE paths must never escape the PS1 image folder. */
            if(ref[0]=='/'||ref[0]=='\\'||
               strchr(ref,':')||strstr(ref,"..")||
               strchr(ref,'/')||strchr(ref,'\\')){
                snprintf(reason,reason_len,"CUE: use faixas na mesma pasta");
                return -3;
            }
            if(snprintf(full,sizeof(full),"%s%s",base,ref)>=(int)sizeof(full))
                return -5;
            r=f_open_char(&referenced,full,FA_READ|FA_OPEN_EXISTING);
            if(r!=FR_OK){
                snprintf(reason,reason_len,"CUE: faixa %.43s ausente",ref);
                return -4;
            }
            f_close(&referenced);
            references++;
        }
        if(!end)break;
        line=end+1;
        while(*line=='\r'||*line=='\n')line++;
    }
    if(references==0){
        snprintf(reason,reason_len,"CUE sem linha FILE valida");
        return -3;
    }
    snprintf(reason,reason_len,"CUE: %d faixa(s) referenciadas",references);
    return 0;
}

static int MZPS1_CheckPlaylist(FIL *file,const char *m3u_path,
                              char *reason,size_t reason_len)
{
    char text[8193],base[384],full[512],entry[256];
    char *line,*end,*slash;UINT got=0;FRESULT r;int count=0;
    FIL disc;size_t n;
    r=f_read(file,text,8192,&got);
    if(r!=FR_OK){
        snprintf(reason,reason_len,"Erro lendo lista M3U (FAT %d)",(int)r);
        return -2;
    }
    text[got]=0;
    if(snprintf(base,sizeof(base),"%s",m3u_path)>=(int)sizeof(base))
        return -5;
    slash=strrchr(base,'/');
    if(!slash)return -5;
    slash[1]=0;
    line=text;
    while(*line){
        end=strpbrk(line,"\r\n");
        if(end)*end=0;
        while(*line==' '||*line=='\t')line++;
        n=strlen(line);
        while(n>0&&(line[n-1]==' '||line[n-1]=='\t'))line[--n]=0;
        if(*line!='#' && n){
            if(n>=sizeof(entry) || line[0]=='/'||line[0]=='\\' ||
               strchr(line,':')||strstr(line,"..")||
               strchr(line,'/')||strchr(line,'\\')){
                snprintf(reason,reason_len,"M3U: caminho de disco inseguro");
                return -3;
            }
            snprintf(entry,sizeof(entry),"%s",line);
            if(!MZPS1_Supported(entry) ||
               !strcasecmp(strrchr(entry,'.'),".m3u")){
                snprintf(reason,reason_len,"M3U: extensao nao permitida");
                return -3;
            }
            if(snprintf(full,sizeof(full),"%s%s",base,entry)>=
               (int)sizeof(full))return -5;
            r=f_open_char(&disc,full,FA_READ|FA_OPEN_EXISTING);
            if(r!=FR_OK){
                snprintf(reason,reason_len,"M3U: disco %.41s ausente",entry);
                return -4;
            }
            f_close(&disc);
            count++;
        }
        if(!end)break;
        line=end+1;
        while(*line=='\r'||*line=='\n')line++;
    }
    if(!count){
        snprintf(reason,reason_len,"M3U sem discos validos");return -3;
    }
    snprintf(reason,reason_len,"M3U: %d disco(s) encontrados",count);
    return 0;
}

/* Preflight never promises a compatible or playable PS1 game. The WiiSX
 * core itself is responsible for cue tracks, CDDA, CHD and region handling. */
static int MZPS1_CheckImage(const char *path,char *reason,size_t reason_len)
{
    FIL f;FRESULT r;UINT n=0;u8 head[16]={0};const char *ext=strrchr(path,'.');
    if(!ext)return -1;
    r=f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING);
    if(r!=FR_OK){
        snprintf(reason,reason_len,"Arquivo inacessivel (FAT %d)",(int)r);
        return -2;
    }
    if(f_size(&f)<16 && strcasecmp(ext,".cue") &&
       strcasecmp(ext,".m3u")){
        f_close(&f);
        snprintf(reason,reason_len,"Imagem pequena demais");
        return -3;
    }
    if(!strcasecmp(ext,".cue")){
        int cue_status=MZPS1_CheckCue(&f,path,reason,reason_len);
        f_close(&f);
        return cue_status;
    }
    if(!strcasecmp(ext,".m3u")){
        int status=MZPS1_CheckPlaylist(&f,path,reason,reason_len);
        f_close(&f);
        return status;
    }
    r=f_read(&f,head,sizeof(head),&n);
    f_close(&f);
    if(r!=FR_OK||n!=sizeof(head)){
        snprintf(reason,reason_len,"Falha lendo imagem PS1 (FAT %d)",(int)r);
        return -2;
    }
    if(!strcasecmp(ext,".chd")&&memcmp(head,"MComprHD",8)){
        snprintf(reason,reason_len,"Cabecalho CHD invalido");
        return -3;
    }
    if(!strcasecmp(ext,".pbp")&&
       !(head[0]==0&&head[1]=='P'&&head[2]=='B'&&head[3]=='P')){
        snprintf(reason,reason_len,"Cabecalho PBP invalido");
        return -3;
    }
    /* A cue may reference several audio/data tracks. Never mistake a
     * successful cue open for a successful full-disc validation. */
    snprintf(reason,reason_len,"Arquivo acessivel; validacao final pelo WiiSX");
    return 0;
}
static void MZPS1_Open(void)
{
    char path[384];
    const MZPS1_BackendV1 *backend=NULL;
    int result;
    if(!mzps1_loaded)MZPS1_Scan();
    if(!mzps1_count)return;
    if(!MZPS1_Join(path,sizeof(path),mzps1_path,
                    mzps1_names[mzps1_selected])){
        snprintf(mzps1_message,sizeof(mzps1_message),
                "Nome/caminho invalido ou longo");
        return;
    }
    if(mzps1_isdir[mzps1_selected]){
        if(mzps1_depth>=MZPS1_MAX_DEPTH){
            snprintf(mzps1_message,sizeof(mzps1_message),
                     "Limite de pastas PS1 atingido");
            return;
        }
        if(strlen(path)>=sizeof(mzps1_path)){
            snprintf(mzps1_message,sizeof(mzps1_message),
                     "Pasta muito longa");
            return;
        }
        snprintf(mzps1_path,sizeof(mzps1_path),"%s",path);
        mzps1_depth++;mzps1_page=0;mzps1_selected=0;
        MZPS1_Scan();return;
    }
    /* mzusb:/ and mzsd:/ POSIX paths have one extra prefix character.
     * The shared newlib bridge enforces 320 bytes including NUL. */
    if(strlen(path)>313){
        snprintf(mzps1_message,sizeof(mzps1_message),
                 "Caminho PS1 excede limite de 320 bytes");
        return;
    }
    if(MZPS1_CheckImage(path,mzps1_message,
                        sizeof(mzps1_message))<0)return;
    /* Never claim PS1 execution for a linked WiiSX source archive alone.
     * This is an in-process interface, NOT a second DOL launcher. */
    backend=MZPS1_GetNativeBackend();
    if(!backend||backend->abi!=MZPS1_NATIVE_ABI ||
       backend->struct_size<sizeof(*backend)||!backend->boot){
        snprintf(mzps1_message,sizeof(mzps1_message),
                "WiiSX nativo nao vinculado (PS1 em desenvolvimento)");
        return;
    }
    result=backend->boot(path,NULL);
    if(result!=0)
        snprintf(mzps1_message,sizeof(mzps1_message),
                 "WiiSX: falha de inicializacao (%d)",result);
    else
        snprintf(mzps1_message,sizeof(mzps1_message),
                 "WiiSX retornou ao MAIZO");
    mzps1_loaded=0; /* Reload after GPU/FatFs may have changed. */
}
static void MZPS1_Draw(void)
{
    int i,first;
    u32 accent=MZ8_AccentColor();
    if(!mzps1_loaded){
        MZPS1_Scan();
        MZPS1_BiosStatus();
    }
    MZ5_Frame("PLAYSTATION");
    MZ10_Round(22,78,596,350,0x0A1220EBu);
    MZ10_Round(34,90,569,52,0x1A2D49DEu);
    GRRLIB_Rectangle(34,90,4,52,accent,true);
    PrintFormat(19,MZ10_INK,48,99,"PLAYSTATION 1");
    PrintFormat(11,MZ10_SOFT,48,124,
                "Biblioteca PS1 | WiiSX 4.2.2 (modulo experimental)");
    MZ10_Round(38,151,566,36,0x142138D9u);
    PrintFormat(11,MZ10_SOFT,47,160,"%.57s",mzps1_path);
    PrintFormat(11,MZ10_INK,523,160,"%d/%d",
        mzps1_total?mzps1_page*MZPS1_PAGE+mzps1_selected+1:0,
        mzps1_total);
    first=mzps1_selected-3;
    if(first>mzps1_count-6)first=mzps1_count-6;
    if(first<0)first=0;
    for(i=0;i<6&&first+i<mzps1_count;i++){
        int row=first+i,y=198+i*30;
        if(row==mzps1_selected)
            MZ10_Round(38,y-2,562,28,0x207FADCDu);
        PrintFormat(13,row==mzps1_selected?MZ10_INK:MZ10_SOFT,
                49,y+5,"%s %.57s",
                mzps1_isdir[row]?"[PASTA]":"[CD]",
                mzps1_names[row]);
    }
    if(mzps1_total==0){
        PrintFormat(14,MZ10_SOFT,63,245,"Nenhum jogo de PS1 nesta pasta.");
    }
    PrintFormat(11,MZ10_SOFT,47,390,
        "BIOS: %s | Formatos: CUE/BIN/ISO/IMG/CHD/PBP/M3U",
        mzps1_bios_ok?"SCPH1001 detectada":"HLE/externa");
    PrintFormat(11,accent,45,414,"%.91s",mzps1_message);
    MZ5_RenderFooter("L/R Abas   A Abrir   X Ajustes   B Voltar");
}
