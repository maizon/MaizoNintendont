#!/usr/bin/env python3
"""Maizo v0.7 Ocarina/Gecko TXT individual-cheat browser and GCT builder.

Apply AFTER integrate_v07.py. Conservative limits guard FAT and Wii RAM.
Format compatible with classic geckocodes.org TXT/GCT. Does not modify kernel.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=p.read_text()
a=s.index("static void MZ7_CheatsMenu(const gameinfo *g)\n{")
b=s.index("static void MZ7_ProfileMenu(void)",a)
replacement=r'''
/* Gecko/Ocarina format: 8-byte 00D0C0DE header, hex-word pairs, 8-byte
 * F0000000/00000000 footer. No dynamic code execution is used by the menu.
 * Sources are untrusted: validate ID, hex grammar and bounds. */
#define MZ7_MAX_CHEATS 96
#define MZ7_MAX_CHEAT_WORDS 3072
#define MZ7_MAX_TXT (192u*1024u)
typedef struct {
    char name[52];
    unsigned short first;
    unsigned short words;
    bool selected;
} MZ7_Cheat;
static MZ7_Cheat mz7_cheats[MZ7_MAX_CHEATS];
static u32 mz7_words[MZ7_MAX_CHEAT_WORDS];
static int mz7_num_cheats,mz7_num_words;
static bool MZ7_IsHex8(const char *p)
{
    int k;
    for(k=0;k<8;k++)
        if(!isxdigit((unsigned char)p[k]))return false;
    return true;
}
static bool MZ7_CheatCodeLine(const char *p)
{
    size_t n=strlen(p);
    if(n!=17)return false;
    return p[8]==' '&&MZ7_IsHex8(p)&&MZ7_IsHex8(p+9);
}
static void MZ7_Trim(char *p)
{
    int n=(int)strlen(p);
    while(n>0&&(p[n-1]=='\r'||p[n-1]=='\n'||p[n-1]==' '||
                p[n-1]=='\t'))p[--n]=0;
}
static bool MZ7_LoadCheatTXT(const char *id)
{
    FIL f;
    char path[180];
    UINT size,read=0;
    char *data,*cursor,*line;
    int line_count=0,current=-1;
    MZ7_Cheat *entry;
    bool good=false;
    mz7_num_cheats=mz7_num_words=0;
    snprintf(path,sizeof(path),"%s:/txtcodes/%.6s.txt",GetRootDevice(),id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return false;
    size=(UINT)f_size(&f);
    if(size<16||size>MZ7_MAX_TXT){f_close(&f);return false;}
    data=(char*)malloc(size+1);
    if(!data){f_close(&f);return false;}
    if(f_read(&f,data,size,&read)!=FR_OK||read!=size){
        f_close(&f);free(data);return false;
    }
    f_close(&f);data[size]=0;
    cursor=data;
    while(*cursor){
        char *end=strchr(cursor,'\n');
        if(end)*end=0;
        line=cursor;
        MZ7_Trim(line);
        if(line_count==0){
            if(!strncmp(line,"\xef\xbb\xbf",3))line+=3;
            if(strncmp(line,id,6)!=0){free(data);return false;}
            good=true;
        }else if(line_count>=2){
            if(!line[0])current=-1;
            else if(MZ7_CheatCodeLine(line) && current>=0){
                char left[9],right[9];
                if(mz7_num_words+2>MZ7_MAX_CHEAT_WORDS)break;
                memcpy(left,line,8);left[8]=0;
                memcpy(right,line+9,8);right[8]=0;
                mz7_words[mz7_num_words++]=(u32)strtoul(left,NULL,16);
                mz7_words[mz7_num_words++]=(u32)strtoul(right,NULL,16);
                mz7_cheats[current].words+=2;
            }else if(current<0){
                if(mz7_num_cheats>=MZ7_MAX_CHEATS)break;
                current=mz7_num_cheats++;
                entry=&mz7_cheats[current];
                memset(entry,0,sizeof(*entry));
                snprintf(entry->name,sizeof(entry->name),"%.50s",line);
                entry->first=(unsigned short)mz7_num_words;
            }
        }
        line_count++;
        if(!end)break;
        cursor=end+1;
    }
    /* Compact invalid cheats out of the list without rewriting word offsets. */
    {
        int i,keep=0;
        for(i=0;i<mz7_num_cheats;i++)
            if(mz7_cheats[i].words){
                if(i!=keep)mz7_cheats[keep]=mz7_cheats[i];
                keep++;
            }
        mz7_num_cheats=keep;
    }
    free(data);
    return good&&mz7_num_cheats>0;
}
static void MZ7_LoadSelectedCheats(const char *id)
{
    char path[180];FIL f;UINT sz,rd=0;u8 *buf;int i,j;
    snprintf(path,sizeof(path),"%s:/codes/%.6s.gct",GetRootDevice(),id);
    if(f_open_char(&f,path,FA_READ|FA_OPEN_EXISTING)!=FR_OK)return;
    sz=(UINT)f_size(&f);
    if(sz>128u*1024u || sz<16){f_close(&f);return;}
    buf=(u8*)malloc(sz);
    if(!buf){f_close(&f);return;}
    if(f_read(&f,buf,sz,&rd)!=FR_OK||rd!=sz){
        f_close(&f);free(buf);return;
    }
    f_close(&f);
    {
        static const u8 header[8]={0,0xD0,0xC0,0xDE,0,0xD0,0xC0,0xDE};
        static const u8 footer[8]={0xF0,0,0,0,0,0,0,0};
        if((sz&7)!=0||memcmp(buf,header,8)||memcmp(buf+sz-8,footer,8)){
            free(buf);
            return;
        }
    }
    for(i=0;i<mz7_num_cheats;i++){
        MZ7_Cheat *c=&mz7_cheats[i];
        unsigned int bytes=c->words*4u;
        if(!bytes || bytes+16>sz)continue;
        for(j=8;j+bytes<=sz-8;j+=4){
            if(!memcmp(buf+j,&mz7_words[c->first],bytes)){
                c->selected=true;break;
            }
        }
    }
    free(buf);
}
static bool MZ7_WriteCheats(const char *id)
{
    char path[180],dir[40];
    FIL f;UINT wr=0;int i,n=0;
    static const u8 header[8]={0,0xD0,0xC0,0xDE,0,0xD0,0xC0,0xDE};
    static const u8 footer[8]={0xF0,0,0,0,0,0,0,0};
    snprintf(dir,sizeof(dir),"%s:/codes",GetRootDevice());
    f_mkdir_char(dir);
    snprintf(path,sizeof(path),"%s/%.6s.gct",dir,id);
    if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK)return false;
    if(f_write(&f,header,8,&wr)!=FR_OK||wr!=8)goto failed;
    for(i=0;i<mz7_num_cheats;i++){
        MZ7_Cheat *c=&mz7_cheats[i];
        if(c->selected){
            UINT size=c->words*4u;
            if(!size)continue;
            if(f_write(&f,&mz7_words[c->first],size,&wr)!=FR_OK||
               wr!=size)goto failed;
            n++;
        }
    }
    if(f_write(&f,footer,8,&wr)!=FR_OK||wr!=8)goto failed;
    f_close(&f);
    return true;
failed:
    f_close(&f);
    return false;
}
/* Download diagnostics are displayed in the UI, not hidden behind
 * the generic "unavailable" message. Never trust HTML or truncated TXT.
 * This downloader uses the existing Wii TLS/HTTP client and can fail when
 * today's servers require TLS/HTTP features unsupported by IOS58. */
static char mz7_download_status[112]="";
static bool MZ7_ValidRemoteTXT(const u8 *data,unsigned int len,const char *id)
{
    unsigned int start=0,i,j;
    bool found=false;
    if(!data||!id||len<20||len>=MZ7_MAX_TXT)return false;
    /* An embedded NUL would hide an unvalidated suffix from the TXT parser. */
    if(memchr(data,0,len)!=NULL)return false;
    if(len>=3&&!memcmp(data,"\xef\xbb\xbf",3))start=3;
    if(start+7>=len||memcmp(data+start,id,6)!=0||
       (data[start+6]!='\n'&&data[start+6]!='\r'))return false;
    /* At least one full 'XXXXXXXX XXXXXXXX' line must exist. Reject
     * HTTP error pages, truncated transfers and empty code lists. */
    for(i=start+7;i+17<=len;i++){
        if(data[i-1]!='\n')continue;
        for(j=0;j<8;j++)if(!isxdigit((unsigned char)data[i+j]))break;
        if(j!=8||data[i+8]!=' ')continue;
        for(j=0;j<8;j++)
            if(!isxdigit((unsigned char)data[i+9+j]))break;
        if(j!=8)continue;
        if(i+17<len&&data[i+17]!='\n'&&data[i+17]!='\r')continue;
        found=true;
        break;
    }
    return found;
}
static bool MZ7_DownloadCheatTXT(const char *id)
{
    /* Current GeckoCodes mirror and the static GeckoArchive project.
     * HTTPS first. The optional HTTP mirror is last resort on old IOS.
     * A matching Game ID is required even on the unencrypted fallback. */
    static const char *const formats[]={
        "https://codes.rc24.xyz/txt.php?txt=%s",
        "https://raw.githubusercontent.com/SpaceXCheeseWheel/GeckoArchive/main/codes/%s.txt",
        "http://codes.rc24.xyz/txt.php?txt=%s"
    };
    char url[260],path[188],folder[42];
    int n,failed=0,invalid=0;
    unsigned int status=0,len=0,server_status=0;
    u8 *bytes=NULL;
    FIL f;UINT wr=0;
    FRESULT fs;
    snprintf(mz7_download_status,sizeof(mz7_download_status),
        "Consultando fontes Gecko...");
    if(!id||strlen(id)!=6)return false;
    for(n=0;n<6;n++)
        if(!isalnum((unsigned char)id[n])){
            snprintf(mz7_download_status,sizeof(mz7_download_status),
                "Game ID invalido.");
            return false;
        }
    if(net_init()<0){
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Sem rede no Wii (net_init falhou).");
        return false;
    }
    ssl_init();
    snprintf(folder,sizeof(folder),"%s:/txtcodes",GetRootDevice());
    fs=f_mkdir_char(folder);
    if(fs!=FR_OK&&fs!=FR_EXIST){
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Falha ao criar /txtcodes (FAT %d).",(int)fs);
        net_deinit();
        return false;
    }
    snprintf(path,sizeof(path),"%s/%.6s.txt",folder,id);
    for(n=0;n<3;n++){
        status=len=0;bytes=NULL;
        snprintf(url,sizeof(url),formats[n],id);
        /* Always drain results: http_get_result frees the URL buffers
         * even when http_request itself returned false. */
        if(!http_request(url,MZ7_MAX_TXT)){
            http_get_result(&status,&bytes,&len);
            if(bytes){free(bytes);bytes=NULL;}
            if(status>=300)server_status=status;
            failed++;
            continue;
        }
        http_get_result(&status,&bytes,&len);
        if(status!=200||!bytes){
            if(status)server_status=status;
            if(bytes){free(bytes);bytes=NULL;}
            failed++;
            continue;
        }
        if(!MZ7_ValidRemoteTXT(bytes,len,id)){
            invalid++;
            free(bytes);bytes=NULL;
            continue;
        }
        /* Verify before writing, so network/HTML errors NEVER replace the
         * user's previously valid TXT. Only real Gecko TXT is accepted. */
        wr=0;
        if(f_open_char(&f,path,FA_WRITE|FA_CREATE_ALWAYS)!=FR_OK){
            snprintf(mz7_download_status,sizeof(mz7_download_status),
                "TXT valido, mas /txtcodes nao permite escrita.");
            free(bytes);
            net_deinit();
            return false;
        }
        fs=f_write(&f,bytes,len,&wr);
        f_close(&f);
        free(bytes);bytes=NULL;
        if(fs==FR_OK&&wr==len){
            snprintf(mz7_download_status,sizeof(mz7_download_status),
                "TXT %.6s salvo (%u bytes, fonte %d/3).",id,len,n+1);
            net_deinit();
            return true;
        }
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Falha ao gravar TXT (FAT %d, %u/%u).",
            (int)fs,(unsigned int)wr,len);
        net_deinit();
        return false;
    }
    net_deinit();
    if(invalid>0)
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Servidor devolveu TXT invalido/sem codigos para %.6s.",id);
    else if(server_status>=300)
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Servidor HTTP %u; fontes alternativas indisponiveis.",server_status);
    else
        snprintf(mz7_download_status,sizeof(mz7_download_status),
            "Falha rede/TLS/HTTP (%d fontes). Importe /txtcodes/%.6s.txt.",
            failed,id);
    return false;
}
static void MZ7_CheatsMenu(const gameinfo *g)
{
    char id[7]={0},status[105]="";
    MZ5_Profile cfg;int focus=0;
    bool have;
    if(!MZ_Id(g,id))return;
    MZ5_ReadProfile(g,&cfg);
    have=MZ7_LoadCheatTXT(id);
    if(have)MZ7_LoadSelectedCheats(id);
    for(;;){
        int i,start=(focus/6)*6;
        MZ5_Frame("TRAPACAS");
        PrintFormat(16,0xFFFFFFFF,31,80,"%.35s",g->Name);
        PrintFormat(12,0xB3BAC7FF,31,109,
            "ID %.6s  |  %d codigos  |  %.15s",
            id,mz7_num_cheats,have?"LISTA LOCAL":"SEM LISTA");
        if(have){
            for(i=start;i<start+6&&i<mz7_num_cheats;i++){
                MZ7_Cheat *c=&mz7_cheats[i];
                int y=142+(i-start)*43;
                GRRLIB_Rectangle(28,y,584,39,
                    i==focus?0x666B78FF:0x32363DFF,true);
                PrintFormat(12,c->selected?0xDAD0FFFF:0xE6E8ECFF,
                    39,y+12,"[%c] %.51s",c->selected?'X':' ',c->name);
            }
            PrintFormat(12,0xBCC2CEFF,30,409,
                "A Marcar  Y Todas/nenhuma  X Atualizar  B Sair");
        }else{
            MZ6_Panel(30,172,576,150,false);
            PrintFormat(14,0xE6E8EEFF,46,213,
                "Nenhum TXT encontrado em /txtcodes/");
            PrintFormat(13,0xC2C8D3FF,46,254,
                "Pressione X para baixar codigos online.");
        }
        PrintFormat(12,0xD0C9E4FF,34,426,"%.75s",status);
        MZ5_RenderFooter("A Marcar  Y Todas/nenhuma  X Baixar TXT  B Voltar");
        GRRLIB_Render();ClearScreen();VIDEO_WaitVSync();FPAD_Update();
        if(Shutdown)LoaderShutdown();
        if(FPAD_Cancel(0)||FPAD_Start(0))break;
        if(FPAD_X(0)){
            snprintf(status,sizeof(status),"Buscando codigos online...");
            MZ5_Frame("BAIXANDO TRAPACAS");
            PrintFormat(14,0xFFFFFFFF,43,210,"%s",status);
            GRRLIB_Render();ClearScreen();
            if(MZ7_DownloadCheatTXT(id)){
                have=MZ7_LoadCheatTXT(id);
                if(have)MZ7_LoadSelectedCheats(id);
                focus=0;
                snprintf(status,sizeof(status),
                    "%d codigos encontrados (%.65s)",mz7_num_cheats,
                    mz7_download_status);
            }else snprintf(status,sizeof(status),
                "%.104s",mz7_download_status);
            continue;
        }
        if(!have)continue;
        if(FPAD_Y(0)){
            int k,all=1,number=0;
            for(k=0;k<mz7_num_cheats;k++)
                if(!mz7_cheats[k].selected)all=0;
            for(k=0;k<mz7_num_cheats;k++){
                mz7_cheats[k].selected=!all;
                if(!all)number++;
            }
            if(MZ7_WriteCheats(id)){
                cfg.values[3]=number?1:2;
                MZ5_WriteProfile(g,&cfg);
                snprintf(status,sizeof(status),
                    "%d codigos selecionados.",number);
            }else{
                for(k=0;k<mz7_num_cheats;k++)
                    mz7_cheats[k].selected=all;
                snprintf(status,sizeof(status),
                    "Falha de escrita, selecao mantida.");
            }
            continue;
        }
        if(FPAD_Up(0))focus=(focus+mz7_num_cheats-1)%mz7_num_cheats;
        if(FPAD_Down(0))focus=(focus+1)%mz7_num_cheats;
        if(FPAD_OK(0)){
            MZ7_Cheat *c=&mz7_cheats[focus];
            int selected=0,k;
            c->selected=!c->selected;
            for(k=0;k<mz7_num_cheats;k++)if(mz7_cheats[k].selected)selected++;
            if(MZ7_WriteCheats(id)){
                cfg.values[3]=selected?1:2;
                MZ5_WriteProfile(g,&cfg);
                snprintf(status,sizeof(status),
                    "Salvo: %d codigos ativados para %.6s.",selected,id);
            }else{
                c->selected=!c->selected;
                snprintf(status,sizeof(status),
                    "Falha no armazenamento, selecao revertida.");
            }
        }
    }
}
'''
s=s[:a]+replacement+"\n"+s[b:]
p.write_text(s)
print("Gecko cheat browser, download, toggles, GCT generator integrated")
