# Third-party notices

The repository retains its existing [GNU GPL version 2 text](../../LICENSE). This presentation neither replaces it nor applies that license to unrelated dependencies or provider services.

| Dependency or material | Scope and source |
| --- | --- |
| `cryptography` | External Python dependency constrained by [`requirements.txt`](../../requirements.txt) to `>=44,<50`; [`vault.py`](../../vault.py) imports AES-GCM. Preserve the exact installed release's license and notices when redistributing it. [Upstream](https://github.com/pyca/cryptography). |
| Python / SQLite | Runtime and standard-library storage used by the local service. Their own distribution terms remain separate from this repository's GPL text. |
| CppMicroServices | [`native/CMakeLists.txt`](../../native/CMakeLists.txt) fetches `Garyu-tt/CppMicroServices@5131b48c034eb7d5340d5ca9c577c634633aa14b`. The dependency is not incorporated by this documentation change; its license and third-party notices must accompany any native distribution. [Pinned source](https://github.com/Garyu-tt/CppMicroServices/tree/5131b48c034eb7d5340d5ca9c577c634633aa14b). |
| External APIs | Provider slots and optional Slack transport describe service clients. They do not license, bundle or prove availability of the services themselves. |

No existing license, copyright notice or source attribution was removed. The [historical R05 README](../history/README_R05.md) preserves operational detail with its operator-specific hostname omitted and its original revision linked. No credential values are included in these presentation documents.

[Credits and acknowledgements](CREDITS.md).

## Public presentation assets

The new presentation includes unmodified Work Sans Regular and Bold fonts, copyright 2019 The Work Sans Project Authors, under SIL OFL 1.1. Full terms remain in [FONT-LICENSE.txt](../../design/public-identity/FONT-LICENSE.txt) and [fonts/OFL.txt](../../design/public-identity/fonts/OFL.txt).

The shared generator retains existing Exoboot/EmergMesh geometry with its source-specific attribution and applicable terms. New presentation marks were prepared with ChatGPT agents under Mirbi's conceptual direction. [Asset notices](../../design/public-identity/ASSET_NOTICES.md) and the [editable source](../../design/public-identity/README.md) identify these scopes; they do not create an ecosystem-wide software license.
