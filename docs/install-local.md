# Install from the local Forgejo

!!! warning "Local installation, not for public users"
    This page is for the owner's workstation and the homelab. It names a server on the local network that nobody else can reach. Everyone else installs from PyPI: [Installation](installation.md).

The local Forgejo (in a browser: `http://forgejo.home.arpa`) keeps two things PyPI does not have yet: the **tagged releases** with their files, and **dev builds** (`X.Y.Z.devN`) of the toolkit, the configuration application and the packages they need, published from `main` before a release. Forgejo asks for a login for everything, so the commands ask for your user name and a read token. Everything below uses `uv`; the commands that set variables are for `fish`.

Last checked on a clean environment (`3.14+gil`): `tesserae-ui` 0.6.6.dev6, `tesserae-shell-config` 0.1.3.dev2, which pulled in `tesserae-shell` 0.3.6.dev1, `tesserae-utils` 0.2.3.dev1 and `tesserae-dl` 0.2.2.dev10 from the registry, and `tesserae-engine` 0.6.17 and `tesserae-el` 0.2.0 from PyPI. Newer builds may be there when you read this.

## One-time setup

1. In Forgejo: your avatar, **Settings**, **Applications**, **Generate New Token**. Name it `read-only install` and give it **`read:package`** and **`read:repository`**, nothing else. One token with both scopes does everything on this page.
2. Keep it in your password manager. The install commands below ask for your Forgejo user name and the token.

!!! danger "Never put `192.168.4.202` in `~/.netrc`"
    It breaks git pushes: git takes that login for a remote with no credentials of its own, so every push goes out with the read-only token and fails with `403`. If you added such a line, delete it.

A token is a password: type or paste it at a prompt only, never on a command line, and keep it out of pages, scripts, repositories and the shell history. The registry's own address in the commands is `http://192.168.4.202:3000`, the same server as `forgejo.home.arpa`. The registry links its files with that address, so the commands use it **everywhere**: the index and the files are then one host and one login is enough. The server is plain `http`, which is why `uv` is told `--allow-insecure-host`.

The environment lives in `/home/phil/Projects/pyDev/pyEnvs/tesserae-venv`. That path is the owner's layout and is used as the example throughout: use any folder of its own with an absolute path, never `~/.venv` in the home root and never the system's base Python. The configuration application, when installed as a tool by the release installer, has a separate `uv tool` environment of its own.

```bash
uv venv --python 3.14+gil /home/phil/Projects/pyDev/pyEnvs/tesserae-venv
```

`3.14+gil` is the normal build of Python 3.14. A plain `--python 3.14` can pick the free-threaded build.

## Install a tagged release

Every release has a wheel and a source file at `http://forgejo.home.arpa/phil/tess-ui/releases` (the toolkit, tags `v<version>`) and, for the configuration application, tags `config-v<version>`. Download the wheel and install the file; its dependencies come from PyPI. Put your user name in place of the placeholder; `curl` then asks for a password, which is the token:

```bash
curl -fLO --user '<your Forgejo user>' http://192.168.4.202:3000/phil/tess-ui/releases/download/v<version>/tesserae_ui-<version>-py3-none-any.whl
uv pip install --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python ./tesserae_ui-<version>-py3-none-any.whl
```

For the configuration application the same two lines with `config-v<version>` in the URL and `tesserae_shell_config-<version>-py3-none-any.whl` as the file. Use the version of the release you want where `<version>` stands.

## Install the latest dev build

One command installs the toolkit and the configuration application, with the latest dev builds of what they need from the registry (the packages that exist only on PyPI come from there). It asks for your Forgejo user name and the token (typed or pasted at the prompt, shown as `*`; not on a command line, not in a file, not in history), and forgets both right after:

```fish
read -g -x -P 'Forgejo user: ' UV_INDEX_TESSERAE_USERNAME
read -g -x -s -P 'Read token: ' UV_INDEX_TESSERAE_PASSWORD
uv pip install --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python \
    --allow-insecure-host 192.168.4.202 \
    --index tesserae=http://192.168.4.202:3000/api/packages/tesserae/pypi/simple/ \
    --index-strategy unsafe-best-match --prerelease allow \
    tesserae-ui tesserae-shell-config
set -e UV_INDEX_TESSERAE_USERNAME
set -e UV_INDEX_TESSERAE_PASSWORD
```

`uv` finds the two variables by the index name: `tesserae` in `--index tesserae=...` gives `UV_INDEX_TESSERAE_...` (the name in capitals, with `_` for anything that is not a letter or a digit). If you stop it half way, closing the terminal also drops both.

- `--prerelease allow` lets the resolver take `.devN` versions, and `--index-strategy unsafe-best-match` lets it take the best version from PyPI **or** the registry (by default `uv` stops at the first index that has the name, and then never sees the dev builds). Both are needed.
- To pin one build, name it: `tesserae-ui==<version>`. A dev build sorts below its release.
- Do not make the registry the only index (`--default-index`): it has no copy of third-party packages.
- Leave out `tesserae-shell-config` if you only want the toolkit. The configuration application depends on `tesserae-shell` and installs it too.

