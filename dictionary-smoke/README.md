# Dictionary Automation smoke

A standalone, fixed in-process COM example. It creates a dictionary with
synthetic data, records HRESULTs at the Automation API boundary, and releases
its own reference. It does not collect other processes or document content.
A failed run is an observed failure, not a compatibility pass. Release has no
HRESULT, so the recorded zero for Release denotes completion only.

The Windows and Wine jobs use fresh hosted environments.
