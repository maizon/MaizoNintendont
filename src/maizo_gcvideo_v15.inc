/* MAIZO GameCube video profiles v1.5.
 * Uses ONLY upstream-supported NIN_CFG VideoScale (0 or 40..120 => 640..720)
 * and VideoOffset (-20..20). No GX/VI hooks in running games, no kernel patch.
 * Profiles are device-local, versioned and checksum-validated.
 */
#define MZGC_MAGIC 0x4D5A4756u
typedef struct {
    u32 magic;
    u8 version,mode,width;
    s8 offset;
    u32 checksum;
} MZGC_Video;
static void MZGC_Default(MZGC_Video *v)
{
    memset(v,0,sizeof(*v));v->magic=MZGC_MAGIC;v->version=1;
}
static int MZGC_Valid(const MZGC_Video *v,int tv)
{
    if(v->magic!=MZGC_MAGIC || v->version!=1)return 0;
    if(v->mode>(tv?0:4))return 0;
    if(v->width && (v->width<40 || v->width>120))return 0;
    if(v->offset < -20 || v->offset > 20)return 0;
    return 1;
}
static u32 MZGC_Sum(const MZGC_Video *v)
{
    const u8 *s=(const u8*)v;
    u32 h=2166136261u;
    int i;
    for(i=0;i<8;i++)h=(h^s[i])*16777619u;
    return h;
}
static void MZGC_Path(const gameinfo *g,int tv,char *path,size_t n)
{
    char id[7]={0};
    if(tv>=1 && tv<=3){
        static const char *const names[]={"","tv14","tv29","tvled"};
        snprintf(path,n,"%s:/apps/MaizoNintendont/profiles/%s.gvc",
                 GetRootDevice(),names[tv]);
    }else if(g && MZ_Id(g,id)){
        snprintf(path,n,"%s:/apps/MaizoNintendont/profiles/vid_%s.gvc",
                 GetRootDevice(),id);
    }else if(n)path[0]=0;
}
static int MZGC_Read(const gameinfo *g,int tv,MZGC_Video *v)
{
    char path[192];FIL f;UINT rd=0;
    MZGC_Default(v);
    MZGC_Path(g,tv,path,sizeof(path));
    if(!path[0]||f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return 0;
    if(f_size(&f)==sizeof(*v) &&
       f_read(&f,v,sizeof(*v),&rd)==FR_OK &&
       rd==sizeof(*v) && MZGC_Valid(v,tv!=0) &&
       v->checksum==MZGC_Sum(v)){
        f_close(&f);return 1;
    }
    f_close(&f);MZGC_Default(v);return 0;
}
static void MZGC_Write(const gameinfo *g,int tv,MZGC_Video *v)
{
    char path[192];FIL f;UINT wr=0;
    if(!MZGC_Valid(v,tv!=0))return;
    MZGC_Path(g,tv,path,sizeof(path));
    if(!path[0])return;
    v->checksum=MZGC_Sum(v);
    MZ5_Dir();
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        f_write(&f,v,sizeof(*v),&wr);f_close(&f);
    }
}
/* Valid legacy Nintendont config values are never discarded on inheritance.
 * The Nintendont kernel applies GameCube scaling while patching VI modes;
 * only these two native parameters are supported on this upstream snapshot. */
