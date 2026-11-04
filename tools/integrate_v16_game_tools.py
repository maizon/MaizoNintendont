#!/usr/bin/env python3
"""MAIZO v16: per-game launch count and verified profile backup/restore."""
from pathlib import Path
import sys
sfile=Path(sys.argv[1])/"loader/include/maizo_v05_impl.h"
s=sfile.read_text()
anchor="static void MZ5_GamePrefsMenu(const gameinfo *g)\n{"
assert s.count(anchor)==1
assert "MZ16_BackupRestore" not in s
s=s.replace(anchor,Path("src/maizo_game_tools_v16.inc").read_text()+"\n"+anchor,1)
a=s.index(anchor)
b=s.index("static void MZ5_ApplyTriState(",a)
section=s[a:b]
old='PrintFormat(14,MZ_MUTED,30,78,"%.35s [%.6s]",g->Name,id);'
assert section.count(old)==1
section=section.replace(old,old+
    '\n        PrintFormat(11,MZ_MUTED,30,97,"Inicializacoes: %lu",'
    '(unsigned long)MZ16_Launches(g));')
old='MZ5_RenderFooter("Y VIDEO DO JOGO   B Salvar   X Restaurar");'
assert section.count(old)==1
section=section.replace(old,'MZ5_RenderFooter("Y Video  L Backup  R Restaurar  B Voltar");')
old='if(FPAD_Y(0)){MZGC_GameVideoMenu(g);continue;}'
assert section.count(old)==1
section=section.replace(old,old+r'''
        if(FPAD_MaizoL()){
            int n;
            if(!MZ5_Confirm("BACKUP","Salvar perfil deste jogo?"))continue;
            n=MZ16_BackupRestore(g,0);
            MZ5_Confirm("BACKUP",n?
               "Copia das configuracoes salva.":
               "Nenhum perfil valido para copiar.");
            continue;
        }
        if(FPAD_MaizoR()){
            int n;
            if(!MZ5_Confirm("RESTAURAR","Sobrescrever perfis deste jogo?"))continue;
            n=MZ16_BackupRestore(g,1);
            if(n)MZ5_ReadProfile(g,&cfg);
            MZ5_Confirm("RESTAURAR",n?
               "Backup restaurado; ajuste antes de sair.":
               "Backup ausente ou invalido.");
            continue;
        }
''')
s=s[:a]+section+s[b:]
a=s.index("void MZ5_ApplyGamePreferences(void)")
b=s.index("static void MZ5_OnSelectedGame(",a)
section=s[a:b]
old='MZGC_ApplyGameVideo(&g);'
assert section.count(old)==1
section=section.replace(old,old+"\n    MZ16_RecordLaunch(&g);")
s=s[:a]+section+s[b:]
sfile.write_text(s)
print("MAIZO v16: launch counts and safe per-game profile backups enabled")
