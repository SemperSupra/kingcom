/* Standalone Automation example using synthetic data and one in-process class. */
#define COBJMACROS
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <oleauto.h>
#include <stdio.h>

static int first = 1;
static void event(const char *op, HRESULT hr) {
    printf("%s{\"op\":\"%s\",\"hr\":\"0x%08lX\"}",
           first ? "" : ",", op, (unsigned long)hr);
    first = 0;
}
static HRESULT invoke(IDispatch *obj, const WCHAR *name, WORD flags,
                      VARIANT *args, UINT n, VARIANT *result) {
    DISPID id;
    LPOLESTR member = (LPOLESTR)name;
    DISPPARAMS params = { args, NULL, n, 0 };
    HRESULT hr = IDispatch_GetIDsOfNames(obj, &IID_NULL, &member, 1, LOCALE_USER_DEFAULT, &id);
    event("GetIDsOfNames", hr);
    if (FAILED(hr)) return hr;
    hr = IDispatch_Invoke(obj, id, &IID_NULL, LOCALE_USER_DEFAULT, flags,
                          &params, result, NULL, NULL);
    event("Invoke", hr);
    return hr;
}
int main(void) {
    const CLSID clsid = {0xee09b103,0x97e0,0x11cf,{0x97,0x8f,0x00,0xa0,0x24,0x63,0xe0,0x6f}};
    IDispatch *obj = NULL;
    VARIANT args[2], result;
    HRESULT hr;
    int initialized = 0, passed = 0, exists = 0, count = -1;
    VariantInit(&args[0]); VariantInit(&args[1]); VariantInit(&result);
    printf("{\"schema\":1,\"scenario\":\"dictionary-smoke\",\"events\":[");
    hr = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    event("CoInitializeEx", hr);
    if (FAILED(hr)) goto done;
    initialized = 1;
    hr = CoCreateInstance(&clsid, NULL, CLSCTX_INPROC_SERVER, &IID_IDispatch, (void **)&obj);
    event("CoCreateInstance", hr);
    if (FAILED(hr)) goto done;
    V_VT(&args[0]) = VT_I4; V_I4(&args[0]) = 1;
    V_VT(&args[1]) = VT_BSTR; V_BSTR(&args[1]) = SysAllocString(L"probe");
    if (!V_BSTR(&args[1])) goto done;
    hr = invoke(obj, L"Add", DISPATCH_METHOD, args, 2, &result);
    VariantClear(&result);
    if (FAILED(hr)) goto done;
    hr = invoke(obj, L"Exists", DISPATCH_METHOD, &args[1], 1, &result);
    if (FAILED(hr) || V_VT(&result) != VT_BOOL) goto done;
    exists = V_BOOL(&result) != VARIANT_FALSE;
    VariantClear(&result);
    hr = invoke(obj, L"Count", DISPATCH_PROPERTYGET, NULL, 0, &result);
    if (FAILED(hr) || V_VT(&result) != VT_I4) goto done;
    count = (int)V_I4(&result);
    passed = exists && count == 1;
done:
    VariantClear(&result); VariantClear(&args[0]); VariantClear(&args[1]);
    if (obj) { IDispatch_Release(obj); event("Release", S_OK); }
    if (initialized) CoUninitialize();
    printf("],\"status\":\"%s\",\"exists\":%s,\"count\":%d}\n",
           passed ? "passed" : "failed", exists ? "true" : "false", count);
    return passed ? 0 : 1;
}
