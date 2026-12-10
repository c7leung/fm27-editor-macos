/*
 * FM27 Editor core v2 —— 最小稳定接口
 * 偏移/RVA 来自 FMLibreEditor (GPL-3.0) profiles/fm27/
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <stdint.h>
#include <stddef.h>

static FILE *g_log;
#define LOG(...) do{ if(g_log){fprintf(g_log,__VA_ARGS__);fflush(g_log);} }while(0)

static int rd(uint64_t a,void*b,size_t l){vm_size_t g=0;return vm_read_overwrite(mach_task_self(),a,l,(vm_address_t)b,&g)==KERN_SUCCESS&&g==l;}
static int wr(uint64_t a,const void*b,size_t l){return vm_write(mach_task_self(),a,(vm_address_t)b,(mach_msg_type_number_t)l)==KERN_SUCCESS;}

#include "team_transfer.h"
#include "player_signing.h"

static int signing_allocate(size_t size, uint64_t *address) {
    mach_vm_address_t memory = 0;
    if (mach_vm_allocate(mach_task_self(), &memory, size, VM_FLAGS_ANYWHERE) != KERN_SUCCESS) return 0;
    if (!transfer_pointer(memory)) {
        mach_vm_deallocate(mach_task_self(), memory, size);
        return 0;
    }
    *address = memory;
    return 1;
}

static void signing_deallocate(uint64_t address, size_t size) {
    mach_vm_deallocate(mach_task_self(), address, size);
}

struct game_profile {
    uint8_t uuid[16];
    uint64_t players;
    uint64_t staff;
    uint64_t clubs;
    uint64_t corporate;
    uint64_t signing_date;
};

#include "core_profiles.h"

#define P_UID 0x394
#define P_CA  0x25C
#define P_PA  0x25E
#define P_TEAM 0x128
#define P_NAME 0x288
#define P_FIRST 0x298
#define P_LAST  0x2A0
#define P_COND 0x254
#define P_JADED 0x252
#define P_MORALE 0x264
#define P_SHARP 0x250

static const struct game_profile *game_profile(uintptr_t *base){
    static uintptr_t loaded_base;
    static const struct game_profile *loaded_profile;
    if(loaded_profile){
        *base = loaded_base;
        return loaded_profile;
    }
    *base = 0;
    uint32_t n=_dyld_image_count();
    for(uint32_t i=0;i<n;i++){
        const char *name = _dyld_get_image_name(i);
        const char *file = name ? strrchr(name, '/') : NULL;
        if(!file || strcmp(file + 1, "game_plugin") != 0) continue;
        const struct mach_header_64 *header =
            (const struct mach_header_64 *)_dyld_get_image_header(i);
        if(!header || header->magic != MH_MAGIC_64) return NULL;
        *base = (uintptr_t)header;
        const struct load_command *command = (const struct load_command *)(header + 1);
        const uint8_t *end = (const uint8_t *)command + header->sizeofcmds;
        for(uint32_t j = 0; j < header->ncmds; j++){
            const uint8_t *start = (const uint8_t *)command;
            if(end - start < (ptrdiff_t)sizeof(*command) ||
               command->cmdsize < sizeof(*command) || command->cmdsize > end - start) break;
            if(command->cmd == LC_UUID && command->cmdsize >= sizeof(struct uuid_command)){
                const struct uuid_command *uuid = (const struct uuid_command *)command;
                for(size_t k = 0; k < sizeof(profiles) / sizeof(profiles[0]); k++){
                    if(memcmp(uuid->uuid, profiles[k].uuid, sizeof(uuid->uuid)) == 0){
                        loaded_base = *base;
                        loaded_profile = &profiles[k];
                        return loaded_profile;
                    }
                }
                break;
            }
            command = (const struct load_command *)(start + command->cmdsize);
        }
        return NULL;
    }
    return NULL;
}

static int arr(uintptr_t base,uint64_t rva,uint64_t*b,uint64_t*e){
    uint64_t pair[2];
    *b = *e = 0;
    if(!rd(base + rva, pair, sizeof(pair))) return 0;
    if(pair[0] < 0x10000000 || pair[1] <= pair[0]) return 0;
    uint64_t bytes = pair[1] - pair[0];
    if(bytes % sizeof(uint64_t) || bytes / sizeof(uint64_t) >= 1000000) return 0;
    *b = pair[0];
    *e = pair[1];
    return 1;
}

static int game_writable_data(uintptr_t base, uint64_t *start, size_t *size) {
    const struct mach_header_64 *header = (const struct mach_header_64 *)base;
    const unsigned char *cursor = (const unsigned char *)(header + 1);
    const unsigned char *limit = cursor + header->sizeofcmds;
    const struct segment_command_64 *data = NULL;
    uint64_t text = 0;
    int text_found = 0;
    for (uint32_t i = 0; i < header->ncmds; ++i) {
        if (limit - cursor < (ptrdiff_t)sizeof(struct load_command)) return 0;
        const struct load_command *cmd = (const struct load_command *)cursor;
        if (cmd->cmdsize < sizeof(*cmd) || cmd->cmdsize > limit - cursor) return 0;
        if (cmd->cmd == LC_SEGMENT_64 && cmd->cmdsize >= sizeof(struct segment_command_64)) {
            const struct segment_command_64 *segment = (const struct segment_command_64 *)cursor;
            if (strncmp(segment->segname, "__TEXT", sizeof(segment->segname)) == 0) {
                text = segment->vmaddr;
                text_found = 1;
            }
            if (strncmp(segment->segname, "__DATA", sizeof(segment->segname)) == 0 &&
                (segment->initprot & VM_PROT_WRITE)) data = segment;
        }
        cursor += cmd->cmdsize;
    }
    if (!text_found || !data || data->vmaddr < text || data->vmsize > 16 * 1024 * 1024) return 0;
    *start = base + (data->vmaddr - text);
    *size = (size_t)data->vmsize;
    return *size > 0;
}

/* FM string = [u32 len][bytes] */
static void fmstr(uint64_t p,char*o,size_t os){
    o[0]=0; if(p<0x10000000) return;
    uint32_t len=0; if(!rd(p,&len,4)) return;
    if(len==0||len>200) return;
    if(len>=os) len=os-1;
    if(!rd(p+4,o,len)){o[0]=0;return;}
    o[len]=0;
}

