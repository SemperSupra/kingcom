# System Automation on a ReactOS LiveCD

This exercise uses disposable QEMU guests with no network. Use only the fixed public fixtures. The system DLL is linked normally. No private inputs, service credentials, installed Office software or distribution of binaries are needed.

1. Run `python3 -B ros-image/test_system.py` from the root with Python 3.12. Missing, mutated, duplicated, incomplete and wrong-profile rows must never yield a successful grade.
2. On a public test branch change the fixture in `ros-image/system.c` to trigger the Windows, WineBot and image workflows. For an image-only rerun, use the Actions rerun control on the exact workflow execution. A new reference needs human review. Keep both Windows architecture results and compare them before changing windows.json.
3. The reference comes from Windows 2025 x86 and x64 run 50709898415. Compare the ordered records in the logs. Expect a verified system library, positive and negative Dictionary results, five stdole2 bindings, value checks, a lower-case GUID lookup with explicit ITypeInfo::GetTypeComp and a missing name through that compiler, then rc 0.
4. Compare stock, base and trial independently. Stock boots the original verified 0.4.16 x86 LiveCD. Base and trial remaster the same distribution with a build from upstream 822e8647, before and after the change in ros-diff/build.sh. The build hashes can differ across runners. Compare the actual system file with the exact bytes for its job. A successful control must reproduce the four extra compiler pointers plus the lower-case case. Trial must match Windows throughout. WineBot uses an uncorrected 11.0 build and expects the control profile.
5. For each job record commit, run, system component digest where applicable, terminal row and discrepancies. Archive only public synthetic observations. A packaging failure, timeout, absent record or failed system check is never evidence for a successful correction.

This scope excludes installed-system upgrades, custom authored type libraries, guest architectures other than x86, and full application compatibility. The nested case exercises a compiler obtained from a standard type information object.
