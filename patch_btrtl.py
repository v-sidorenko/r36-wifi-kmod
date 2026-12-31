#!/usr/bin/env python3
# R36H patches for the 4.4.189 btrtl.c (applied to a COPY of ksrc/drivers/bluetooth/btrtl.c).
# Every replacement is exact and asserted - the script fails loudly if the source differs.
#   1) upstream fix cf0d9a705d81: fragment index for firmware > 32K (RTL8723D fw is 33266 bytes)
#   2) accept the chip when its patch is already running (USB re-enumeration keeps the
#      firmware alive and the chip then reports lmp_subver 0x96f1): nothing to upload
#   3) compile-time assertions that struct hci_dev has the STOCK kernel layout
#      (offsets read from the author-built btrtl.ko: name 0x50, dev 0xb68)
# usage: patch_btrtl.py <path/to/btrtl.c>
import sys

path = sys.argv[1]
src = open(path, encoding='utf-8').read()
n = 0

def rep(old, new, what):
    global src, n
    if src.count(old) != 1:
        sys.exit('FATAL: %s - anchor found %d times (expected 1)' % (what, src.count(old)))
    src = src.replace(old, new)
    n += 1

# 1) fragment index fix
rep('\t\tdl_cmd->index = i;\n',
    '\t\tif (i > 0x7f)\n'
    '\t\t\tdl_cmd->index = (i & 0x7f) + 1;\n'
    '\t\telse\n'
    '\t\t\tdl_cmd->index = i;\n',
    'index fix')

# 2a) table entry for the already-patched chip
rep('\t/* 8723D */\n'
    '\t{ IC_INFO(RTL_ROM_LMP_8723B, 0xd),\n'
    '\t  .config_needed = true,\n'
    '\t  .has_rom_version = true,\n'
    '\t  .fw_name  = "rtl_bt/rtl8723d_fw.bin",\n'
    '\t  .cfg_name = "rtl_bt/rtl8723d_config" },\n',
    '\t/* 8723D */\n'
    '\t{ IC_INFO(RTL_ROM_LMP_8723B, 0xd),\n'
    '\t  .config_needed = true,\n'
    '\t  .has_rom_version = true,\n'
    '\t  .fw_name  = "rtl_bt/rtl8723d_fw.bin",\n'
    '\t  .cfg_name = "rtl_bt/rtl8723d_config" },\n'
    '\n'
    '\t/* R36H: RTL8723D already running its patch. A USB re-enumeration keeps the\n'
    '\t * firmware alive and the chip then identifies itself with the firmware\n'
    '\t * version (lmp_subver 0x96f1) - nothing has to be uploaded. */\n'
    '\t{ .match_flags = IC_MATCH_FL_LMPSUBV, .lmp_subver = 0x96f1,\n'
    '\t  .config_needed = false, .has_rom_version = false,\n'
    '\t  .fw_name = NULL, .cfg_name = NULL },\n',
    'patched-chip table entry')

# 2b) skip firmware/config loading when the entry has no file names
rep('\t\tif (ret)\n'
    '\t\t\tgoto err_free;\n'
    '\t}\n'
    '\n'
    '\tbtrtl_dev->fw_len = rtl_load_file(hdev, btrtl_dev->ic_info->fw_name,\n',
    '\t\tif (ret)\n'
    '\t\t\tgoto err_free;\n'
    '\t}\n'
    '\n'
    '\tif (btrtl_dev->ic_info->fw_name) {\n'
    '\tbtrtl_dev->fw_len = rtl_load_file(hdev, btrtl_dev->ic_info->fw_name,\n',
    'fw load guard (open)')
rep('\t\t\tret = btrtl_dev->cfg_len;\n'
    '\t\t\tgoto err_free;\n'
    '\t\t}\n'
    '\t}\n'
    '\n'
    '\treturn btrtl_dev;\n',
    '\t\t\tret = btrtl_dev->cfg_len;\n'
    '\t\t\tgoto err_free;\n'
    '\t\t}\n'
    '\t}\n'
    '\t}\n'
    '\n'
    '\treturn btrtl_dev;\n',
    'fw load guard (close)')

# 3) stock-layout assertions
rep('static int rtl_load_file(struct hci_dev *hdev, const char *name, u8 **buff)\n',
    '/* struct hci_dev must have the STOCK kernel layout, otherwise request_firmware()\n'
    ' * gets a bogus device pointer (kernel hard lockup). Values from the author-built\n'
    ' * btrtl.ko: CONFIG_TIMER_STATS and friends are OFF in the real kernel config. */\n'
    'typedef char r36_assert_hdev_name[(offsetof(struct hci_dev, name) == 0x50) ? 1 : -1];\n'
    'typedef char r36_assert_hdev_dev[(offsetof(struct hci_dev, dev) == 0xb68) ? 1 : -1];\n'
    '\n'
    'static int rtl_load_file(struct hci_dev *hdev, const char *name, u8 **buff)\n',
    'layout assertions')

open(path, 'w', encoding='utf-8', newline='\n').write(src)
print('patch_btrtl: %d replacements applied' % n)