static int sendall(int fd,const char*b,size_t l){
    size_t o=0; while(o<l){ssize_t k=send(fd,b+o,l-o,0); if(k<=0)return -1; o+=k;} return 0;
}

static void cmd_arrays(int fd,uintptr_t base,const struct game_profile *profile){
    uint64_t pb,pe,sb,se,cb,ce; char b[256];
    arr(base,profile->players,&pb,&pe); arr(base,profile->staff,&sb,&se); arr(base,profile->clubs,&cb,&ce);
    int n=snprintf(b,sizeof(b),"OK players %llx %llx %lld staff %llx %llx %lld clubs %llx %llx %lld base %lx corporate %llx\n",
        (unsigned long long)pb,(unsigned long long)pe,(long long)(pe-pb)/8,
        (unsigned long long)sb,(unsigned long long)se,(long long)(se-sb)/8,
        (unsigned long long)cb,(unsigned long long)ce,(long long)(ce-cb)/8,
        (unsigned long)base,(unsigned long long)profile->corporate);
    sendall(fd,b,n);
}

static void cmd_list(int fd,const char*arg,uintptr_t base,uint64_t players){
    uint64_t pb,pe; if(!arr(base,players,&pb,&pe)){sendall(fd,"ERR no_save\n",12);return;}
    uint64_t tp=0; if(arg&&*arg) tp=strtoull(arg,NULL,16);
    long n=(pe-pb)/8; char b[640]; int cnt=0;
    int m=snprintf(b,sizeof(b),"OK %ld\n",n); sendall(fd,b,m);
    for(long i=0;i<n&&cnt<70000;i++){
        uint64_t pp=0; if(!rd(pb+i*8,&pp,8)) continue;
        if(pp<0x10000000) continue;
        int16_t ca=0,pa=0,jad=0; uint16_t cond=0,sharp=0; uint8_t mor=0; uint32_t uid=0; uint64_t team=0;
        if(!rd(pp+P_CA,&ca,2)) continue;
        rd(pp+P_PA,&pa,2); rd(pp+P_COND,&cond,2); rd(pp+P_SHARP,&sharp,2);
        rd(pp+P_JADED,&jad,2); rd(pp+P_MORALE,&mor,1); rd(pp+P_UID,&uid,4); rd(pp+P_TEAM,&team,8);
        if(!(ca>=1&&ca<=200&&pa>=1&&pa<=200&&ca<=pa)) continue;
        if(tp && team!=tp) continue;
        char nm[80]={0};
        uint64_t np=0;
        if(rd(pp+P_NAME,&np,8)&&np>0x10000000) fmstr(np,nm,sizeof(nm));
        if(nm[0]==0){   /* full_name 为空：first_name/last_name -> entry+0x0 -> FMstr */
            char a[48]={0},b[48]={0};
            uint64_t e=0,sp=0;
            if(rd(pp+P_FIRST,&e,8)&&e>0x10000000&&rd(e,&sp,8)&&sp>0x10000000) fmstr(sp,a,sizeof(a));
            if(rd(pp+P_LAST,&e,8)&&e>0x10000000&&rd(e,&sp,8)&&sp>0x10000000) fmstr(sp,b,sizeof(b));
            if(a[0]||b[0]) snprintf(nm,sizeof(nm),"%s%s%s",a,(a[0]&&b[0])?" ":"",b);
        }
        for(int k=0;k<80&&nm[k];k++) if(nm[k]=='|') nm[k]=' ';
        m=snprintf(b,sizeof(b),"%llx|%s|%d|%d|%u|%d|%d|%u|%llx\n",
            (unsigned long long)pp,nm,ca,pa,cond,jad,mor,uid,(unsigned long long)team);
        if(sendall(fd,b,m) < 0) return;
        cnt++;
    }
    sendall(fd,".\n",2);
}

