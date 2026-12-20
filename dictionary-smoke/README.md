# Dictionary Automation smoke

A standalone, fixed in-process COM example. It creates a dictionary with
synthetic data, records HRESULTs at the Automation API boundary, and releases
its own reference. It does not collect other processes or document content.
A failed run is an observed failure, not a compatibility pass. Release has no
HRESULT, so the recorded zero for Release denotes completion only.

The separate negative-path example records the results of adding a duplicate
key and resolving a missing member. It records only HRESULT, numeric exception
codes, dispatch identifiers and the final count. An observed result is not a
claim that another runtime matches it. Compare receipts against Windows.
