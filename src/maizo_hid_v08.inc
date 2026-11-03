/* Maizo v0.8 HID / controller improvements.
 * Loader-only, no changes to ARM IOS, game PADReadGC or USB enumeration.
 * GameCube buttons are post-mapping diagnostics, not raw USB reports.
 */
#ifndef MAIZO_HID_V08
#define MAIZO_HID_V08
extern volatile u32 MaizoHID_VID,MaizoHID_PID,MaizoHID_ConfigStatus;
extern volatile u32 MaizoHID_ConfigBytes;
extern char MaizoHID_ConfigPath[48];
extern void FPAD_MaizoSetAnalog(int,int);

static int mz8_deadzone=30,mz8_sensitivity=100;
static u32 mz8_input_vid=0xFFFFFFFFu,mz8_input_pid=0xFFFFFFFFu;
static void MZ8_InputFile(char *path,size_t n)
{
    snprintf(path,n,"%s:/apps/MaizoNintendont/input_%04lX_%04lX.bin",
        GetRootDevice(),(unsigned long)MaizoHID_VID,
        (unsigned long)MaizoHID_PID);
}
static void MZ8_LoadInput(void)
{
    char path[164];unsigned char cfg[8]={0};FIL f;UINT rd=0;
    if(mz8_input_vid==MaizoHID_VID && mz8_input_pid==MaizoHID_PID)return;
    mz8_input_vid=MaizoHID_VID;mz8_input_pid=MaizoHID_PID;
    mz8_deadzone=30;mz8_sensitivity=100;
    MZ8_InputFile(path,sizeof(path));
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        if(f_size(&f)==sizeof(cfg) &&
           f_read(&f,cfg,sizeof(cfg),&rd)==FR_OK && rd==sizeof(cfg) &&
           cfg[0]=='M' && cfg[1]=='8' && cfg[2]==1 &&
           cfg[3]>=10 && cfg[3]<=65 &&
           cfg[4]>=70 && cfg[4]<=150 &&
           cfg[5]==(u8)(cfg[0]^cfg[1]^cfg[2]^cfg[3]^cfg[4])){
            mz8_deadzone=cfg[3];
            mz8_sensitivity=cfg[4];
        }
        f_close(&f);
    }
    FPAD_MaizoSetAnalog(mz8_deadzone,mz8_sensitivity);
}
static void MZ8_SaveInput(void)
{
    char path[164];FIL f;UINT wr=0;
    u8 b[8]={'M','8',1,0,0,0,0,0};
    b[3]=(u8)mz8_deadzone;b[4]=(u8)mz8_sensitivity;
    b[5]=(u8)(b[0]^b[1]^b[2]^b[3]^b[4]);
    MZ5_Dir();MZ8_InputFile(path,sizeof(path));
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        if(f_write(&f,b,sizeof(b),&wr)!=FR_OK||wr!=sizeof(b))
            gprintf("Maizo HID: input settings write incomplete\n");
        f_close(&f);
    }
    FPAD_MaizoSetAnalog(mz8_deadzone,mz8_sensitivity);
}
static void MZ8_AnalogMenu(void)
{
    int focus=0;
    MZ8_LoadInput();
    for(;;){
        MZ5_Frame("ANALOGICO / SENSIBILIDADE");
        MZ6_Panel(26,111,588,252,false);
        PrintFormat(15,MZ_TEXT,46,133,"Ajustes de navegacao da Maizo Home");
        MZ6_Pill(43,201,553,54,"Zona morta / deadzone",focus==0);
        PrintFormat(14,MZ_ACCENT,487,216,"%d",mz8_deadzone);
        MZ6_Pill(43,272,553,54,"Sensibilidade",focus==1);
        PrintFormat(14,MZ_ACCENT,487,287,"%d%%",mz8_sensitivity);
        PrintFormat(11,MZ_MUTED,48,373,"Apenas navegacao no loader; nao altera jogos.");
        MZ5_RenderFooter("ESQ/DIR Ajustar   CIMA/BAIXO Opcao   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0)||FPAD_Up(0))focus^=1;
        if(FPAD_Left(0)){
            if(!focus){mz8_deadzone-=5;if(mz8_deadzone<10)mz8_deadzone=10;}
            else {mz8_sensitivity-=10;if(mz8_sensitivity<70)mz8_sensitivity=70;}
            MZ8_SaveInput();
        }
        if(FPAD_Right(0)){
            if(!focus){mz8_deadzone+=5;if(mz8_deadzone>65)mz8_deadzone=65;}
            else {mz8_sensitivity+=10;if(mz8_sensitivity>150)mz8_sensitivity=150;}
            MZ8_SaveInput();
        }
    }
}
static void MZ8_TestButtons(void)
{
    static const char *const names[]={
        "A","B","X","Y","START","UP","DOWN","LEFT","RIGHT","L","R","Z"};
    static const u16 bits[]={
        PAD_BUTTON_A,PAD_BUTTON_B,PAD_BUTTON_X,PAD_BUTTON_Y,
        PAD_BUTTON_START,PAD_BUTTON_UP,PAD_BUTTON_DOWN,
        PAD_BUTTON_LEFT,PAD_BUTTON_RIGHT,PAD_TRIGGER_L,PAD_TRIGGER_R,PAD_TRIGGER_Z};
    for(;;){
        int i;u32 raw;
        FPAD_Update();
        if(Shutdown)LoaderShutdown();
        raw=FPAD_MaizoRawButtons();
        MZ5_Frame("TESTE VISUAL DO CONTROLE");
        PrintFormat(13,MZ_TEXT,30,82,"VID %04lX  PID %04lX  GC: %04lX",
             (unsigned long)MaizoHID_VID,(unsigned long)MaizoHID_PID,(unsigned long)raw);
        for(i=0;i<12;i++){
            int x=42+(i%4)*148,y=135+(i/4)*80;
            u32 highlight=(raw & bits[i])?0x9C9ED2FF:0x40434CFF;
            GRRLIB_Rectangle(x,y,133,58,highlight,true);
            GRRLIB_Rectangle(x+2,y+2,129,54,0x272B33FF,true);
            PrintFormat(15,(raw&bits[i])?0xFFFFFFFF:0x8C92A0FF,
                 x+15,y+15,"%s %s",names[i],(raw&bits[i])?"ON":"--");
        }
        PrintFormat(11,MZ_MUTED,35,395,"Exibe botoes GC mapeados; nao e captura USB bruta.");
        MZ5_RenderFooter("B Voltar   START Sair");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
    }
}
/* Builtin reference layouts only; never invent a universal controller mapping.
 * The second layout is an EXPERIMENTAL known VID/PID from upstream Nintendont;
 * it cannot fix USB devices unenumerated by IOS.
 */
static const char *MZ8_KnownINI(unsigned long vid,unsigned long pid)
{
    if(vid==0x0079UL&&pid==0x0006UL)
        return "[Microntek USB Joystick]\n"
        "VID=0079\nPID=0006\nPolltype=1\nDPAD=1\nDigitalLR=1\n"
        "A=5,40\nB=5,80\nX=5,20\nY=5,10\n"
        "Z=6,08\nL=6,01\nR=6,02\nS=6,20\nPower=6,10\n"
        "Left=5,06\nDown=5,04\nRight=5,02\nUp=5,00\n"
        "RightUp=5,01\nDownRight=5,03\nDownLeft=5,05\nUpLeft=5,07\n"
        "StickX=0\nStickY=1\nCStickX=3\nCStickY=4\n"
        "RAnalog=0\nLAnalog=0\n";
    if(vid==0x0810UL&&pid==0x0001UL)
        return "[Twin USB Wireless Gamepad - experimental reference]\n"
        "VID=0810\nPID=0001\nPolltype=1\nDPAD=1\nDigitalLR=1\n"
        "MultiIn=1\nMultiInValue=01\n"
        "A=5,20\nB=5,40\nX=5,10\nY=5,80\n"
        "Z=6,08\nL=6,01\nR=6,02\nS=6,20\nPower=6,10\n"
        "Left=5,06\nDown=5,04\nRight=5,02\nUp=5,00\n"
        "RightUp=5,01\nDownRight=5,03\nDownLeft=5,05\nUpLeft=5,07\n"
        "StickX=3,1A,4E6\nStickY=4,1A,4E6\n"
        "CStickX=2,1A,4E6\nCStickY=1,1A,4E6\n"
        "RAnalog=0\nLAnalog=0\n";
    return NULL;
}
static void MZ8_UnlinkASCII(const char *path)
{
    WCHAR name[128];int i;
    for(i=0;i<127&&path[i];i++)name[i]=(WCHAR)(unsigned char)path[i];
    name[i]=0;
    f_unlink(name);
}
static int MZ8_ExportINI(char *status,size_t status_size)
{
    const char *cfg=MZ8_KnownINI(MaizoHID_VID,MaizoHID_PID);
    char dir[92],path[128];FIL f;UINT wr=0;FRESULT ret;
    size_t n;
    if(!MaizoHID_VID||!MaizoHID_PID||!cfg){
        snprintf(status,status_size,"Sem template validado para este VID/PID.");
        return 0;
    }
    n=strlen(cfg);
    if(n<16||n>0x900)return 0;
    MZ5_Dir();
    snprintf(dir,sizeof(dir),"%s:/controllers",GetRootDevice());
    f_mkdir_char(dir);
    snprintf(path,sizeof(path),"%s/%04lX_%04lX.ini",dir,
         (unsigned long)MaizoHID_VID,(unsigned long)MaizoHID_PID);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        f_close(&f);
        snprintf(status,status_size,"INI existente preservado.");
        return 0;
    }
    ret=f_open_char(&f,path,FA_WRITE|FA_CREATE_NEW);
    if(ret!=FR_OK){
        snprintf(status,status_size,"Falha ao criar INI. Verifique armazenamento.");
        return 0;
    }
    ret=f_write(&f,cfg,(UINT)n,&wr);
    f_close(&f);
    if(ret!=FR_OK||wr!=n){
        MZ8_UnlinkASCII(path);
        snprintf(status,status_size,"Erro de escrita: arquivo descartado.");
        return 0;
    }
    snprintf(status,status_size,"INI salvo em /controllers; reinicie loader.");
    return 1;
}
static void MZ8_Controllers(void)
{
    char status[96]="";
    int focus=0,i;
    static const char *const actions[]={
        "Remapear botoes da interface",
        "Testar botoes reconhecidos",
        "Deadzone e sensibilidade",
        "Exportar INI de referencia",
        "Diagnostico HID existente",
        "Voltar"
    };
    for(;;){
        MZ8_LoadInput();
        MZ5_Frame("CENTRAL DE CONTROLES USB");
        PrintFormat(12,MZ_MUTED,28,84,"VID %04lX / PID %04lX  |  %s",
            (unsigned long)MaizoHID_VID,(unsigned long)MaizoHID_PID,
            MaizoHID_ConfigStatus==1?"INI encontrado":"Padrao Nintendont / nao detectado");
        for(i=0;i<6;i++)
            MZ6_Pill(36,112+i*47,569,39,actions[i],focus==i);
        PrintFormat(11,MZ_ACCENT,29,409,"%.78s",status);
        MZ5_RenderFooter("A Abrir   CIMA/BAIXO Navegar   B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_Down(0))focus=(focus+1)%6;
        if(FPAD_Up(0))focus=(focus+5)%6;
        if(!FPAD_OK(0))continue;
        if(focus==0)MZ5_Keymapper();
        if(focus==1)MZ8_TestButtons();
        if(focus==2)MZ8_AnalogMenu();
        if(focus==3){
            if(MZ5_Confirm("Criar INI de referencia?",
                "Nao substitui INI existente; nao corrige USB invisivel."))
                MZ8_ExportINI(status,sizeof(status));
        }
        if(focus==4)MZ5_Diagnostics();
        if(focus==5)break;
    }
}
#endif /* MAIZO_HID_V08 */