static void cmd_scout(int fd, const char *args, uintptr_t base, uint64_t players) {
    enum { POSITIONS = 0x148, SKILL_BYTES = 69, GENDER = 0x3A1,
           CONTRACT = 0x2F0, CONTRACT_TEAM = 0x10, TEAM_CLUB = 0x30, VALUE = 0x22C };
    int women, in_possession, out_of_possession, minimum;
    if (sscanf(args, "%d %d %d %d", &women, &in_possession, &out_of_possession, &minimum) != 4 ||
        women < 0 || women > 1 || in_possession < 0 || in_possession >= 15 ||
        out_of_possession < 0 || out_of_possession >= 15 || minimum < 1 || minimum > 20) {
        sendall(fd, "ERR args\n", 9);
        return;
    }
    uint64_t begin, end;
    if (!arr(base, players, &begin, &end)) {
        sendall(fd, "ERR no_save\n", 12);
        return;
    }
    if (sendall(fd, "OK\n", 3) < 0) return;
    static const char hex[] = "0123456789abcdef";
    for (uint64_t at = begin; at < end; at += 8) {
        uint64_t player = 0;
        uint8_t skills[SKILL_BYTES];
        uint8_t gender;
        uint16_t ca;
        uint32_t uid;
        if (!rd(at, &player, 8) || player < 0x10000000 ||
            !rd(player + POSITIONS, skills, sizeof(skills)) ||
            skills[in_possession] < minimum || skills[in_possession] > 20 ||
            skills[out_of_possession] < minimum || skills[out_of_possession] > 20 ||
            !rd(player + GENDER, &gender, 1) || !!(gender & 0x10) != women ||
            !rd(player + P_CA, &ca, 2) || ca < 1 || ca > 200 ||
            !rd(player + P_UID, &uid, 4) || !uid) continue;

        uint64_t team, contract, owner_team, owner_club = 0;
        int32_t prices[2];
        if (!rd(player + P_TEAM, &team, 8) || !rd(player + CONTRACT, &contract, 8) ||
            !rd(player + VALUE, prices, sizeof(prices))) continue;
        if (contract > 0x10000000 && rd(contract + CONTRACT_TEAM, &owner_team, 8) && owner_team > 0x10000000)
            rd(owner_team + TEAM_CLUB, &owner_club, 8);

        char encoded[2 * SKILL_BYTES + 1];
        for (size_t i = 0; i < sizeof(skills); i++) {
            encoded[2 * i] = hex[skills[i] >> 4];
            encoded[2 * i + 1] = hex[skills[i] & 15];
        }
        encoded[2 * SKILL_BYTES] = '\0';
        char line[300];
        int count = snprintf(line, sizeof(line), "%llx|%llx|%llx|%u|%u|%d|%d|%d|%s\n",
                             (unsigned long long)player, (unsigned long long)team,
                             (unsigned long long)owner_club, uid, ca, prices[0], prices[1],
                             !team && !contract, encoded);
        if (sendall(fd, line, (size_t)count) < 0) return;
    }
    sendall(fd, ".\n", 2);
}

