# Third party

## Custom WebUI CSS (unRAID)

- Source: https://github.com/WuSiYu/unraid-custom-css
- Licence: MIT
- What we took: the feature set (enable switch, global sheet, extra sheet for the
  dark/"Black" theme, user asset folder served over the web), the default CSS
  comment blocks, and the CSS variable documentation wording.

The MOS port is a rewrite: unRAID's `.plg` shell hooks + PHP/HTML settings page
became a MOS plugin (Module Federation page + `settings.json` + a Python helper in
`/usr/bin/plugins`). No code from the unRAID plugin is executed on MOS.