static void MZGC_ApplyGameVideo(const gameinfo *g)
{
    MZGC_Video local,apply;
    if(!MZGC_Read(g,0,&local) || local.mode==0)return;
    if(local.mode<=3){
        if(!MZGC_Read(NULL,local.mode,&apply))return;
    }else apply=local;
    if(apply.width==0 || (apply.width>=40 && apply.width<=120))
        ncfg->VideoScale=(s8)apply.width;
    if(apply.offset>=-20 && apply.offset<=20)
        ncfg->VideoOffset=apply.offset;
}
static void MZGC_Preview(const MZGC_Video *v)
{
    int width=v->width?600+v->width:680;
    int x=100+(440-(440*width/720))/2+v->offset;
    int w=440*width/720;
    int i;
    GRRLIB_Rectangle(98,286,444,100,0x394653FFu,true);
    GRRLIB_Rectangle(100,288,440,96,0x121D2AFFu,true);
    GRRLIB_Rectangle(x,293,w,86,0x207CAAAAu,true);
    GRRLIB_Rectangle(x,293,w,2,0xD0E8EFFFu,true);
    GRRLIB_Rectangle(x,377,w,2,0xD0E8EFFFu,true);
    for(i=1;i<6;i++)
        GRRLIB_Rectangle(x+i*w/6,295,1,82,0xA1CCD4AAu,true);
    GRRLIB_Rectangle(x+w/2,295,2,82,0xFFFFFFFFu,true);
    PrintFormat(11,MZ_MUTED,100,389,
                "Grade aproximada - nao e imagem do jogo");
}
static void MZGC_EditTV(int slot)
{
    static const char *const names[]={"","CRT 14","CRT 29","LED"};
    MZGC_Video v;int row=0,delta,old;
    MZGC_Read(NULL,slot,&v);
    for(;;){
        MZ5_Frame("PERFIL DE TELEVISOR");
        PrintFormat(16,MZ_TEXT,31,91,"%s",names[slot]);
        PrintFormat(12,MZ_MUTED,31,115,"Config. padrao para jogos que usam este perfil");
        PrintFormat(13,row==0?MZ_ACCENT:MZ_TEXT,36,163,
             "Largura: %s",v.width?"Personalizada":"Original");
        if(v.width)PrintFormat(12,MZ_TEXT,340,163,"%d px",600+v.width);
        PrintFormat(13,row==1?MZ_ACCENT:MZ_TEXT,36,202,
             "Posicao horizontal: %+d",v.offset);
        PrintFormat(11,MZ_MUTED,35,247,
             "ESQ/DIR ajustar  |  X restaurar  |  B salvar");
        MZGC_Preview(&v);
        MZ5_RenderFooter("Perfil TV - ajuste por jogo tem prioridade");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0)){MZGC_Write(NULL,slot,&v);break;}
        if(FPAD_Up(0)||FPAD_Down(0))row=1-row;
        if(FPAD_X(0)){v.width=0;v.offset=0;continue;}
        delta=FPAD_Right(0)?1:FPAD_Left(0)?-1:0;
        if(!delta && !FPAD_OK(0))continue;
        if(!delta)delta=1;
        if(row==0){
            old=v.width;
            if(delta>0)v.width=(old==0?40:(old>=120?0:old+2));
            else v.width=(old==0?120:(old<=40?0:old-2));
        }else{
            v.offset=(s8)(v.offset+delta);
            if(v.offset>20)v.offset=-20;
            if(v.offset< -20)v.offset=20;
        }
    }
}
static void MZGC_TVProfilesMenu(void)
{
    static const char *const names[]={"CRT 14","CRT 29","LED"};
    int focus=0,i;MZGC_Video v;
    for(;;){
        MZ5_Frame("PERFIS DE TELEVISAO");
        PrintFormat(12,MZ_MUTED,30,85,
             "Templates do GameCube; nao altera configuracao do console.");
        for(i=0;i<3;i++){
            MZGC_Read(NULL,i+1,&v);
            GRRLIB_Rectangle(29,142+i*72,582,61,
                focus==i?0x4A5264FFu:MZ_PANEL,true);
            PrintFormat(16,MZ_TEXT,42,148+i*72,"%s",names[i]);
            PrintFormat(12,MZ_ACCENT,43,175+i*72,
               "VI: %s  /  X: %+d",v.width?"Personalizado":"Original",
                v.offset);
        }
        MZ5_RenderFooter("A Editar  B Voltar  (Sem ajustes no jogo ativo)");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Up(0))focus=(focus+2)%3;
        if(FPAD_Down(0))focus=(focus+1)%3;
        if(FPAD_OK(0))MZGC_EditTV(focus+1);
    }
}
static void MZGC_GameVideoMenu(const gameinfo *g)
{
    static const char *const modes[]={
      "Global (Nintendont)","CRT 14","CRT 29","LED","Personalizado"};
    MZGC_Video v,shown;
    int row=0,delta,old;
    MZGC_Read(g,0,&v);
    for(;;){
        shown=v;
        if(v.mode>=1 && v.mode<=3)MZGC_Read(NULL,v.mode,&shown);
        MZ5_Frame("VIDEO POR JOGO - GAMECUBE");
        PrintFormat(11,MZ_MUTED,30,76,"%.32s",g->Name);
        PrintFormat(13,row==0?MZ_ACCENT:MZ_TEXT,34,109,
                    "Perfil: %s",modes[v.mode]);
        PrintFormat(13,row==1?MZ_ACCENT:MZ_TEXT,34,146,
                    "Largura: %s",shown.width?"Personalizada":"Original");
        if(shown.width)PrintFormat(12,MZ_TEXT,390,146,
                                   "%d pixels",600+shown.width);
        PrintFormat(13,row==2?MZ_ACCENT:MZ_TEXT,34,183,
                    "Posicao X: %+d",shown.offset);
        PrintFormat(13,row==3?MZ_ACCENT:MZ_TEXT,34,221,
                    "Editar perfis de TV...");
        PrintFormat(11,MZ_MUTED,31,263,
           "Video Nintendont: nao muda altura, Y, filtros ou proporcao.");
        MZGC_Preview(&shown);
        MZ5_RenderFooter("A/ESQ/DIR Ajustar  X Padrao  B Salvar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0)){
            MZGC_Write(g,0,&v);break;
        }
        if(FPAD_Down(0))row=(row+1)%4;
        if(FPAD_Up(0))row=(row+3)%4;
        if(FPAD_X(0)){MZGC_Default(&v);continue;}
        delta=FPAD_Right(0)?1:FPAD_Left(0)?-1:0;
        if(!delta && !FPAD_OK(0))continue;
        if(!delta)delta=1;
        if(row==3){MZGC_TVProfilesMenu();continue;}
        if(row==0){v.mode=(u8)((v.mode+5+delta)%5);continue;}
        if(v.mode!=4){v.mode=4;v.width=shown.width;v.offset=shown.offset;}
        if(row==1){
            old=v.width;
            if(delta>0)v.width=(old==0?40:(old>=120?0:old+2));
            else v.width=(old==0?120:(old<=40?0:old-2));
        }else if(row==2){
            v.offset=(s8)(v.offset+delta);
            if(v.offset>20)v.offset=-20;
            if(v.offset< -20)v.offset=20;
        }
    }
}
