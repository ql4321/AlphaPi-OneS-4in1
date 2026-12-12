"""v2.1.1 刷机工具；--check-only 和 --dry-run 不打开串口。需要 esptool 5.x。"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description='AlphaPi OneS v2.1.1：推荐仅刷 app 保留 WiFi/配置；完整刷入清除配置。')
    parser.add_argument('--mode', choices=['full', 'app', 'parts'], default='app')
    parser.add_argument('--port', help='例如 COM20、/dev/ttyACM0 或 /dev/cu.usbmodem...')
    parser.add_argument('--baud', type=int, default=460800)
    parser.add_argument('--check-only', action='store_true')
    parser.add_argument('--dry-run', action='store_true', help='仅校验并打印命令，不打开串口')
    args = parser.parse_args()
    manifest = json.loads((HERE / 'manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['firmware_files']:
        data = (HERE / entry['file']).read_bytes()
        if len(data) != entry['size_bytes'] or hashlib.sha256(data).hexdigest() != entry['sha256']:
            parser.error('固件校验失败：' + entry['file'])
    print('所有固件 SHA256 校验通过。', flush=True)
    if args.check_only:
        return 0
    port = args.port
    if not port and args.dry_run:
        port = 'COM20'
    if not port:
        try:
            from serial.tools import list_ports
        except ImportError:
            parser.error('请先安装 esptool 5.x：python -m pip install "esptool>=5,<6"')
        candidates = [p.device for p in list_ports.comports() if p.vid in (0x2F4E, 0x303A)]
        if len(candidates) != 1:
            parser.error('请用 --port 指定设备；匹配串口：' + ', '.join(candidates))
        port = candidates[0]
    if args.mode == 'full':
        print('完整刷入会清除 WiFi、绑定、电台列表和本地存储配置。', flush=True)
        segments = [(0, manifest['full_image'])]
    elif args.mode == 'app':
        segments = [(0x20000, manifest['app_image'])]
    else:
        segments = [(int(x['offset'], 16), x['file']) for x in manifest['segments']]
    command = [sys.executable, '-m', 'esptool', '--chip', 'esp32s2', '--port', port,
               '--baud', str(args.baud), '--no-stub', '--after', 'no-reset',
               'write-flash', '--flash-mode', 'dio', '--flash-size', '8MB', '--flash-freq', '80m']
    for offset, filename in segments:
        command.extend([hex(offset), str(HERE / filename)])
    print(subprocess.list2cmdline(command), flush=True)
    if args.dry_run:
        return 0
    if importlib.util.find_spec('esptool') is None:
        parser.error('请安装 esptool：python -m pip install "esptool>=5,<6"')
    result = subprocess.run(command)
    if result.returncode == 0:
        print('刷写校验成功，请手动 OFF→ON。', flush=True)
    return result.returncode

if __name__ == '__main__':
    raise SystemExit(main())