static void cmd_peek(int fd,const char*arg){
    unsigned long long a=0; int len=0;
    if(sscanf(arg,"%llx %d",&a,&len)!=2||len<=0||len>65536){sendall(fd,"ERR args\n",9);return;}
    unsigned char *buf=malloc(len);
    if(!buf){sendall(fd,"ERR mem\n",8);return;}
    if(!rd(a,buf,len)){sendall(fd,"ERR read\n",9);free(buf);return;}
    char head[64]; int h=snprintf(head,sizeof(head),"OK %d ",len);
    sendall(fd,head,h);
    static const char hx[]="0123456789abcdef";
    char out[512]; int o=0;
    for(int i=0;i<len;i++){
        out[o++]=hx[buf[i]>>4]; out[o++]=hx[buf[i]&15];
        if(o>480){sendall(fd,out,o);o=0;}
    }
    sendall(fd,out,o); sendall(fd,"\n",1);
    free(buf);
}

static void cmd_poke(int fd,const char*arg){
    unsigned long long a=0,val=0; int len=0;
    if(sscanf(arg,"%llx %d %llx",&a,&len,&val)!=3||(len!=1&&len!=2&&len!=4&&len!=8)){
        sendall(fd,"ERR args\n",9);return;}
    unsigned char b[8];
    for(int i=0;i<len;i++) b[i]=(val>>(8*i))&0xFF;
    if(!wr(a,b,len)){sendall(fd,"ERR write\n",10);return;}
    unsigned char back[8]={0};
    if(!rd(a,back,len) || memcmp(b,back,len)!=0){sendall(fd,"ERR verify\n",11);return;}
    unsigned long long rv=0;
    for(int i=0;i<len;i++) rv|=(unsigned long long)back[i]<<(8*i);
    char line[64]; int m=snprintf(line,sizeof(line),"OK %llu\n",rv); sendall(fd,line,m);
}

static void cmd_team(int fd,uintptr_t base,uint64_t players){
    /* 统计各 team 出现次数，返回前 20 */
    uint64_t pb,pe; if(!arr(base,players,&pb,&pe)){sendall(fd,"ERR no_save\n",12);return;}
    long n=(pe-pb)/8; if(n>60000)n=60000;
    uint64_t t[8192]={0}; int c[8192]={0}; int nt=0;
    for(long i=0;i<n;i++){
        uint64_t pp=0,tp=0; if(!rd(pb+i*8,&pp,8)) continue;
        if(!rd(pp+P_TEAM,&tp,8)) continue;
        if(tp<0x10000000) continue;
        int k=-1; for(int j=0;j<nt;j++) if(t[j]==tp){k=j;break;}
        if(k<0&&nt<8192){k=nt;t[nt]=tp;c[nt]=0;nt++;}
        if(k>=0)c[k]++;
    }
    /* 简单排序：按次数 */
    for(int i=0;i<nt;i++) for(int j=i+1;j<nt;j++)
        if(c[j]>c[i]){int tc=c[i];c[i]=c[j];c[j]=tc;uint64_t tt=t[i];t[i]=t[j];t[j]=tt;}
    char b[4096]; int o=snprintf(b,sizeof(b),"OK %d\n",nt);
    for(int i=0;i<nt&&i<24;i++)
        o+=snprintf(b+o,sizeof(b)-o,"%llx|%d\n",(unsigned long long)t[i],c[i]);
    o+=snprintf(b+o,sizeof(b)-o,".\n");
    sendall(fd,b,o);
}

