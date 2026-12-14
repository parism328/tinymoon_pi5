# Terminal launchers

On a Mac, open one of the five `.command` files from the cloned project. Type `local` to use the computer, or enter your Pi login, such as `student@raspberrypi.local`. SSH asks for the password in Terminal when needed. Nothing is stored in the scripts.

| Launcher | Default work |
| --- | --- |
| [Run-All.command](Run-All.command) | Run all four experiments sequentially |
| [Run-LunarLoc-v2.command](Run-LunarLoc-v2.command) | Five panorama and map pairs, one warm-up and five timed calls each |
| [Run-WARG-758K.command](Run-WARG-758K.command) | Moon_8 indices 0 and 149 with ground truth |
| [Run-WARG-1M.command](Run-WARG-1M.command) | Two supplied WARG pairs |
| [Run-WARG-3M37.command](Run-WARG-3M37.command) | Two supplied WARG pairs |

You can also launch from the repository root without a prompt.

```bash
bash launchers/Run-LunarLoc-v2.command local --smoke
bash launchers/Run-All.command student@raspberrypi.local
```

Replace the example login with your own. Run the [setup steps](../README.md) first if you need to install system packages or enable SSH. For local runs, the launchers run setup when there is no project environment. For remote runs, they send the selected models and set up a separate environment on the Pi. If opening a downloaded file in Finder is unavailable, review it and run it with `bash` from Terminal.
