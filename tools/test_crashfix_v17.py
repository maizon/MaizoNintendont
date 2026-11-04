#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1])
cache=(root/"wiimc3/source/mplayer/stream/cache2.c").read_text()
mp=(root/"wiimc3/source/mplayer/mplayer.c").read_text()
ps=(root/"loader/include/maizo_v05_impl.h").read_text()
assert "global_buffer=0x90002000" not in cache
assert "mem2_malloc(s->buffer_size,MEM2_OTHER)" in cache
assert "mem2_free(global_buffer,MEM2_OTHER)" in cache
assert "if(getWeird > 80)" not in cache
assert "if(mzmc_exit_requested) return 0;" in cache
assert "stream_cache_size=1024;" in mp
assert "MZPS1_NativeBootOnWorker" in ps
assert "MZPS1_STACK_SIZE=512*1024" in ps
assert "LWP_JoinThread(thread,&thread_result)" in ps
assert "MZPS1_TraceStage" in ps
print("PASS v17: WiiMC cache ownership and PS1 isolated stack+trace")
