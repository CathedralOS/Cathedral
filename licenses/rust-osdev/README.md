# Retained rust-osdev license records

See [THIRD_PARTY_NOTICES.md](../../THIRD_PARTY_NOTICES.md) for the preserved
license choices, attributions, modification policy, and pin-update audit.

`sources.json` identifies exact upstream commits and file paths. Entries under
`copied_files` are verbatim copies; `evidence` entries hash inspected files kept
only in the gitignored reading room. pic8259's `supplied_files` explicitly
identify the other pinned project from which standard license terms were copied,
because pic8259 itself links the terms without carrying text files. The two
Markdown notice files are Cathedral collections of the attributed upstream
excerpts, not claims that those upstreams contain a NOTICE file.

## Check the recorded evidence

Run these commands at the repository root. The first checks every retained
file including supplied texts. The second checks upstream files and needs
all reading-room checkouts at their recorded revisions. Missing files fail
the check. Confirm each checkout's `git rev-parse HEAD` against its revision
in the manifest before checking the hashes.

```sh
jq -r '.projects[] | (.copied_files[], .supplied_files[]?) | "\(.sha256)  \(.local_path)"' licenses/rust-osdev/sources.json | sha256sum --check
jq -r '.projects[] | .project as $p | (.evidence[], .copied_files[], .supplied_files[]?) | "\(.sha256)  reference_code/rust-osdev/\(.source_project // $p)/\(.upstream_path)"' licenses/rust-osdev/sources.json | sha256sum --check
```

For a pin audit, compare each retained file with the exact Git object.
For example, verify the PS/2 MIT text with

```sh
git -C reference_code/rust-osdev/ps2-mouse show 68803c8dba7c2008eb3b95c47452d51305227ff7:LICENSE-MIT | cmp - licenses/rust-osdev/ps2-mouse/LICENSE-MIT
```

Review each translation's actual inputs and source map separately.
