# Synthetic COM registration comparison

This independent experiment checks a fixed set of documented ProgIDs on
Windows x64, Windows ARM64, Wine and a disposable ReactOS guest. It reads
registration keys only. It never creates COM objects or reads server paths.
The Windows jobs compile native and x86 processes separately. Registry views
are requested explicitly; availability and semantics may differ by OS.

Run portable controls with `python3 -B -m unittest discover -s tests -v`.
The Actions workflow builds the probe for each environment. The Wine job uses
a fresh prefix. The ReactOS job verifies the released LiveCD archive and uses
QEMU software emulation, a disposable disk and a serial result. Guest keyboard
automation can fail before the desktop is ready. Such a failure is reported
as unobserved, never as an empty census.

Only bounded registration results and architecture are printed. No document
files, registry server paths, machine identities or raw guest logs are uploaded.
A registration is not proof of working automation. No commercial applications
are installed and no license is assumed. Native application behavior requires
a separately licensed, isolated environment.
