# Velobyte Terminal

A macOS terminal that opens straight onto a remote machine's tmux, with one tab per tmux window. It is a rebranded copy of [Ghostty](https://ghostty.org) plus a helper script, `velo-term`, that runs in every tab.

- **Launch:** opens a tab for every tmux window on the remote, in the order you left them.
- **Cmd+T:** starts a new tmux session on the remote and opens it in a new tab.
- **Rename a tab:** its tmux window gets the same name within a few seconds. So does its session, if that is the session's only window (`.`, `:` and `/` become `_` there). Scripts and agents can then use `tmux send-keys -t <name>`.
- **Close a tab:** kills that tmux window.
- **Quit, or close the whole window:** only detaches. Everything is there next time, except new tabs you never typed in.
- **Dropped connection:** the tab reconnects by itself.

## Install

You need macOS, [Ghostty](https://ghostty.org) 1.3 or later, Python 3, and a remote host with tmux that you can reach with `ssh <host>` without a password prompt.

    git clone https://github.com/VelobyteAI/velobyte-terminal.git
    cd velobyte-terminal
    ./install.sh            # creates config.toml
    # set remote.host in config.toml
    ./install.sh            # builds /Applications/Velobyte Terminal.app
    ./remote-setup.sh       # optional: tmux settings and autosave on the remote

macOS asks once whether the app may control itself through automation. Allow it: that is how tab names and order are read.

Rerun `./install.sh` after a Ghostty update. It quits the app first, which only detaches your tabs.

## Settings

Everything is in `config.toml`; [config.example.toml](config.example.toml) explains each setting. Git ignores `config.toml`, so your host stays out of commits. Apply a change without rebuilding the app:

    ./install.sh --config-only

Any [Ghostty option](https://ghostty.org/docs/config) can go under `[ghostty]`.

## Remote setup

`remote-setup.sh` copies the files in [remote/](remote) to the host and adds one line to the end of its `~/.tmux.conf`, after making a backup. If [tmux-resurrect](https://github.com/tmux-plugins/tmux-resurrect) is installed there, it also turns on a systemd timer that saves your sessions every 5 minutes.

If you use tmux-continuum, this replaces its autosave. Continuum saves from the status line, which runs on every redraw of every attached tab, and with many tabs that makes scrolling lag.

## Troubleshooting

- `~/.local/state/velo-term/log` records every rename and every decision to kill or keep a window.
- **Unsure about closing tabs?** Set `close_kills_window = false`.
- **Scrolling lags:** run `time tmux display-message -p x` on the remote. It should take a few milliseconds.
- **Tab names don't sync:** check System Settings > Privacy & Security > Automation. Tabs with splits are never synced.

## How it works

Each tab attaches to its window through a temporary `velo-tab-<pid>` session, so tabs can show different windows at once. A closing tab, a closing window and a quitting app all look the same to a script (SIGHUP), so `velo-term` waits a moment and kills the tmux window only if that tab closed alone while the app and another tab stayed open.

## License

Apache 2.0. Ghostty is a separate project under its own license. This repo doesn't include any of it: the installer modifies the copy already on your Mac. Not affiliated with or endorsed by the Ghostty project.
