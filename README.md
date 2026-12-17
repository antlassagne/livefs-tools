# livefs-tool

`livefs-tool` requests builds of Launchpad live filesystems (LiveFS). It can
also create the LiveFS before requesting the build.

Originally taken from mwhudson's [script](https://gist.github.com/mwhudson/69c77f9ecad2ca793a0fa089ab2b10d7#file-start-livefs-build)
This is simply a dump of something that I've put in a PPA for myself.

## Usage

Build an existing LiveFS:

```sh
livefs-tool \
    --livefs='~USER/+livefs/ubuntu/resolute/test' \
    --ppa='~USER/ubuntu/ppa' \
    --arch=arm64 \
    --project=ubuntu
```

Create that LiveFS first, then request the same build:

```sh
livefs-tool \
    --create-livefs \
    --livefs='~USER/+livefs/ubuntu/resolute/test' \
    --ppa='~USER/ubuntu/ppa' \
    --arch=arm64 \
    --project=ubuntu
```

The owner, distribution, series, and LiveFS name used for creation are taken
from `--livefs`. Creation uses `lp-shell production devel` and prints the new
LiveFS URL before the build URL. Creating a LiveFS requires the appropriate
Launchpad permissions, normally membership in `~launchpad-livefs-builders`.
Without `--create-livefs`, the behavior remains to look up and build the
existing LiveFS.

Use `--metadata KEY=VALUE` to add metadata overrides. Values are parsed as JSON
when possible, so use `--metadata 'subarch="nvidia"'` to force a JSON string and
`--metadata 'extra_ppas=["owner/archive"]'` for a list. Plain, non-JSON values
are treated as strings. `--project PROJECT:SUBPROJECT` sets project and
subproject metadata together.

Run `livefs-tool --help` for all options.

## Build the Debian package

From this directory:

```sh
sudo apt install dpkg-dev debhelper dh-python help2man python3-launchpadlib
dpkg-buildpackage -us -uc
```

The source and binary package artifacts are written to the parent directory.
The binary package installs the command as `/usr/bin/livefs-tool` and depends
on Python, `python3-launchpadlib`, `lptools`, and `ipython3`.

## Tests

The tests use mocks and do not connect to Launchpad:

```sh
python3 -m unittest discover -s tests -v
```
