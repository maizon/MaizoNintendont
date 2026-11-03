/* Per-controller visual prompts, distinct from physical HID mappings.
 * Small validated files on the active SD/USB, no IOS kernel changes.
 */
#ifndef MAIZO_PAD_PROFILE_V08
#define MAIZO_PAD_PROFILE_V08
static u32 mz8_pad_last_vid=0xFFFFFFFFu,mz8_pad_last_pid=0xFFFFFFFFu;
static char mz8_pad_root[4]={0};
static void MZ8_PadProfilePath(char *path,size_t n)
{
    snprintf(path,n,"%s:/apps/MaizoNintendont/pad_%04lX_%04lX.bin",
       GetRootDevice(),(unsigned long)MaizoHID_VID,
       (unsigned long)MaizoHID_PID);
}
static void MZ8_ChoosePadDefault(void)
{
    u32 vid=MaizoHID_VID,pid=MaizoHID_PID;
    /* Only known manufacturer IDs select a visual icon family. Unknown
     * devices retain the user's global choice. 0079/0810 are generic. */
    if(vid==0x054C) mz7_pad=1; /* Sony */
    else if(vid==0x045E) mz7_pad=2; /* Microsoft */
    else if(vid==0x057E&&pid==0x0337) mz7_pad=0; /* GameCube adapter */
    else if(vid==0x0079||vid==0x0810) mz7_pad=4;
}
static void MZ8_LoadPadProfile(void)
{
    const char *root=GetRootDevice();FIL f;UINT rd=0;
    u8 b[8]={0};char path[164];
    if(!mz7_loaded)return;
    if(mz8_pad_last_vid==MaizoHID_VID &&
       mz8_pad_last_pid==MaizoHID_PID &&
       !strcmp(mz8_pad_root,root))return;
    mz8_pad_last_vid=MaizoHID_VID;mz8_pad_last_pid=MaizoHID_PID;
    snprintf(mz8_pad_root,sizeof(mz8_pad_root),"%s",root);
    mz8_prompt_text_mode=0;
    MZ8_ChoosePadDefault();
    MZ8_PadProfilePath(path,sizeof(path));
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)==FR_OK){
        if(f_size(&f)==sizeof(b)&&
           f_read(&f,b,sizeof(b),&rd)==FR_OK&&rd==sizeof(b)&&
           b[0]=='P'&&b[1]=='8'&&b[2]==1&&b[3]<=4&&b[4]<=1&&
           b[5]==(u8)(b[0]^b[1]^b[2]^b[3]^b[4])){
            mz7_pad=b[3];
            mz8_prompt_text_mode=b[4];
        }
        f_close(&f);
    }
}
static void MZ8_SavePadProfile(void)
{
    char path[164];FIL f;UINT wr=0;
    u8 b[8]={'P','8',1,0,0,0,0,0};
    if(mz7_pad<0||mz7_pad>4)return;
    b[3]=(u8)mz7_pad;b[4]=(u8)(mz8_prompt_text_mode?1:0);
    b[5]=(u8)(b[0]^b[1]^b[2]^b[3]^b[4]);
    MZ5_Dir();MZ8_PadProfilePath(path,sizeof(path));
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)==FR_OK){
        if(f_write(&f,b,sizeof(b),&wr)!=FR_OK||wr!=sizeof(b))
            gprintf("Maizo: unable to save visual pad profile\n");
        f_close(&f);
    }
}
static void MZ8_ProfilePreview(int profile)
{
    int i,previous=mz7_pad,oldMode=mz8_prompt_text_mode;
    if(profile<0||profile>4)return;
    mz7_pad=profile;mz8_prompt_text_mode=0;
    for(i=0;i<4;i++)MZ8_PromptIcon(75+i*143,399,i);
    mz7_pad=previous;mz8_prompt_text_mode=oldMode;
}
#endif
