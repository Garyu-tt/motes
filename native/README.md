# Native runtime
Source pin: Garyu-tt/CppMicroServices@5131b48c034eb7d5340d5ca9c577c634633aa14b.
```sh
cmake -S native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native -j2
ctest --test-dir build/native --output-on-failure
```
R01 only exercises actual upstream framework lifecycle. No bundles installed, no admin API bridge, no scheduling or remote execution. Native build requires network access to the upstream source/dependencies and is not verified by the Python CI. Do not deploy until compiled and validated. Review dependency licenses before distributing binaries.
