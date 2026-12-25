# S13 threat model

Scope: `bdpl ui serve` on one person's computer, and the read-only file from `bdpl ui build`. **The server is not meant to be hosted.** Only the read-only file is a candidate for hosting,
and publishing it needs the owner's decision (D12) and the review of S14.

| Threat | What stops it |
|---|---|
| Somebody else on the network uses the server | It listens on `127.0.0.1` only; there is no option to change that |
| Another website open in the browser calls it | `Host` and `Origin` must be this server's own; only JSON is accepted |
| A request asks for a file or runs code | Two addresses exist: the page and the scenario. No path is ever built from a request. A scenario is numbers and fixed choices, checked by a closed schema; there is no formula field and no `eval` |
| A request exhausts the computer | Body of 8 KB at most, 4 rules, 3 events, fixed paths and months, one scenario at a time, 30 seconds to send a request |
| Text from data becomes markup | The page writes text nodes only; reports escape every value; the content security policy allows only this page's own script and style |
| Private or restricted data leaks | The page is built from files already public in this repository. The owner's crisis notes are private, and the "source or note" column of the form is left out. The reserves file of the central bank is not included |
| Altered evidence is shown as genuine | Digests are checked before the page is built. Somebody who can edit the repository can also edit the digests: Git history is the safeguard there |

There are no accounts and nothing is stored, so the page claims no authentication.
