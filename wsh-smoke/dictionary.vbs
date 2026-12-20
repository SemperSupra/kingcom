Option Explicit
Dim dictionary, duplicateError, missingError, ignored, finalCount
Set dictionary = CreateObject("Scripting.Dictionary")
dictionary.Add "probe", 1
On Error Resume Next
Err.Clear
dictionary.Add "probe", 2
duplicateError = Err.Number
Err.Clear
ignored = dictionary.AbsentDictionaryMember
missingError = Err.Number
On Error GoTo 0
finalCount = dictionary.Count
Set dictionary = Nothing
WScript.Echo "{""schema"":1,""scenario"":""wsh-dictionary"",""duplicateError"":" & CStr(duplicateError) & ",""missingError"":" & CStr(missingError) & ",""count"":" & CStr(finalCount) & "}"
If duplicateError = 0 Or missingError = 0 Or finalCount <> 1 Then WScript.Quit 1
