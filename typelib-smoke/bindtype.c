/* Fixed standard type-library metadata check. No registration or activation. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
#include <stdio.h>

int main(void)
{
    ITypeLib *lib = NULL;
    ITypeComp *comp = NULL, *nested = NULL;
    ITypeInfo *info = NULL;
    TYPEATTR *attr = NULL;
    WCHAR name[] = L"GUID";
    HRESULT load, get = E_FAIL, bind = E_FAIL, describe = E_FAIL;
    LONG kind = -1;
    int has_info = 0, has_nested = 0;
    load = LoadTypeLibEx(L"stdole2.tlb", REGKIND_NONE, &lib);
    if (SUCCEEDED(load)) get = ITypeLib_GetTypeComp(lib, &comp);
    if (SUCCEEDED(get)) {
        ULONG hash = LHashValOfNameSys(SYS_WIN32, LOCALE_NEUTRAL, name);
        bind = ITypeComp_BindType(comp, name, hash, &info, &nested);
        if (SUCCEEDED(bind)) {
            has_info = info != NULL;
            has_nested = nested != NULL;
            if (info) {
                describe = ITypeInfo_GetTypeAttr(info, &attr);
                if (SUCCEEDED(describe)) {
                    kind = (LONG)attr->typekind;
                    ITypeInfo_ReleaseTypeAttr(info, attr);
                }
            }
        }
    }
    printf("{\"schema\":1,\"scenario\":\"stdole2-bindtype-guid\","
           "\"load\":\"0x%08lX\",\"get\":\"0x%08lX\",\"bind\":\"0x%08lX\","
           "\"describe\":\"0x%08lX\",\"typeInfoPresent\":%s,\"typeCompPresent\":%s,\"kind\":%ld}\n",
           (unsigned long)load, (unsigned long)get, (unsigned long)bind, (unsigned long)describe,
           has_info ? "true" : "false", has_nested ? "true" : "false", kind);
    if (SUCCEEDED(bind)) {
        if (info) ITypeInfo_Release(info);
        if (nested) ITypeComp_Release(nested);
    }
    if (comp) ITypeComp_Release(comp);
    if (lib) ITypeLib_Release(lib);
    return SUCCEEDED(load) && SUCCEEDED(get) && SUCCEEDED(bind) && SUCCEEDED(describe) ? 0 : 1;
}
