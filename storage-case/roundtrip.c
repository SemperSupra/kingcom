/* Synthetic compound document. Only the test's own disposable file is modified. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <objbase.h>
#include <stdio.h>
#include <string.h>
#define STEP(expr) do { stage=__LINE__; hr=(expr); if(hr!=S_OK) goto done; } while(0)
static const CLSID doc={0x094bcc5a,0xe191,0x4589,{0x90,0xa0,0x19,0x12,0x38,0x40,0x26,0x25}};
int main(void){
    WCHAR dir[MAX_PATH]={0},path[MAX_PATH]={0};
    IStorage *root=NULL;
    IStream *stream=NULL;
    DWORD start=0,edit=0,rename_size=0;
    HANDLE file=INVALID_HANDLE_VALUE;
    unsigned char src[16384],result[16384];
    CLSID cls;
    ULONG n=0;
    LARGE_INTEGER zero={0};
    int stage=0,ok=0,init=0;
    HRESULT hr=E_FAIL;
    char receipt[512];
    for(int i=0;i<16384;i++) src[i]=(unsigned char)(i*29+7);
#ifdef GUEST
    lstrcpyW(dir,L"C:\\");
    /* Transacted OLE storage creates scratch files via GetTempPath. LiveCD
       OS directories need not be writable. Scope changes to this process. */
    if(!SetEnvironmentVariableW(L"TEMP",dir) || !SetEnvironmentVariableW(L"TMP",dir)) return 5;
    WCHAR check[MAX_PATH], probe[MAX_PATH];
    if(!GetTempPathW(MAX_PATH,check) || !GetTempFileNameW(check,L"tmp",0,probe) || !DeleteFileW(probe)) return 6;
#else
    DWORD len=GetTempPathW(MAX_PATH,dir);
    if(!len || len>=MAX_PATH-14) return 2;
#endif
    if(!GetTempFileNameW(dir,L"kco",0,path)) return 3;
    STEP(CoInitialize(NULL)); init=1;
    STEP(StgCreateDocfile(path,STGM_TRANSACTED|STGM_CREATE|STGM_READWRITE,0,&root));
    STEP(WriteClassStg(root,&doc));
    STEP(IStorage_CreateStream(root,L"CONTENTS",STGM_READWRITE|STGM_SHARE_EXCLUSIVE,0,0,&stream));
    for(int i=0;i<4;i++){
        STEP(IStream_Write(stream,src+4096*i,4096,&n));
        if(n!=4096) goto done;
    }
    STEP(IStorage_Commit(root,STGC_DEFAULT));
    file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,0,NULL);
    if(file==INVALID_HANDLE_VALUE) goto done;
    start=GetFileSize(file,NULL);
    STEP(IStream_Seek(stream,zero,STREAM_SEEK_SET,NULL));
    src[0]=91;
    STEP(IStream_Write(stream,src,1,&n));
    if(n!=1) goto done;
    STEP(IStorage_Commit(root,STGC_OVERWRITE));
    edit=GetFileSize(file,NULL);
    IStream_Release(stream);stream=NULL;
    STEP(IStorage_RenameElement(root,L"CONTENTS",L"CONTENT2"));
    STEP(IStorage_Commit(root,STGC_OVERWRITE));
    rename_size=GetFileSize(file,NULL);
    CloseHandle(file);file=INVALID_HANDLE_VALUE;
    IStorage_Release(root);root=NULL;
    STEP(StgOpenStorage(path,NULL,STGM_READWRITE|STGM_TRANSACTED|STGM_SHARE_EXCLUSIVE,NULL,0,&root));
    STEP(ReadClassStg(root,&cls));
    if(!IsEqualGUID(&cls,&doc)) goto done;
    STEP(IStorage_OpenStream(root,L"CONTENT2",NULL,STGM_SHARE_EXCLUSIVE|STGM_READ,0,&stream));
    STEP(IStream_Read(stream,result,sizeof(result),&n));
    if(n!=sizeof(src)||memcmp(src,result,n)) goto done;
    unsigned char extra;
    if(FAILED(IStream_Read(stream,&extra,1,&n)) || n) goto done;
    ok=start>=16384 && edit>=16384 && rename_size>=16384 &&
        start!=INVALID_FILE_SIZE && edit!=INVALID_FILE_SIZE && rename_size!=INVALID_FILE_SIZE;
done:
    if(file!=INVALID_HANDLE_VALUE) CloseHandle(file);
    if(stream) IStream_Release(stream);
    if(root) IStorage_Release(root);
    if(init) CoUninitialize();
    if(!DeleteFileW(path)) ok=0;
    snprintf(receipt,sizeof(receipt),"{\"case\":\"storage\",\"initial\":%lu,\"edit\":%lu,\"rename\":%lu,\"exact\":%d,\"stage\":%d,\"hr\":\"%08lX\"}\n",start,edit,rename_size,ok,stage,(ULONG)hr);
#ifdef GUEST
    HANDLE port=CreateFileA("COM2",GENERIC_WRITE,0,NULL,OPEN_EXISTING,0,NULL);
    DWORD written=0;
    if(port==INVALID_HANDLE_VALUE || !WriteFile(port,receipt,(DWORD)strlen(receipt),&written,NULL) || written!=strlen(receipt)) return 4;
    CloseHandle(port);
#else
    fputs(receipt,stdout);
#endif
    return ok?0:1;
}