static void handle(int fd){
    char buf[512];
    ssize_t k=recv(fd,buf,sizeof(buf)-1,0);
    if(k<=0) return;
    buf[k]=0;
    while(k>0&&(buf[k-1]=='\n'||buf[k-1]=='\r')) buf[--k]=0;
    if(strcmp(buf,"PING")==0){sendall(fd,"OK pong\n",8);return;}
    uintptr_t base;
    const struct game_profile *profile = game_profile(&base);
    if(!profile){
        const char *error = base ? "ERR unsupported_build\n" : "ERR loading_plugin\n";
        sendall(fd,error,strlen(error));
        return;
    }
    if(strcmp(buf,"ARRAYS")==0) cmd_arrays(fd,base,profile);
    else if(strcmp(buf,"LIST")==0 || !strncmp(buf,"LIST ",5)) cmd_list(fd,buf+4,base,profile->players);
    else if(!strncmp(buf,"SCOUT ",6)) cmd_scout(fd,buf+6,base,profile->players);
    else if(!strncmp(buf,"SIGN ",5) || !strncmp(buf,"SIGNCHECK ",10)){
        int dry_run = buf[4] == 'C';
        unsigned long long player, team;
        unsigned int uid, wage, expiry;
        uint64_t begin, end, data_start;
        size_t data_size;
        const char *reply;
        if (sscanf(buf + (dry_run ? 10 : 5), "%llx %llx %u %u %u", &player, &team, &uid, &wage, &expiry) != 5 || !uid)
            reply = "ERR args\n";
        else if (!arr(base, profile->players, &begin, &end))
            reply = "ERR no_save\n";
        else if (!profile->signing_date || !game_writable_data(base, &data_start, &data_size))
            reply = "ERR signing_build\n";
        else
            reply = sign_free_agent(player, uid, team, wage, expiry, base + profile->signing_date, data_start, data_size, dry_run);
        sendall(fd, reply, strlen(reply));
    }
    else if(!strncmp(buf,"MOVE2 ",6) || !strncmp(buf,"RELEASE ",8)){
        int release = buf[0] == 'R';
        unsigned long long player, team;
        unsigned int uid;
        uint64_t begin, end;
        const char *reply;
        if (sscanf(buf + (release ? 8 : 6), "%llx %llx %u", &player, &team, &uid) != 3 || !uid)
            reply = "ERR args\n";
        else if (!arr(base, profile->players, &begin, &end))
            reply = "ERR no_save\n";
        else
            reply = release ? release_team_player(player, uid, team) : move_team_player(player, uid, team);
        sendall(fd, reply, strlen(reply));
    }
    else if(strcmp(buf,"TEAMS")==0) cmd_team(fd,base,profile->players);
    else if(!strncmp(buf,"DUMP ",5) || !strncmp(buf,"PEEK ",5)) cmd_peek(fd,buf+5);
    else if(!strncmp(buf,"POKE ",5)){
        uint64_t begin,end;
        if(!arr(base,profile->players,&begin,&end)){sendall(fd,"ERR no_save\n",12);return;}
        cmd_poke(fd,buf+5);
    }
    else sendall(fd,"ERR unknown\n",12);
}

static void *server(void*a){
    (void)a;
    const char*path=getenv("FM27_SOCK");
    if(!path || !*path) return NULL;
    int s=socket(AF_UNIX,SOCK_STREAM,0); if(s<0) return NULL;
    struct sockaddr_un u; memset(&u,0,sizeof(u));
    if(strlen(path)>=sizeof(u.sun_path)){close(s);return NULL;}
    u.sun_family=AF_UNIX; strncpy(u.sun_path,path,sizeof(u.sun_path)-1);
    if(bind(s,(struct sockaddr*)&u,sizeof(u))<0){LOG("[core] bind fail\n");close(s);return NULL;}
    if(chmod(path,0600)<0 || listen(s,32)<0){close(s);unlink(path);return NULL;}
    LOG("[core] listening %s\n",path);
    for(;;){
        int c=accept(s,NULL,NULL); if(c<0) continue;
        uid_t uid;
        gid_t gid;
        int enabled = 1;
        const struct timeval timeout = {5, 0};
        setsockopt(c,SOL_SOCKET,SO_NOSIGPIPE,&enabled,sizeof(enabled));
        setsockopt(c,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout));
        if(getpeereid(c,&uid,&gid)==0 && uid==geteuid()) handle(c);
        close(c);
    }
    return NULL;
}

__attribute__((constructor))
static void init(void){
    const char *log = getenv("FM27_CORE_LOG");
    if(log && *log) g_log=fopen(log,"a");
    LOG("\n===== FM27 Editor core pid=%d =====\n",getpid());
    pthread_t t;
    if(pthread_create(&t,NULL,server,NULL)==0) pthread_detach(t);
}