## Check what you got

```bash
/home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python -c "import importlib.metadata as m; print(m.version('tesserae-ui'), m.version('tesserae-shell-config'))"
uv pip list --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python | grep -i tesserae
```

A dev build ends in `.devN`. The newest version number in the registry is on the package page in the browser: `http://forgejo.home.arpa/phil/-/packages`.

## First run

- **A library program** (the toolkit): `/home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python -c "import tess_ui; print('Tesserae is ready')"`.
- **The configuration application**: `/home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/tesserae-shell-config` opens its window on the folder the shell names. `--config-dir <folder>` opens a folder of your own, and `--help` lists the other options. It asks the `tesserae-shell` command in the same environment for the schema. More: [The Shell Configuration App](guide/shell-config.md).

## Upgrade

Run the install line again with `--upgrade` added. It replaces the packages with the newest build in the registry or on PyPI:

```fish
read -g -x -P 'Forgejo user: ' UV_INDEX_TESSERAE_USERNAME
read -g -x -s -P 'Read token: ' UV_INDEX_TESSERAE_PASSWORD
uv pip install --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python --upgrade \
    --allow-insecure-host 192.168.4.202 \
    --index tesserae=http://192.168.4.202:3000/api/packages/tesserae/pypi/simple/ \
    --index-strategy unsafe-best-match --prerelease allow \
    tesserae-ui tesserae-shell-config
set -e UV_INDEX_TESSERAE_USERNAME
set -e UV_INDEX_TESSERAE_PASSWORD
```

Close the application first and start it again afterwards. For a release wheel download the new file and install it the same way.

## Go back to PyPI

The configuration application is not on PyPI yet, so a PyPI environment holds the toolkit only. The clean way is a new environment without the registry (no `--index`, no `--prerelease allow`):

```bash
rm -rf /home/phil/Projects/pyDev/pyEnvs/tesserae-venv
uv venv --python 3.14+gil /home/phil/Projects/pyDev/pyEnvs/tesserae-venv
uv pip install --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python tesserae-ui
```

Write the path to remove out in full (`/home/phil/Projects/pyDev/pyEnvs/tesserae-venv`) and read it before you press Enter: never `rm -rf` with a variable that may be empty, a `~` that could expand to something else, or a path ending in `/`. Or keep the environment and replace the dev builds: `uv pip uninstall --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python tesserae-shell-config` and then `uv pip install --python /home/phil/Projects/pyDev/pyEnvs/tesserae-venv/bin/python --reinstall tesserae-ui tesserae-engine tesserae-el tesserae-dl` (`--reinstall` is what makes it choose the release although a dev build is installed).

## Troubleshooting

| What you see | Why, and what to do |
|---|---|
| `has no wheels with a free-threading compatible ABI tag` | The environment was made with a plain `--python 3.14` that picked the free-threaded build. Make it with `uv venv --python 3.14+gil`. |
| `uv` does not find the `.devN` versions, or installs the old release | Without `--index-strategy unsafe-best-match` it stops at the first index that has the name. Without `--prerelease allow` it never takes a `.devN`. Use both. |
| `there is no version of tesserae-ui==...` although the build exists | The registry answered nothing, because no login reached it (the two `UV_INDEX_TESSERAE_...` variables were not set, or the token is wrong). `uv` can hide the 401 here. Run the whole block again, from the first `read`. |
| A refusal about an `http` URL | Keep `--allow-insecure-host 192.168.4.202` in every command: the server is plain `http`. (Some `uv` versions accept it without the option; it does no harm.) |
| `401 Unauthorized` from the index | The login did not reach it: a wrong user name or token, variables that were already cleared (run the block from the first `read`), or a token without `read:package`. A token with `read:repository` only also gets 401 on the registry. |
| `401 Unauthorized` on a file link, though the index worked | The index was given by name (`forgejo.home.arpa`): its links point to the IP, and `uv` sends the login only to the host of the index. Use the IP form of the index URL everywhere. |
| `403` on a release file, or an 18-byte file named `scopedAccessCheck` | The token has `read:package` only. Make one with `read:package` and `read:repository`. |
| `pip` gets `401` from the index | `pip` does not read the `UV_INDEX_...` variables. Use `uv` for this registry; `pip` is not documented here. |
| `git push` answers `403` | `~/.netrc` has a line for `192.168.4.202` (also check a file that a `NETRC` variable names). Delete that line. |
| `No solution found ... tesserae-shell-config was not found in the package registry` | You asked PyPI only (no `--index`). The configuration application is on the local registry and in releases, not on PyPI. |
| The publish workflow refuses a version | A published dev version can never be overwritten: use a new `N` each time. |

## For maintainers: publish a dev build

See "Publishing a dev build" in `DEVELOPING.md`: `fj … actions dispatch dev-publish.yml main -r phil/tess-ui -I version=<X.Y.Z.devN> -I project=.` for the toolkit and `-I project=apps/shell_config` for the configuration application, a new `N` each time. Then verify the install line above in a fresh environment.
