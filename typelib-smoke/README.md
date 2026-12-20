# Standard type-library smoke

Loads the standard OLE type library without registration and resolves GUID
through ITypeComp::BindType. Reports HRESULTs, output presence and type kind.
No pointers, documents or user data are recorded. The smoke reports observation
completion. Compare its output with a Windows reference before judging parity.
