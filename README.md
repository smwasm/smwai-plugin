# smwai-plugin
```
codex plugin marketplace add https://github.com/smwasm/smwai-plugin.git --ref main
codex plugin marketplace list

notepad "%USERPROFILE%\.codex\config.toml"
```
```
approval_policy = "on-request"
sandbox_mode = "workspace-write"

[sandbox_workspace_write]
writable_roots = [
    "D:/smwasm/native/md"
]
network_access = true
```
```
codex:
/plugins
(select) smwasm  
(select) Install plugin
```
